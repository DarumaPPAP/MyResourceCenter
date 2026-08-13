# Neural Light Grid — MLをRuntime GIからBake-time Weight Generatorへ縮小する

**結論:** Neural Light Gridの一番重要な学びは「Neural NetworkでGIを直接推論すること」ではない。Productionへ持ち込む過程で、MLの責務を**RuntimeのLighting推論から、Bake時に各ProbeのWeighting Functionを生成する役割へ縮小した**ことにある。最終形では、大きなGenerator / HypernetworkはBake時だけ使い、Runtimeには小さな表現だけを残す。

これはML導入の成功例というより、**Quality / Runtime Cost / Bake Time / Memory / Integration Costを見ながら、MLを必要最小限の場所まで追い出したDecision Trail**として読むと価値が高い。

## 適用範囲

この資料が特に有効なのは次の用途。

- Probe Grid / Irradiance VolumeのLight Leak改善
- Visibility-awareなProbe Weight設計
- Neural RepresentationをProductionへ持ち込む際のCost設計
- Bake-time ML + Runtime compact representationの設計
- GI Bake PipelineのTraining Budget設計
- Neural Networkの推論Costよりも「何をNetworkへ担当させるか」を再検討したい場合

本NoteはNeural Lighting一般論ではなく、資料内の試行錯誤をProduction Decisionとして再構成する。

## 1. 最初の仮説 — GIそのものをMLPで予測する

初期案は直感的だった。PositionやLightingに必要な入力をMLPへ渡し、GI表現をNetworkに学習させる。

小規模な5×5m環境では成立していた。

| Trial | Parameters | Runtime | Training |
|---|---:|---:|---:|
| 初期MLP | 約64K | 約3 ms | 約1分 |
| 軽量化MLP | 約7K | 約0.32 ms | 約1分 |

Training条件として資料では30K samples、batch 64、200 epochsが示されている。

ここだけを見ると「7K parameterまで減らせばRuntimeでも使える」と考えやすい。しかしEnvironmentを32×32 Probe Gridへ拡張すると問題が変わる。

## 2. ScaleするとRuntime Costが破綻する

32×32 Probe Gridを対象にした段階では、Networkを複数の局所表現として扱う構成になり、概ね次のCostが示される。

- Network data: 約2 MB
- 16 quantized samples / pixel
- Optimization: 約300 ms
- Runtime: 約5 ms
- Texture: 約64 KB
- ID Texture: 約16 KB

GIだけで約5msというCostは、AAA GameのFrame Budgetへ入れるには重い。

重要なのは、**小さいDemoでNetwork単体が0.32msだったことをProduction Scaleへそのまま外挿できない**点である。

![Neural Light Grid Decision Trail](images/neural_lightgrid__pivot_reconstructed_ja.svg)

## 3. 第2案 — Latent Decoder

次に、Lighting情報そのものを大きなNetworkへ保持するのではなく、Latent RepresentationをDecoderで復元する方向へ進む。

概念的には次の構造。

```text
Training Data
     ↓
Encoder / Spatial Encoding
     ↓
Latent Representation
     ↓
Decoder
     ↓
Lighting / Visibility reconstruction
```

32×32 Probe Gridの例では、資料に次が示されている。

- Irradiance: 48 KB
- Visibility: 144 KB
- 512 sampled probes
- 64×64 pixels
- Environment: 15m × 15m × 5m
- Runtime: 約1.7 ms
- Training samples: 200K
- Training time: **約16時間**

Runtimeは改善したが、Production Pipelineとして新しい問題が出た。

## 4. Runtimeが速くてもBake 16時間ではProductionに入らない

Production Assetは一度作って終わりではない。

```text
Geometry Change
Lighting Change
Probe Layout Change
Material Change
Bug Fix
        ↓
再Bake
        ↓
確認
        ↓
再Iteration
```

このLoopがあるため、Trainingが16時間かかるとLighting Artist / Technical ArtistのIterationを破壊する。

資料ではProduction側の目標Budgetとの比較が示されており、長時間Trainingは採用できないという判断になった。

ここで問題設定が変わる。

> 「どうすればNeural GIを高速化できるか」ではなく、  
> **「そもそもNeural NetworkにGI全体を担当させる必要があるのか」**

という方向へPivotする。

## 5. 本当の問題 — Probe補間のWeighting

標準的なIrradiance Volumeでは、点PのLightingを近傍Probeから補間する。

単純化すると、

\[
L(P)=\frac{\sum_i w_i(P)L_i}{\sum_i w_i(P)}
\]

ここで問題になるのは`L_i`そのものより`w_i(P)`。

壁を挟んだProbeが距離的には近い場合、単純なTrilinear / Distance Weightだけでは反対側のLightingが混ざる。

```text
Bright Room      Wall      Dark Room

Probe A ●   ---- || ----   ● Probe B
               P
```

Pから見てProbe Aが壁の向こうでも、距離だけならWeightが付く。これがLight Leakの原因になる。

資料では既存手法について、

- visible neighborsをSkipすると参加Probeが少なくなる
- Weightが急激に切り替わる
- TransitionがHardになる
- Light Leak / Discontinuityが残る

という問題が示される。

## 6. 最終Pivot — MLはWeighting Functionだけを生成する

最終形ではMLの役割を大幅に狭める。

**RuntimeでGIを直接予測しない。**

Bake時にVisibility Dataを使い、各Probeが空間内の点Pへどれだけ寄与すべきかを表す**Dynamic Weighting Function**を生成する。

![Neural Light Grid Weighting](images/neural_lightgrid__weighting_reconstructed_ja.svg)

構造は次のように理解できる。

```text
Visibility Data
      ↓
Large Generator / Hypernetwork
      ↓
per-probe coefficients
      ↓
Small Weight Representation
      ↓
Serialize

---------------- Bake / Runtime boundary ----------------

Runtime Position P
      ↓
8 neighboring probes
      ↓
Evaluate each compact weighting function
      ↓
Normalize weights
      ↓
Blend Irradiance
```

大きなGeneratorはRuntimeへ持ち込まない。Bake後に捨てる。

これが最も重要なArchitecture Decisionである。

## 7. Hypernetwork / Generatorの役割

Generatorは「Lighting Resultを返すRuntime Network」ではない。

入力はProbe周辺のVisibilityなど、Weight Functionを決めるための情報。出力はRuntimeで評価可能な小さな表現のCoefficient。

概念式では、

\[
\theta_i = G(V_i)
\]

\[
w_i(P)=R(P,\theta_i)
\]

- `G`: Bake-time Generator
- `V_i`: Probe iのVisibility Data
- `θ_i`: Probe固有のCoefficient
- `R`: Runtimeの小さなRepresentation Function
- `w_i(P)`: Position PでのProbe Weight

Runtimeは`G`を評価しない。

この分離によって、Trainingに使える大きなNetwork Capacityと、Runtime Budgetを切り離せる。

## 8. 8近傍ProbeのMix

RuntimeではPosition Pを囲む8 Probeを対象にし、それぞれのWeighting Functionを評価してLightingをBlendする。

```pseudo
probes = Find8NeighborProbes(position)

weightedLight = 0
weightSum = 0

for probe in probes:
    localPosition = ToProbeLocal(position, probe)
    weight = EvaluateCompactWeight(probe.coefficients, localPosition)

    weightedLight += probe.irradiance * weight
    weightSum += weight

return weightedLight / max(weightSum, epsilon)
```

実際のProduction実装ではNormalization、Out-of-volume処理、Probe validityなどを追加する必要があるが、資料のDecisionを理解するにはこの形が中心になる。

## 9. VisibilityがWeight Shapeを決める

各Probeは周辺Geometryに対するVisibilityを持つ。

VisibilityからGeneratorが作るWeighting Functionは、単なる球形Distance Falloffではなく、壁・開口・空間分離を反映した形になる。

結果として、あるProbeの寄与領域がGeometryによって切られ、壁の反対側へWeightが伸びにくくなる。

資料ではこのWeightingがPerceptual / Marching-Cubes的なSpatial Separationとして説明される。重要なのは名称ではなく、**VisibilityをRuntime Ray Testする代わりに、その結果をBake時にWeight Functionへ圧縮している**こと。

## 10. Training Costも小さくする

最終GeneratorのTraining例として、資料では次が示される。

- 8,192 samples
- batch 8,192
- 1 epoch
- Visibility Data: 約1.5 KB / probe

初期Latent Decoderの200K samples / 16時間Trainingとは性質が大きく異なる。

ここでも「Networkを軽くした」というより、**学習すべき問題そのものを小さくした**ことが効いている。

## 11. Memory比較

資料内の比較を整理すると以下。

| Representation | Memory |
|---|---:|
| Original 7K param / bfloat | 約13.8 KB |
| Optimized 7K param / float32 | 約27.6 KB |
| Latent Decoder 32×32 | 約201 KB |
| 14K 1D weighting function | 約53.7 KB |
| Production total | **約183 KB** |

![Neural Light Grid Performance](images/neural_lightgrid__performance_reconstructed_ja.svg)

数値は資料内のCase Study値であり、一般的なNeural GIのMemory Budgetとして扱わない。

## 12. Production Integrationで必要になるもの

Network設計だけではProductionへ入らない。資料ではDCC / SDK側でWeightsやLatentsをExtract / Serializeし、Runtime Memoryへ載せるIntegration作業が必要になることも示される。

実装では少なくとも次の境界が必要。

```text
DCC / Bake Tool
├─ collect visibility
├─ train generator
├─ generate coefficients
├─ quantize / compress
└─ serialize

Runtime
├─ load compact representation
├─ find neighbor probes
├─ evaluate weights
└─ blend irradiance
```

Memoryが重要なら、Network / Representationを後から圧縮するのではなく、**最初からSparsityやCompressibilityを前提にArchitectureを設計する**必要がある。

## 13. なぜこの設計が強いのか

このCase Studyを一般化すると、ML採用時には次の順で考えるべき。

```text
1. MLで問題全体を解く
       ↓ 重い
2. Representationを圧縮する
       ↓ Bakeが重い
3. 問題を分解する
       ↓
4. MLが本当に必要な非線形部分だけを特定
       ↓
5. MLをOfflineへ移す
       ↓
6. RuntimeにはCompact Functionだけ残す
```

特にGame Runtimeでは、MLを採用すること自体がGoalではない。Frame Time、Memory、Iteration Time、Debuggabilityを合わせて最適化する。

## 14. 失敗しやすい設計

### DemoのRuntime msだけで判断する

小空間・少数Networkでの0.x msはProduction Scaleを保証しない。

### Training TimeをPipeline Costへ含めない

16時間BakeはRuntimeが高速でもIterationを破壊する。

### Visibility問題をNetwork Sizeだけで解こうとする

本質がWeightingならGI全体を予測する必要がない。

### Bake用NetworkをRuntimeへそのまま持っていく

Generator CapacityとRuntime Costを分離できるなら、Runtimeに大きなNetworkを保持する理由は薄い。

### Quantizationを最後の最適化として扱う

Production Memoryが厳しいなら、Representation設計時点でCoefficient数、Precision、Sparsityを決める。

## 15. Game / Unityへ応用するなら

以下は資料から導く応用案であり、資料そのもののUnity実装ではない。

UnityならBake ToolをEditor側へ置き、RuntimeにはProbe Position、Irradiance、Compact Weight Coefficientsだけを持たせる構成が考えられる。

```text
Editor / Offline
Visibility Capture
   ↓
Training
   ↓
Coefficient Asset
   ↓
Build

Runtime
Probe Grid + Coefficients
   ↓
Burst / Compute / Shader evaluation
```

多数ProbeをCPU評価するならBurst / Jobs、GPU Lightingへ統合するならCompute / Shader評価を候補にできる。ただしどちらが有利かはProbe数、Query数、Memory Layoutで計測する。

## 16. Representation Decision

この資料では3 Figureを残す。

1. **Decision Trail** — Direct MLP → Latent Decoder → Bake-time GeneratorへPivotした理由
2. **Weight Architecture** — Visibilityからper-probe Weighting Functionを生成する流れ
3. **Performance / Memory** — 各案でCostがどう移動したか

旧資料の「Probe WeightだけML化」という一文では、Bake-time GeneratorとRuntime Representationの分離が欠落するため、今回の再構築では明示的に修正した。

## 17. 実装チェックリスト

- [ ] MLで解く対象をLighting全体ではなくProblem Componentへ分解した
- [ ] Runtime Inference CostをProduction Scaleで計測した
- [ ] Bake / Training TimeをIteration Budgetへ含めた
- [ ] GeneratorとRuntime Representationの寿命を分離した
- [ ] Bake後に不要なNetworkをRuntime Buildへ含めていない
- [ ] ProbeごとのVisibility取得方法を固定した
- [ ] 8近傍WeightのNormalization / Invalid Probe処理を定義した
- [ ] Coefficient Precision / Quantization / Compressionを設計した
- [ ] Memory、Bake Time、Runtime Timeを別々に計測した
- [ ] Wall / Doorway / Thin GeometryでLight LeakをVisual QAした

## 18. Evidence Quality

- Source: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- Document ID: `DOC-0D8A799A6DFF`
- Source type: SIGGRAPH Advances 2024 production case study
- Source review: Google Drive原資料を今回再読し、Decision Trailと数値を再確認
- Previous state: `partial / provisional`
- Rebuild decision: Text / Decision Trailを原資料から再確定。FigureはSource Semanticsを保持した再構成図を使用。

資料ではNeural GIが`Call of Duty: Black Ops 6`でShippingされた旨が述べられている。このNoteでは**資料内の主張**として扱い、外部独立検証済みの事実とは区別する。

## 参考資料

- `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- MyResourceCenter Evidence Workspace: `sources/evidence/DOC-0D8A799A6DFF/`
