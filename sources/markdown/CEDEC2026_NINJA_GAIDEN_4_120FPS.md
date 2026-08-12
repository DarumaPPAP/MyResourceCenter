<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: PerformanceOptimization, 120FPS, GPUOptimization, CPUOptimization, JobSystem, Profiling, ContentOptimization
level: production / optimization
engine: PlatinumGames custom engine / DirectX 12
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
source_pages: 169
original: NINJAGAIDEN4_120FPSへの道_CEDil.pdf
-->

# NINJA GAIDEN 4 — 120fps達成の道

## この資料で分かること

この講演の価値は、個別の最適化Tipsを大量に並べていることだけではない。

中心にあるのは、**120fpsを「最後に達成する性能目標」ではなく、制作中ずっと守るProduction Contractとして扱ったこと**にある。8.3msという厳しいFrame Budgetを前提に、使わないFeatureを決め、Gameplay Situationごとに目標を分け、CPU / GPU BudgetをCategoryへ分解し、Profilerを担当者までつなぎ、Content側へQuality調整権限を渡している。

この資料から特に再利用しやすいのは次の考え方。

- 120fpsを後工程のOptimization Sprintへ押し込まず、Feature / Content Rule / Measurementを早期に固定する。
- 平均fpsだけでなく、`OK / Safe / NG / Hitch` を分離して「平常・悪化・瞬間負荷」を別々に扱う。
- 全Stageを一気に最適化せず、異なるBottleneckを代表する地点で勝ちパターンを作る。
- GPU / CPUの総Budgetだけでなく、Category Budgetまで落としてProfilerへ接続する。
- 最適化をEngineerの個人作業にせず、QA → 調査 → Owner → 修正 → QA確認というProduction Loopへする。
- Rendering Pipeline、Job System、Hierarchy Updateなどは局所的な高速化ではなく、処理構造そのものを変える。
- Qualityを単純に落とすのではなく、Artistが見た目を確認しながら調整できるKnobをEngine側が用意する。

---

## 120fpsを「後から行う最適化」にしない

120fpsでは1Frameに使える時間は約 **8.3ms**。30fpsの33.3ms、60fpsの16.6msと比較すると、CPU / GPUの両方を極端に短い時間へ収める必要がある（p.8）。

プロジェクトはPlayStation 5 / Xbox Series X|S世代としての描画Qualityを求めつつ、Native 120fpsを要件にした。ところが2024年8月初頭は、計測地点が約23〜27msで、30fps未満の場所も多数あり、GPU Bottleneckが多くCPUも追従できていなかった（pp.28-30）。

そこで最初に行ったのが「何を高速化するか」より**何をやらないかを決めること**だった（p.17）。

- Sea / Terrain / NavMeshを使わない。
- 動的更新を減らし、Bakeベースで作る。
- 資料上「Unreal Engine 4世代」と表現されるStreamingへ割り切る。
- Nanite / Dynamic GIを断念する。
- Frame Generationを使わない。
- 120fpsを維持しながらGraphics / Performanceを作り込む。
- 「後から最適化」では間に合わない前提を置く。

重要なのは、このFeature選択が普遍的な正解ということではない。**8.3msを守れる制作可能領域を先に定義し、その中でQualityを作る**という順序が採用されたこと。

### すべてのSituationを同じ120fpsへしない

最適化ResourceはBattle中のGameplayへ集中する（pp.18-19）。

| Situation | Performance Target | Production上の考え方 |
|---|---:|---|
| Boss Battle | 115〜120fps（8.3〜8.7ms） | Action体験を最優先 |
| 道中 / ザコ戦 | 105〜110fps（9.1〜9.5ms） | QualityとPerformanceの両立 |
| Beautiful Corner | 80〜100fps（10〜12.5ms） | Battleのない背景Qualityを優先 |
| Cutscene | 最適化対象外 | 全編Pre-rendered |

つまり「120fps Mode」という名前でも、全Situationへ同じBudgetを強制していない。**Gameplay価値に応じてPerformance Budgetを変える**。

---

## 30fps未満から全Stageへ — 勝ちパターンを作って展開する

![120fps達成までのProduction Timeline](images/ng4__120fps_timeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.15, 26-47）。*

2024年8月はEngine側の仕組みやGlobal設定で対応できる改善を進めたが、8月末には限界が見えた。Assetの設定や作り方はEngine Engineerだけでは直せないため、9月からArtist / Game Programmerを巻き込む（pp.31-34）。

HLOD、表示切替、VFXなどContent側へ最適化を広げ、Xbox Series Xでは60fps以上へ到達した一方、PS5はより負荷が高く追加改善が必要だった（p.35）。

### 全Stageではなく、異なる問題を代表する3地点を先に攻略する

10月はVertical Slice内から3地点を選んだ（p.37）。

| 地点 | Zone | 代表させた問題 |
|---|---|---|
| 極楽通り | Beautiful Corner | 描画負荷 |
| 2章 Rail移動 | 道中 / ザコ戦 | 高速移動に伴うStreaming / Load |
| 1章 Boss | Boss Battle | CPU負荷 |

この3地点で120fps要件を満たせれば、そこで確立した手法を全体へ展開できるという仮説を置いた。

実際にはLevel Streaming、同期生成、Thread Priority、SpinLock集中、Wwise更新中のMain Thread Accessなど、Hitch原因も多数発生した（p.38）。それらを潰し、10月に3地点、11月末にVertical Slice全域へ広げ、その後「Roller作戦」として全Stageへ展開し、2025年2月に全Stageで120fps要件を達成した（pp.39-46）。

この進め方のポイントは、**最適化Techniqueを先に全体適用するのではなく、Bottleneck種類のCoverageを持つ代表地点で再利用可能な勝ちパターンを検証したこと**にある。

---

## 「平均fps」ではなくOK / Safe / NG / Hitchを別々に見る

単純な平均fpsでは、数Frameだけ発生するVFX負荷やStreaming Hitchを隠せる。そのため、達成条件を複数Lineへ分けた（pp.20-23）。

![OK Safe NG Hitchの閾値](images/ng4__acceptance_thresholds_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.19-23）。*

| Line | 何を保証するか | 判定の考え方 |
|---|---|---|
| OK | 安定して目標fpsで遊べる | 10Frame平均でTarget達成Frameが50%以上 |
| Safe | 「処理負荷未達」と感じる割合を抑える | 10Frame平均でSafe Line超過が10%以下 |
| NG | 数Frameだけ重くなる場所を検出 | NG Line超過を許容しない |
| Hitch | 操作中の「ひっかかり」を検出 | 1Frameでも20ms超過を検出 |

Boss Battleでは、OK 8.7ms、Safe 9.1ms、NG 11.1ms、Hitch 20ms。道中 / ザコ戦では9.5 / 10.0 / 12.5 / 20ms、Beautiful Cornerでは11.7 / 12.5 / 16.6 / 20msというLineを置いた（pp.22-23）。

資料のBoss例では、100Frame中にNG相当10Frame、Safe相当40Frame、OK相当50Frameがあっても、平均は約9.1ms / frame、約109.9fpsになる（p.23）。

平均値だけを見ると「十分速い」に見える。それでも瞬間負荷を別Lineで捕捉するのは、**Performance Metricを平均値ではなくPlayer Experienceへ接続するため**。

---

## 最適化をProduction Loopへ変える

Vertical Slice全体へ展開する段階では、最適化を個人のProfiler作業からTeam Workflowへ変えた（pp.41-45）。

![Performance問題をOwnerへ流すProduction Loop](images/ng4__optimization_swimlane_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.41-45, 124-132）。*

基本Flowは、

`QA Problem Report → Engine一次調査 → 担当者割当 → 担当者が最適化 → QA修正確認`

という形。

12月以降はさらに、

- `Hitch / NG / Safe / OK` を全Stageで自動Check。
- 未達地点は自動録画。
- 最適化Task × 計測地点 × 担当者 × 区画優先度で進捗管理。
- 担当者の得意領域を確認してTaskを分配。
- 最新PerformanceをSlackへ共有。

という運用へ進めている（p.45）。

ここでPerformance Optimizationは「重い場所を見つけて直す」から、**大量の問題を検出し、OwnerへRoutingし、修正結果を再確認するProduction Pipeline**へ変わっている。

---

## GPU / CPU Frame BudgetをCategoryへ分解する

120fpsの8.3msだけをGoalにしても、どこを直すべきかは分からない。

そこでGPU / CPUをCategoryへ分け、それぞれにTargetを割り当てた（p.54, p.105）。

![GPU CPU Frame Budget](images/ng4__frame_budgets_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.54, p.105）。*

### GPU Budget

| Category | Target |
|---|---:|
| Opaque | 3.3ms |
| Translucent | 2.7ms |
| Shadow | 0.4ms |
| Filter | 1.2ms |
| Hair | 0.3ms |
| Feature | 0.1ms |
| Others | 0.3ms |
| **Total** | **8.3ms** |

Opaqueは物量のため40%を取り、Translucentも削減方針を取ってなお2.7msを必要とした。FilterではUpsamplingのWeightが大きかった（p.54）。

### CPU Budget

CPUは8.3msから固定処理0.6msを除いた**7.7ms**を配分した（p.105）。

| Category | Target |
|---|---:|
| Rendering | 2.7ms |
| Transform | 1.3ms |
| Behavior | 0.9ms |
| Entity | 0.9ms |
| Physics | 0.3ms |
| Animation | 0.2ms |
| VFX | 0.8ms |
| GUI | 0.2ms |
| Others | 0.4ms |
| **Total** | **7.7ms** |

BudgetをCategory化することで、「GPUが重い」「CPUが重い」ではなく、**何がTargetを超過したかをProfilerで直接扱える状態**にしている。

---

## GPU — Pass構造そのものから無駄を減らす

描画基盤はDirectX 12世代API、Shader Model 6.6、Agility SDK、Bindless Resource、Deferred Rendering、FSR2を共通Upscalerとして組み込んだ構成（p.51）。

重要なのは、個別Shaderを速くするだけでなく、**Pass構成から重複計算と不要なPixel Shader起動を消していること**。

![120fps向けDeferred Rendering Pipeline](images/ng4__render_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.51-99）。*

### ComputeSkinning — 一度計算して複数Passで再利用

Skinningを前段Compute Shaderへ分離し、UAVへ出力した結果をDepth / Shadow / Opaque等で使い回す（pp.69-70）。

ただし出力BufferのMemory Costがある。同一Meshを大量InstanceするCaseでは不利になり得るため、Vertex Shader Skinningも選べるようにしている。

これは「Compute Skinningが常に正解」ではなく、**重複Compute CostとMemory Costのどちらが支配的かで経路を選べる設計**。

### Early Depth — Pixel Shaderを動かさない・動かすPixelを減らす

OpaqueでAlpha Blendせず、discardせず、Pixel ShaderからDepthを書き換えない場合は、Vertex Shader出力時点でZが確定する。EarlyOpacityではDepthだけを書き、Pixel Shaderを不要にする（p.72）。

Masked / Dither / DepthOffset / discardが必要なMaterialでは、先にDepthを作り、後段でDepth Testに落とせるPixelを増やす（p.74）。

GBuffer側ではDepthEqualを使い、Visible PixelだけでPixel Shaderを実行する（p.77）。

### Translucent — 高速化するより「描かない」方向へ寄せる

資料がTranslucentの主要問題として挙げるのは、

1. Overdraw / Alpha TestによるPixel Shader起動数。
2. 多彩なMaterial / ShaderによるContext Roll。

の2点（p.86）。

対策は独立したTechnique群なので、無理に1本のFlowへまとめず個別に読む方が正確。

- Hairを120fps ModeでTranslucentからMaskedへ変更（pp.81-82）。
- 距離 / SituationでTranslucent / Masked / Opaque、Shading、Shadow Cast、Fog等を軽量経路へ切替（pp.83-84）。
- Blood等にOpaque VATを利用（p.87）。
- Particle Billboardの透明領域を避ける形状Meshを作り、描画Pixelを資料例で約7割程度まで削減（p.88）。
- Camera Distanceや120fps Flagで不要Particleを非表示（p.89）。

### Throughput / Resource Accessは個別のTrade-offとして扱う

FSR2はPlatform共通UpscalerとしてPost Process後に実行し、TranslucentのDetail消失にはReactive Maskを使う（p.91）。瞬間負荷時にはDynamic Resolutionで内部解像度を段階的に下げ、最大864pまで落とす（p.95）。

Bindless Resourceは異なるResourceを使う描画をInstancingしやすくし、Draw Call削減とMaterial Resource制約緩和に効く。一方、Root Descriptor TableよりAccessが若干遅く、Wave内の異なるResource Indexでは`NonUniformIndex`が必要（p.93）。

GPU Particleや一部LightingはAsync Computeへ移す（p.94）。

さらにGPU Budgetを空けるため、GPU CullingをCPU側のSoftware Occlusion Cullingへ移した（p.96）。IntelのMasked Software Occlusion Cullingを参考に、低解像度Software RasterizationとBox / Plane Occluderを利用する。

AppendixではRender Targetを`R16G16B16A16_FLOAT`から`R9G9B9E5_SHARED_EXP`へ変更して64bit→32bitへ落とす、Shader Hash SortでContext Rollを減らし約1ms改善した例、Wave32 / Wave64のPlatform別Profileなども紹介される（pp.156, 160）。

これらを1枚の「GPU最適化フロー」にしないのは、**独立Technique同士へSourceにない因果関係を作らないため**。

---

## CPU — GameThreadを中心にしない

CPU側の方針は、Target Hardwareの8Core / SMTによるHardware Threadを活用し、IdleとCache Miss待ちを減らすこと（p.101）。

そこで「GameThreadを速くする」のではなく、**GameThread中心という構造を避ける**。

![Dependency-driven Job System](images/ng4__job_system_architecture_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.101-105）。*

GameThreadはBottleneckになりやすく、WorkerThreadは実行Timing制御が難しいため、専用GameThreadを中心にせずJob Threadへ処理を統一した（p.102）。

Job SystemはDependency解決型。

- JobをGroup化。
- Group間へ実行Dependencyを設定。
- DependencyがないGroupは並列実行。
- Group内でも重い処理を優先。

最終的なDependency Graphは**124 Group / 22,000 Job**。高負荷な多人数BattleではCPU使用率約**87%**が示されている（pp.103-104）。

### Lockは「速いPrimitive」より「競合しない構造」を先に考える

MutexよりSpinLockが適する場面はあるが、並列Accessが増えるとSpinLock取得失敗が増え、多Core WorkstationではFreezeするCaseもあった（pp.106-107）。

そのため先に、

- ThreadLocalへ結果をまとめ、後でMerge。
- 同時Thread数を制限。
- Lock区間を最小化。

してContentionを減らす。

SpinLock自体にもRetry回数に応じたRandom Wait / `_mm_pause()` / Yieldを入れ、資料上の例で**9.97ms → 9.00ms**へ改善している（pp.108-109）。

この数値はScene / Platform / Build条件が本文だけでは完全に特定できないため、一般性能としては扱わない。

Affinity MaskではJobThreadとRHI / RenderThread等を分け、資料上**8%改善**を確認（p.110）。Physical Coreへまとめる案と分散案を計測し、まとめる方式を採用した（p.111）。Wwise内部Threadへの対応も必要だった（p.112）。

---

## Hierarchy更新をDependency-aware Queueへ変換する

TransformのようなHierarchy更新では、Object単位の即時更新を続けると二重更新やDependency待ちが起きる（pp.113-119）。

![Hierarchy更新のRequest Queue化](images/ng4__hierarchy_update_flow_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.113-119）。*

採用Flowは次。

1. DirtyFlagを付けながら更新Requestを収集。
2. AncestorにDirtyFlagがないRoot Requestだけ抽出。
3. RootをUpdate Queueへ投入。
4. WorkerがRootを処理。
5. Parent完了後にChildをQueueへ投入。
6. 次のWorkerがChildを処理。

Transformは処理時間のばらつきが大きいためWork Stealing Queueを利用し、Activity / Visibilityは更新頻度が低く処理時間が比較的一定なためSpinLock + Queueを使う（pp.113-119）。

Hierarchyを「Recursiveな即時更新」から、**DependencyをQueueで表現する処理**へ変えている。

さらにEntity破棄、Asset Streaming、RHI Resource生成、Material初期化、Graphics Object破棄などを積みやすいAsync Task APIを用意し、Backgroundへ移した（pp.120-121）。

---

## Profiler — 「重い」から「次に誰が何をするか」へ

この資料のProfiler設計は、Timingを詳細に表示すること自体がGoalではない。

**Performance Problemを次の担当者のActionへRoutingすること**がGoalになっている（pp.124-132）。

![Profiler Routing](images/ng4__profiler_routing_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.124-132）。*

段階は概ね次のように分かれる。

| Profiler層 | 役割 |
|---|---|
| QA Profiler | Target未達 / NG / Hitchを検知し、自動録画 |
| CPU / GPU Profiler | Category Budgetのどこが超過したか特定 |
| 確認用Profiler | ENV / Collision / Light / Animation / UI等の担当領域へ絞る |
| 詳細Profiler | Job / GPU MarkerをAsset / Classへ紐付ける |
| PIX等 | Profilerだけで原因が見えない場合のDriver / GPU深掘り |

確認用ProfilerはArtistが深いProfiler解析をしなくても、自分の作業範囲で優先順位を把握できることを狙う（pp.127-129）。

詳細ProfilerではAsset / Classから担当者を辿れるようにし、Performance情報をOrganizationのOwnershipへ接続する（pp.130-131）。

ここまで接続して初めて、Category Budgetが「計測値」から**修正Task**になる。

---

## Content最適化 — Quality判断をArtistへ戻す

Engine側だけではAssetの作り方を直せないため、Contentを知る人がQualityとPerformanceのTrade-offを調整できるよう、多数のKnobを公開した（p.134）。

これはArtistへ最適化を丸投げすることではない。

**Engineが安全に落とせる制御点を用意し、最終的な見た目の許容判断をContent Ownerへ戻す**。

| Mechanism | 何を調整するか | Source上の考え方 |
|---|---|---|
| 120fps Mode / Battle Mode | Decal、VFX、Shadow、IK、揺れ物等 | Situationに応じて軽量化 |
| Lightweight Material | Translucent / Masked / Opaque、Shading、Shadow、Fog | Artistが対応表を作りProgrammerが実装 |
| ISM / HLOD | Draw Call / 遠景Model | 不向きなAssetは除外可能 |
| Material Merge | TextureへBakeしてMaterial統合 | Draw Call / Material負荷削減 |
| Scene Split | 1回のLoad量、裏読み開始位置 | Streaming Hitch削減 |
| Animation Update Rate | 遠距離更新頻度 | 2Frameに1回等へ落とし、Start Frameも分散 |
| Visibility / Distance | 見えないVFX / Animation等 | Camera距離やOcclusionで停止 |

BattleかどうかはContent側が知る情報なので、Battle ModeのQuality低下もContent主導で切り替える（pp.135-137）。

HLODも自動Reductionを絶対視せず、足場などReductionが苦手なAssetはArtistが除外できる（pp.138-139）。

Scene Streamingでは大きなSceneを分割し、1回のLoad量を減らす。高速移動区間ではさらに細かくAreaを分割し、裏読み開始位置とLoad Unitを調整する（pp.140-145）。

つまりContent Optimizationの本質は「Qualityを落とす」ではなく、**Qualityを落としてよい場所・量・TimingをContent Authoringへ埋め込むこと**。

---

## Failure / Trade-off

採用TechniqueにはそれぞれCostがある。Sourceで確認できる主要なものを並列に見る。

| Technique / Area | 得られるもの | Failure / Cost / Boundary |
|---|---|---|
| ComputeSkinning | 複数PassのSkinning重複計算削減 | UAV Buffer分のMemory Cost。同一Mesh大量Instanceでは不利 |
| Bindless Resource | Instancing / Draw Call削減、Resource制約緩和 | Accessが若干遅い。異なるIndexでは`NonUniformIndex`注意 |
| Multi-thread Job | CPU利用率向上 | Dependency不整合によるCrash / Rendering Bug。Debug Cost増大 |
| Direct D3D12 Allocation fallback | VRAM Allocation継続 | 遅く、VRAM不足時はAllocation失敗 / Crash Risk |
| Quality Scalability | 120fps時のContent負荷削減 | Hair / VFX / Shadow等は単純OFFで済まず、Ownerによる見た目判断が必要 |
| Scene Split | Streaming Hitch削減 | Area設計 / 裏読みTimingのAuthoringが必要 |
| Platform tuning | Hardware特性に適応 | Intel ArcのThread差、Steam Deck / Proton越しDX12のDebug制約等 |

特にAppendixでは、Multi-thread Dependency不整合によるCrash / Rendering Bugが多数発生し、Debugが大変だったこと、Intel ArcやSteam DeckでPlatform固有問題があったことが記載される（p.169）。

高速化手法は「適用すれば終わり」ではなく、**新しいFailure ModeもProduction Costとして抱える**。

---

## 解釈 — この事例から再利用できる設計原則

以下はSourceの記述をそのまま転載したものではなく、全169ページのDecision / Implementation / Operationから抽出した**解釈**。

### 1. Performance Targetは数値ではなく制作契約にする

120fpsをRelease前Optimization SprintのGoalにすると遅い。

使わないFeature、Situation別Target、Content Rule、Quality Knob、Measurementを早い段階からContract化する方が、この事例の進め方に近い。

### 2. Average / Tail / Hitchを分離する

平均Frame Timeが良くても、短いSpikeはAction Gameの操作感を壊す。

`OK / Safe / NG / Hitch`のように、平常・悪化・最悪・瞬間停止を別Metricとして持つ方がPlayer Experienceへ接続しやすい。

### 3. 代表Sceneは「負荷の種類」が違うものを選ぶ

描画・Streaming・CPUなど異なるBottleneckを代表する地点で先に勝ちパターンを作ると、全体展開前にTechnique Coverageを検証できる。

### 4. BudgetはProfilerとOwnershipへつなぐ

`GPU 8.3ms`だけではActionにならない。

Category Budget → Asset / Class → Ownerまでつながると、MeasurementがTaskへ変わる。

### 5. Performance ScalabilityをContent Authoringへ埋め込む

Material切替、120fps Flag、Distance Culling、HLOD除外、Battle Mode等をContent Ownerが操作できれば、Engineerへの個別依頼だけで全Stageを最適化する必要がなくなる。

### 6. CPU / GPUの境界を固定しない

GPU CullingをCPUへ移したように、「一般にはGPUで行う処理」という分類より、**そのProjectでどちらのBudgetが支配的か**を優先してWorkを配置する。

---

## 情報境界

- `source_scope: full`
- `coverage_status: complete`
- 対象は169ページのPDF `NINJAGAIDEN4_120FPSへの道_CEDil.pdf`。
- 全169ページをSource Unitとして確認済み。Source Fact / Decision / Failure / PerformanceはEvidence Workspaceで追跡している。
- 外部Sourceによる技術補完は行っていない。FSR2、Bindless、D3D12MA等の外部Linkは原資料中の参照としてのみ扱った。
- `9.97ms → 9.00ms`、Affinity `8%`、Context Roll削減`約1ms`等は原資料の実測例だが、Scene / Platform / Build条件が本文だけでは完全に特定できないため一般性能として扱わない。
- Source内の「やらないこと」やPlatform固有選択はNINJA GAIDEN 4のProduction Decisionであり、他Projectへの直接推奨ではない。
- 図版は固定枚数で決めていない。Critical / major Important Knowledge ClusterごとにProse / Table / Code / Original Figure / Diagram / Chartを比較するRepresentation Decisionを行い、Visualの方が理解を速く正確にすると判定された8 Clusterだけを日本語SVGへ再構成した。
- 図化しなかったLock / Affinity、Translucency Technique群、GPU Resource Trade-off、Content Knob、Failure群もRepresentation Decisionを記録しており、Sourceにない因果を作らないためProse / Table / Mixed representationを選択している。
