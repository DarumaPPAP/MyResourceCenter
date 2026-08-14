# GPGPU × クロスシミュレーション — PBDからUE5 GPU最適化まで

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_110_pages
coverage_status: complete
language: ja
source_id: 14T_tNrdLaMUYXHRW8OepFA-cbAxSqvQw
document_id: DOC-548602632A1C
-->

## この資料で分かること

- Position Based Dynamics（PBD）を使ったRealtime Clothを、Structure / Shear / Bending Constraintで組み立てる基本。
- Constraint並列更新で起きるRace Conditionに対し、Gauss-Seidel + ColoringとJacobi + Atomicをどう比較したか。
- Simulation Meshの変位をRender Meshへ埋め込むSimple Offset / TBN Offsetの使い分け。
- UE5 PluginとしてVertexFactory / Deformer Graphを深く改造せず、WPO + Texture経由で変位を渡す判断。
- 「GPUへ移せば速い」では終わらず、SoA、分岐削減、Solver統合、Dispatch削減、Fetch Timingまで詰めていく最適化のDecision Trail。
- うまくいかなかったGather化やMorton Sortも含め、測定結果から次の仮説を選ぶ実践的な最適化手順。

## 情報境界

本NoteはGoogle Drive原本PDF 110ページのText Layerを全範囲Reviewして再構成した。`0.99→0.95 ms`、`0.95→0.81 ms`、`0.81→0.65 ms`、最終の約`0.05 ms`等は講演内の特定Mesh / GPU / Parameter / Measurement条件でのReference Caseであり、UE5やGPU Cloth一般の性能保証ではない。RTX 3050をPS5相当のProxyとして用いた比較もSource自身が近似的な検証と位置づけており、Console実機値として扱わない。

## 1. Cloth Simulationを「頂点を動かす」からConstraint Problemへ置き換える

資料ではRealtime Clothを、各頂点へ重力を与え、Massを持たせ、PBDで形状Constraintを満たす問題として説明する。

PBDの直感的な役割は「2点間の距離を一定に保つ」ことだが、実際にSolverが処理する単位はVertexそのものではなく、Vertex Pairを結ぶ**Constraint**である。

![PBD Constraints](./images/cedec2026_007_pbd_constraints_ja.svg)

主要Constraintは3種類。

| Constraint | 役割 |
|---|---|
| Structure | 縦横の距離を維持し、布の骨格を作る |
| Shear | 斜め方向の距離を維持し、剪断変形を抑える |
| Bending | 1つ飛ばした隣接点との距離を保ち、丸み・曲げ抵抗へ寄与 |

これらが相互作用して初めて布らしい挙動になる。1種類だけを「物理」と考えるのではなく、**どのConstraintをどの強さで組み合わせるか**が見た目のControl Surfaceになる。

## 2. Constraint SetupはUVをTopology Mapとして使う

複雑なSkirt等では、Mesh TopologyからStructure / Shear / Bendingを毎回頑健に復元するのは面倒になる。SourceではUV座標を利用し、格子状の関係と上下左右の基準を明確化してConstraintを構築する。

UVを単なるTexture Coordinateではなく、Simulation GridのAuthoring Dataとして再利用することで、穴あき・結合を含む形状も比較的単純なSetupへ落とす。

この判断は後半のMemory Layoutにも効いており、UV由来のConstraint配置が結果的にかなり良いLocalityを持っていたため、後で試したMorton Sortが改善しなかったという伏線にもなる。

## 3. GPU化の本当の問題は「同じVertexへ同時Writeする」こと

Constraint数はVertex数以上になり、同じVertexを複数Constraintが共有する。Source例では最大12 Constraintが同じVertexを参照するため、全ConstraintをそのままGPUで同時実行するとWrite Raceが起きる。

このRaceを避ける代表案として、講演ではGauss-SeidelとJacobiを比較する。

![Jacobi Parallelism](./images/cedec2026_007_jacobi_parallelism_ja.svg)

### Gauss-Seidel + Coloring

競合しないConstraint GroupへColorを割り当て、Groupごとに順番に解く。

- 結果を即時反映でき、収束が速い。
- 競合しないのでAtomicを避けやすい。
- 一方でColoring Setupが必要。
- Group数に応じてDispatchが増え、講演例では1→12回になる。
- 収束が速すぎることで「スンッ」とした揺れになり、好みの動きから外れる場合がある。

### Jacobi + Atomic

Read側は予測座標を固定し、各Constraintが算出した移動量を別BufferへAtomic加算する。最後にまとめて反映する。

- Coloringが不要。
- Constraint Solveを1 Dispatchへまとめやすい。
- 全Constraintが同じ古い状態を読むため並列性が高い。
- Atomic性能がDevice依存。
- 遅延更新なので収束が遅く、移動量の減衰次第で荒ぶる。

Sourceでは**揺れ方の好み**と**負荷懸念**からJacobiを採用する。Algorithm SelectionをAccuracyだけで決めず、Visual CharacterとGPU Execution Costを同じ判断へ入れている点が重要である。

## 4. Simulation ResultをRender Meshへどう埋め込むか

Simulation MeshとRender Meshが同一Topologyとは限らないため、Simulation Vertexの結果を表示Meshへ渡すEmbeddingが必要になる。

Sourceでは2方式を整理する。

- **Simple Offset**: Simulation Vertexの移動量をそのまま加算。薄い布に向く。
- **TBN Offset**: OffsetをTangent / Bitangent / Normal基準へ分解して適用。Tail等のVolumeを持つ部位に向く。

Simple Offsetを立体部位へ使うと、回転した際に立体感が潰れて平たくなる。TBNを使えばLocal Frameへ変位を保持できるため、Orientationが変わってもVolume感を保ちやすい。

## 5. UE5 PluginではWPO + Textureを境界にする

![Embedding / WPO Pipeline](./images/cedec2026_007_embedding_wpo_pipeline_ja.svg)

Plugin化ではSimulation結果をRender Pipelineへどう渡すかが別問題になる。

SourceではVertex Bufferを直接経由した変位はPluginとして非現実的と判断し、VertexFactory / Deformer Graphは拡張可能だが保守性・安定性に懸念があるとして、**World Position Offset（WPO）を境界にする**。思想はVATに近い。

Editor側で変位対象SectionへUnique UVを付与し、そのUVでSimulation Result TextureをLookupしてWPOへ渡す。変位するSectionだけへUV領域を割り当てることでTexture Sizeを抑え、VRAMも節約する。

利点はEngine内部へ深く食い込まず、WPOのContractが保たれる限りPlugin側を維持しやすいこと。欠点としてSourceはWPO利用時のVertexOnly Shader適用制限を挙げる。

ここでも「最短Runtime Path」だけでなく、**Pluginとしての保守性**をArchitectural Constraintへ入れている。

## 6. GPGPUへ移しただけでは約1.08 ms — CPU設計をそのまま持ち込まない

最初のGPGPU ClothはSource例で約1.08 ms。PBDそのものは軽くても、Constraint数・Memory Access・Dispatch・Atomic等の実行形態がCostになる。

講演はここから「GPUと相性が良いAlgorithmだから速いはず」という期待を捨て、実装をGPU向けに作り直していく。

### AoS → SoA

CPUでは1 ElementのDataをStructへまとめるAoSが扱いやすい。一方GPUでは必要Fieldだけ連続AccessできるSoAが有利になりやすい。SourceでもCloth参照DataをSoA方向へ分離する。

ただしStructuredBuffer Slotを圧迫するTrade-offがあり、SoAなら常に正解という話ではない。**Access Patternに合わせてLayoutを選ぶ**ことが本質である。

## 7. 分岐を消す — 「計算しない」よりWaveを揃える

PBDで移動量0のVertexをEarly ReturnするのはCPU的には自然だが、GPUではThreadごとにReturn TimingがずれるとWave内Divergenceが発生する。

Sourceでは0移動ならBranchで抜ける代わりに、0を乗算して同じPathを通す方法へ変更する。加えて`length`相当を加算・乗算・逆平方根等へ分解する。

結果は講演条件で約`0.99 → 0.95 ms`。効果の大半はBranch削減で、`length`置換は小さいと明示される。

このCaseから分かるのは「命令数が少ない=速い」ではなく、**Wave全体が同じ仕事をしているか**もCost Modelに含める必要があることだ。

## 8. Gatherへ変えればAtomicが消える？ — 実測では逆に遅くなった

Constraint-base Scatterは1 Constraintが2 Vertexへ書くためAtomic Conflictを持つ。そこでVertex-base Gatherにすれば、1 Threadが自分のVertexだけを書けるためAtomicを避けられるように見える。

しかし単純置換したSource実験では約`0.95 → 1.32 ms`へ悪化した。1 ConstraintをA側・B側それぞれから計算するためWorkが重複し、Atomic削減だけでは得にならなかった。

これは重要なFailure Caseで、**同期を消すために計算量を増やした時、どちらが勝つかは実測しないと分からない**。

Gather案自体は後のSolver統合へつながるが、「Atomicを消せば速い」という仮説はそのままでは成立しなかった。

## 9. Solver統合 — Dispatch境界を減らす

従来はPreSolve / SolveConstraints / PostSolveで異なるDispatchを使っていた。Vertex-base処理へ寄せることで各Solverを1 Shaderへまとめ、Shared Memory（LDS）とBarrierを使ってIntermediate Resultを保持する。

講演の統合Solver試作では約`0.95 → 0.81 ms`、Dispatchは`3 → 1`。Source自身がDispatch削減を主要因としている。

ここでのOptimization TargetはShader Arithmeticではなく、**Pass / Dispatch Boundaryそのもの**である。

## 10. Fetch Timing — Memory Latencyを隠す

統合Shader内ではData Fetchを必要になる直前まで遅らせるより、先頭で早めにIssueして、その後の計算中にMemory Latencyを隠せるようにする。

SourceではFetch Timingの変更で約`0.81 → 0.65 ms`。同じData量でも、いつLoadを出すかでGPUの待ち時間が変わる。

これはGPU最適化でよく重要になる「計算量」以外の軸で、**Latency Hidingを意識してInstruction Scheduleを作る**例になっている。

## 11. 超統合Solver — Cloth全体を1 Dispatchへ寄せる

さらにSubstepだけでなくEmbedding / Normal Calculationまで統合し、Cloth Simulation全体を1 Dispatchへ寄せる。

Source中の段階値は次の通り。

| 変更 | 講演内Reference |
|---|---:|
| 分岐等の均一化 | 約0.99 → 0.95 ms |
| 単純Gather化 | 約0.95 → 1.32 ms（悪化） |
| Solver統合 / Dispatch 3→1 | 約0.95 → 0.81 ms |
| Fetch Timing前倒し | 約0.81 → 0.65 ms |
| Substep統合 | 約0.65 → 0.36 ms |
| Embedding追加 | 約0.36 → 0.37 ms（僅かに悪化） |
| Normal統合 | 約0.37 → 0.25 ms |

![Optimization Journey](./images/cedec2026_007_optimization_journey_ja.svg)

この表は単純な累積Speedup Chartとして読むべきではない。測定PointごとにShader Scopeや条件が変わっている。重要なのは、**仮説→計測→次のBoundaryを削る**という順序である。

## 12. Morton Sortは悪化 — 既存Layoutがすでに良かった

Cache Locality改善を狙ってSimulation MeshをMorton Sortしたが、Sourceでは約`0.25 → 0.27 ms`へ悪化した。

理由として、UVベースで構築したConstraintがMemory Layout上すでにかなり良い状態だったと説明される。一般論として有効なSpatial Sortも、既存Data OrderがProblemを持っていなければOverheadだけ増える。

**Optimization Techniqueを適用する前に、現在のLayoutが本当に悪いかを確認する**べきだという分かりやすいCaseである。

## 13. 最終Reference — 約0.05 ms / 14枚でも約0.05 ms

実際のParameterへ戻したSource計測では約0.05 ms。14枚を揺らしたCaseでも約0.05 ms程度とされ、Overlapの恩恵が示される。また960→256 Vertexでも見た目が良さそうだったというContent-side Reductionも示される。

ただしこれを「14 Clothが0.05 msで動く」と一般化してはいけない。GPU、Mesh、Constraint、Async overlap、ParameterがSource固有である。

Source後半ではRTX 3050をPS5に近いTFLOPS Proxyとして比較し約2倍程度の負荷増を示すが、これもHardware Architecture差を無視できないためConsole性能の代替測定ではない。

## 14. Optimizationの目的は「余裕」ではなく選択肢を増やすこと

講演終盤では、軽量化によってGauss-Seidel等の別Solver Choiceも再び現実的になると述べる。

Performance Optimizationは単にFrame Timeを削る作業ではない。Budgetが小さくなれば、より高いVertex数、別Constraint、Visual Quality、別Solver、複数Cloth等を選べる。

```text
Algorithmを作る
    ↓
GPUへ移す
    ↓
Race / Memory / Dispatch / Divergenceを観測
    ↓
仮説ごとに1つ変える
    ↓
悪化Caseも残す
    ↓
Boundaryを統合してCostを下げる
    ↓
余ったBudgetをDesign Optionへ戻す
```

この資料の最も価値が高い部分は、PBDの式そのものより、**GPU向けのCost Modelへ設計を段階的に翻訳し、失敗も測定して次のDecisionへ使う過程**である。
