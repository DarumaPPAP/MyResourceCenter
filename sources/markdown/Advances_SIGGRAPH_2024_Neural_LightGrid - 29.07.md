# Neural Light Grid — ProductionでMLから実用的なLightingを引き出すまで

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: MachineLearning, NeuralLighting, LightGrid, PrecomputedLighting, Inference
level: research-to-production
engine: Production rendering
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- MLをprecomputed lighting圧縮・再構成へ適用する際の試行錯誤
- voxel/MLPベース案の失敗理由とproductionで成立する条件
- quality、memory、inference costを同時に最適化する観点

## 実装・設計へ持ち帰るポイント
- MLはnetwork精度だけでなく、入力feature生成とruntime inference schedulingを含めて評価する
- 失敗案を残すことで「なぜその表現を選ばなかったか」をKnowledgeとして再利用できる
- lighting dataの周波数特性とnetwork capacityを合わせる

## 読むときの注意点
- training set外のscene/layoutで破綻しないか検証する
- GPU inferenceがrendering wave/occupancyを圧迫する可能性がある

## 検索キーワード

`MachineLearning`, `NeuralLighting`, `LightGrid`, `PrecomputedLighting`, `Inference`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


- **原資料**: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- **講演者**: Michał Iwanicki / Peter-Pike Sloan / Ari Silvennoinen / Peter Shirley
- **所属**: Activision Central Technology
- **対象**: Call of Duty系Production Lighting
- **変換方針**: 説明を日本語化し、`MLP`、`ReLU`、`Adam`、`SH`、`DDGI`、`PyTorch`、変数/技術名は英語を維持。

## 1. 問い: MLでPrecomputed Lightingを近代化できるか

Call of Dutyは60 Hzを維持しつつmobileからhigh-end PCまで広いhardwareを対象とするため、runtime GIだけへ全面移行するのは難しい。

従来のprecomputed lightingはruntime costが非常に低い一方、超高解像度化するとmemoryやbake時間が問題になる。

そこで「MLを使ってprecomputed lightingをより高密度・高効率にできないか」が出発点となった。

## 2. MLの前提

Neural Networkを実装観点で見れば、多くの場合は

- Matrix Multiply
- Non-linear activation (`ReLU`, `LeakyReLU`等)
- loss function
- Gradient Descent / Adam
- Backpropagation

の組合せである。

matrix multiplyはlayer widthを増やすと急激にcostが増え、runtime 60 Hz rendererで使えるmodel sizeには厳しい上限がある。

## 3. 失敗案1: VoxelごとにRadianceをMLPへBake

### アイデア

- 約4×4×4 mのvoxelを1つのMLPで表現
- 高解像度（例: 約1 inch）でlightingをprecompute
- networkへposition + directionを入力
- RGB radianceを出力
- 例: `Input -> 128 -> 128 -> Output`, ReLU

品質自体はかなり良かった。

### 問題: Per-pixel evaluationが重すぎる

PS4級では小型MLPでもper-pixel実行は現実的でない。

そこでMLP出力をvirtualized volumeへdecodeし、pixel shaderはtexture + SH evaluationだけにする方式へ変更した。

- page: 4×4×4 texel brick
- page miss時、次frameにComputeでnetworkをevaluate
- directional lighting保存のためnetworkはSHを出力

### SH Reconstructionの注意

SH coefficientを直接predictするとband間のscale差やcorrelationにより学習が不安定になりやすい。

実用上は、9方向のDiffuse RGBを出力してからmatrix multiplyでSHへ変換する方が良かった。

また純粋なL2 lossでは暗部errorを軽視しやすいため、SMAPEのようなrelative error metricが有効。

### Runtimeは成立

128 bricks/frame生成でPS4約1 ms程度。pixel側lookupは非常に安価。

ただし:

- voxel boundary discontinuity
- cascade間の不連続
- 遠距離voxel大型化によるlight leaking
- training未収束noise

が残る。

### 致命傷: Production bake time

小規模test sceneでも:

- 高解像度lighting bake: 1〜2時間（32-core i9）
- 約500 voxel × 約2分/network ≒ 約16時間training（Titan RTX）
- 通常bakeなら約20秒級のscene

Production targetから2桁以上遅く、却下。

## 4. 失敗案2: Latent SpaceへEnd-to-End Bake

Generative Query Networkに着想を得て、radiance distribution自体をlatent vectorへencodeし、shared decoderでruntime reconstructionする案を検討した。

狙い:

- simple lightingは少数sampleでlatent code決定
- complex lightingだけ追加sample
- voxelごとにnetworkを持たず、latent vectorだけ保存

encoder側はある程度期待通り動いたが、decoderが十分な品質を出さなかった。

decoderを大型化すると品質は改善するがcostが破綻した。

- 6 layer × width 512でも4×4×4 brick decode ≈ 3 ms / PS4
- 128 brick/frameなら300 ms超
- width 768〜1024では1 brick ≈ 10 ms級でも品質不足

結論: **高周波で複雑なradianceを極端に圧縮したlatentから復元する要求自体が、60 Hz production budgetに対して大きすぎた。**

## 5. その他の失敗実験

- Smaller voxel
- Convolutional architecture
- Autoencoder / VAE
- LSTM
- Transformer
- Normalizing Flow
- Input encoding各種

いずれも「少し有望に見えるところまで行くと、precompute / runtime / memoryの少なくとも1つが桁違いに高くなる」という傾向だった。

![失敗したML案からNeural Light GridへのPivot](./images/neural_lightgrid__pivot_reconstructed_ja.svg)

*図: 失敗したML案からNeural Light GridへのPivot — **原資料の記載内容・数値を基に再構成***

## 6. Pivot: Light Gridだけを改善する

既存systemのうち、

- Lightmap
- Skylight
- Light Grid

を比較すると、Light Gridはdynamic object / volumetric effect向けに数万lookup/frame程度で使われ、signalのspatial frequencyも低い。

そこで、**MLで高周波lightingそのものを生成するのではなく、Irradiance Volumeのprobe blending weightだけを学習する**方向へ縮小した。

## 7. Irradiance Volumeを最適化問題として捉える

通常のIrradiance Volumeはtrilinear interpolation等でprobeをblendするが、geometryを無視するためwall越しlight leakingが起きる。

従来はvisibility、probe nudging等のad-hoc対策を使う。

講演の重要な考え方は、probe reconstructionを

> 「probe radianceとspatial weighting functionを選び、domain全体のradiance reconstruction errorを最小化する問題」

として定式化すること。

つまり`Φp`（各probeのweighting function）を固定trilinear kernelではなく、geometry-awareな関数として持つ。

## 8. Weighting Functionの生成

直接global optimizationすると全probeが相互依存して遅いため、各probeごとに独立生成する。

### Discretization

- probe周辺に8192 random support points
- 各pointは近傍32 pointへのvisibilityを保持
- 約262,144 connection / probe pattern
- point patternは全probeで共通

### 初期化とDiffusion

1. Probe centerからvisibleなpointにtrilinear weightを与える。
2. 未寄与pointはvisible neighborからweightをgather。
3. Gaussian falloffで2回程度diffusion。

結果としてweightは:

- free spaceではsmooth
- wallで止まる
- small obstacleはある程度無視
- large obstacleを回り込む

という直感的な形になる。

### Visibility高速化

connectionを8-wide BVH、3 levels等でgroup化し、scene BVHとhierarchicalに交差判定する。

典型的な約200k probes sceneでもvisibility計算は1分未満級まで短縮できた。

## 9. Probe Lightingの生成

probe値自体も単一点samplingではなく、weighting support領域でradianceを積分する。

- 8192 support point全部を高品質bakeしない
- 256 pointをk-means等で選んでlighting計算
- mutual visibilityを使ってvisible neighborへpropagate
- weighting functionを掛けて積分

これによりcubemapのようなpoint-sampled probeよりspatial aliasingが減り、probe位置の微小変化に対するlighting変動も抑えられる。

![Geometry-aware weighting function / Tiny MLP / Adaptive hierarchy](./images/neural_lightgrid__weighting_reconstructed_ja.svg)

*図: Geometry-aware weighting function / Tiny MLP / Adaptive hierarchy — **原資料の記載内容・数値を基に再構成***

## 10. Weighting Functionを極小MLPへ圧縮

Runtime representation:

```text
3 -> 8 -> 8 -> 1
LeakyReLU
```

入力はprobe local XYZ、出力はweight 1値。

TrainingはL2 loss。

PyTorchはこの極小networkを大量に個別学習する用途ではoverheadが大きく、CPU版でcustom implementationの約100×遅いcaseがあった。GPU PyTorchでもcustom CPUより約15%高速な程度。

そのためAdamとbackpropagationを独自最適化した。

## 11. ProbeがGeometry内にある場合

center visibilityだけでは空weightになるため別経路を使う。

1. support point全部のlightingを生成。
2. RGB spaceでcluster。
3. 最大clusterを選ぶ。
4. 3D space上でconnected componentを求め最大componentを選ぶ。
5. そのpointへtrilinear initial weight。
6. 通常のvisibility diffusionへ繋ぐ。

probeを物理的にnudgeするhackではなく、weighting function側で解決する。

## 12. Adaptive Hierarchy

Probeはfactor 4のsubdivision treeで管理。

- 最大3 levels
- node payloadは 2×2×2 / 3×3×3 / 5×5×5 probe brick
- 隣接node間でedge/corner probe共有
- sampling時にtreeを辿り、サイズの異なる近傍probeを最大8個程度gather

## 13. HypernetworkでTrainingそのものをApproximate

Custom optimizerでも60〜80 weighting functions/sec程度で、大mapは約1時間かかる。

そこで「weighting function → MLP coefficients」というtraining process自体を別networkで近似する。

### Generator Network

- Hypernetwork / Meta-learningに近い考え方
- 約4 TBのweighting function training data
- input: weighting functionのPCA projection 512 coefficients
- 6-layer MLP
- LeakyReLU + skip connections
- offline PyTorch GPU training: 約18時間（1回のみ）
- bake時はcustom SSE CPU inference

Generator Network出力で誤差が十分小さければ即採用し、誤差が大きいprobeだけAdamでrefineする。

これによりdirect optimizationの約50〜60 functions/secに対して、Generator Networkは約60,000 probes/sec級まで高速化した。

## 14. Precomputation実測

AMD 5995WX / 64 coreでの例:

| Scene | Probes | Visibility | Function生成 | Lighting | Functions | Generator | Refine対象 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 138,645 | 22s | 7s | 62s | 49,211 | 1.8s | 3,186 |
| B | 193,162 | 46s | 10s | 84s | 98,721 | 3.8s | 4,070 |
| C | 386,922 | 93s | 20s | 152s | 223,992 | 8.5s | 11,002 |
| D | 33,815 | 7s | 2s | 17s | 19,071 | 0.5s | 2,562 |
| E | 301,138 | 86s | 16s | 114s | 143,868 | 5.3s | 8,074 |

identical weighting functionはde-dupするためprobe数とfunction数は一致しない。

![Neural Light GridのMemory / Runtime評価](./images/neural_lightgrid__performance_reconstructed_ja.svg)

*図: Neural Light GridのMemory / Runtime評価 — **原資料の記載内容・数値を基に再構成***

## 15. Memory比較

| Scene | Neural Light Grid | 旧Tetrahedron | DDGI概算 |
|---|---:|---:|---:|
| A | 31.2 MB | 58.9 MB | 139 MB |
| B | 57.0 MB | 81.3 MB | 195 MB |
| C | 125 MB | 163 MB | 390 MB |
| D | 10.6 MB | 15.5 MB | 34.1 MB |
| E | 84.5 MB | 126 MB | 303 MB |

旧system比で概ね33%程度memoryを削減。DDGIは各probeのdepth mapがmemoryを押し上げる。

Cornell Box比較では:

- 2×2×2: DDGI 約8.5 KB、NLG 約4 KB
- 9×9×9: DDGI 約750 KB、NLG 約183 KB

NLGはlow density時もweightがsmoothに変化する点が特徴。

## 16. Runtime性能: MLP版

1080pでper-pixel evaluationした参考値:

| Platform | Hierarchy Traversal | Function Eval | Total |
|---|---:|---:|---:|
| PS4 Pro | 1.75 ms | 3.35 ms | 5.10 ms |
| PS5 | 0.58 ms | 0.98 ms | 1.56 ms |
| RTX 3090 | 0.39 ms | 0.51 ms | 0.90 ms |

Productionではper-pixelではなくauxiliary 3D textureへresampleする。

約65k probe lookup相当のresampled pathでは:

- PS4 Pro: 約0.22 ms
- PS5: 約0.08 ms
- RTX 3090: 約0.06 ms

この「MLを直接pixel shaderで使わず、低頻度queryのcache generationへ使う」点がproduction成立の鍵。

## 17. Alternative: Product Field

MLP evaluationをさらに軽くするため、ReLU Fieldを拡張した**Product Field**も試した。

元のReLU Fieldはdiscontinuity表現に強いが、gradient方向に制約がある。

Product Fieldでは:

- 1つ目のlearned field: ReLU系、hard edge担当
- 2つ目のlearned field: sigmoid系、smooth variation担当
- 最終値: 2 fieldの積

とする。

### 可変Resolution

3³ / 5³ / 7³ / 9³等、function complexityに応じてfield resolutionを変えられる。resolutionごとにHypernetworkを持ち、最適resolutionを選ぶ。

### Runtime

| Platform | Hierarchy | Product Field Eval | Total |
|---|---:|---:|---:|
| PS4 Pro | 1.75 ms | 0.50 ms | 2.25 ms |
| PS5 | 0.58 ms | 0.21 ms | 0.79 ms |
| RTX 3090 | 0.39 ms | 0.10 ms | 0.49 ms |

Function Evalは大幅に軽くなり、Hierarchy Traversalが支配的になる。

ただしProductionではauxiliary textureへresampleするため実利益が小さく、移行costに見合わず現状はMLP版を継続している。

## 18. Drawbacks

- 依然としてvolumetric representationなので完全にleak-freeではない
- Surface直上を高精度reconstructionする用途ではより厳密なrefinementが必要
- Production use-caseではsurface直上を直接sampleしないため多少sloppyでも許容できる

## 19. 結論

### MLはSilver Bulletではない

Production rendererではtraining costだけでなく**inference cost、memory、authoring iteration**を同時に満たす必要がある。

巨大modelが成立するoffline AIと、60 HzでGPU budgetが数msしかないrendererは前提が全く違う。

### 成功した理由

最終的にMLへ求める仕事を大幅に絞った。

失敗方向:

> 「MLに高周波で複雑なlightingそのものを生成させる」

成功方向:

> 「Irradiance Volumeのgeometry-aware weighting functionという、低次元で狙いの明確な問題を極小modelで近似する」

### Runtime Game MLへの見解

講演者の見解では:

- Production / Authoring: ML活用は非常に有望
- Animation / Physics / Gameplay: 小規模targeted modelなら有望
- Rendering: Super Resolution、AA、一部Post FX、極小targeted modelなど限定領域
- 「AI renderingが従来renderingを近い将来全面置換」は支持しない

## 20. 主要ポイント

- Neural Networkを使うこと自体より、**問題設定をnetwork budgetに合わせて縮める**ことが重要。
- Probe blendingをad-hoc補間ではなくerror minimizationとして定式化する発想が核。
- Hypernetworkで「小networkを学習する処理」自体を近似するとProduction bake時間を大きく削れる。
- Direct per-pixel MLより、低頻度evaluate → cache/resampleするarchitectureの方が現実的。
- ML導入は画質だけでなく、bake time・memory・runtime・toolingすべてで判断する。

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
