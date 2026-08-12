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

- 120fpsを単なる「最適化目標」ではなく、**制作開始時から守る制約**として扱う理由。
- ボス戦・通常戦闘・Beautiful Corner（BC）で性能目標を分け、`OK / Safe / NG / Hitch` の複数ラインで達成条件を定義する方法。
- 30fps未満の状態から、代表3地点 → Vertical Slice → 全ステージへ最適化手法を展開した実運用。
- 8.3msのGPU予算を前提に、ComputeSkinning、Early-Z、半透明削減、FSR2、Bindless、Async Compute、CPU Cullingなどをどう組み合わせたか。
- CPU側でGameThreadを廃し、依存関係型Job System、Lock削減、Affinity、階層更新、非同期Task化へ寄せた理由。
- Profilerを「測る道具」ではなく、**次の担当者のアクションへ繋ぐルーティング機構**として設計した考え方。
- エンジニアだけで最適化を完結させず、品質調整をアーティストへ移譲して全ステージへ展開する運用設計。

## 原資料カバレッジ

| Source範囲 | 主題 | Knowledge Note Section | Coverage |
|---|---|---|---|
| pp.1-10 | タイトル、ゲーム概要、講演目的、120fpsの基本条件 | 前提・問題設定 | Full |
| pp.11-23 | やること / やらないこと、スコープ、達成条件 | 120fpsを制作ルールとして定義する / 達成条件 | Full |
| pp.24-47 | 30fps状態から全ステージ120fps要件達成までの展開 | 最適化戦略と展開方法 | Full |
| pp.49-99 | 描画基盤、GPU Budget、各GPU最適化 | GPU設計 | Full |
| pp.101-122 | CPU方針、Job System、Lock、Affinity、階層更新、非同期Task | CPU設計 | Full |
| pp.124-132 | QA / CPU-GPU / 確認 / 詳細Profiler | Profiler設計 | Full |
| pp.134-147 | Artist向け設定、120fps Mode、HLOD、Scene分割、Animation | Content / Game最適化 | Full |
| pp.149-152 | まとめ、参考文献 | まとめ / 情報境界 | Full |
| pp.153-169 | GPU / CPU / その他Appendix | GPU / CPU詳細、Failure Modes | Full |

> Source Coverageは本文量を決めるためのノルマではない。169ページすべてを確認した上で、本文は重要度と因果関係を優先して再構成している。細部はEvidence Ledgerに保持し、Source順の逐語的な再現は行わない。

## 前提・問題設定

120fpsでは1フレームに使える時間は約 **8.3ms**。30fpsの33.3ms、60fpsの16.6msに対し、CPU / GPUの両方を極端に短い時間へ収める必要がある（p.8）。

プロジェクトはPlayStation 5 / Xbox Series X|S世代としての描画品質を求めながら、ネイティブ120fpsを要件に置いた。2024年8月初頭時点では30fpsも出ていない場所が多く、計測地点の処理時間は23〜27ms程度、GPUネックが多くCPUも追従できていない状態だった（pp.14-16, 28-30）。

最終目標までの時間も厳しい。

| 時期 | 状態 |
|---|---|
| 2024年8月 | 30fps前後。仕組み・Global設定で対応可能な最適化を実施 |
| 2024年9月 | Game Teamを巻き込み60fpsを達成 |
| 2024年10月 | 代表3地点で120fps要件を達成 |
| 2024年11月 | Vertical Slice区間全体で120fps要件を達成 |
| 2024年12月〜 | 全ステージへ展開 |
| 2025年2月 | 全ステージで120fps要件を達成 |

この資料の中心は、個々の高速化テクニックよりも、**120fpsを成立させるために技術・品質・運用の制約を最初に固定したこと**にある。

## 120fpsを「後から行う最適化」にしない

### 最初に捨てるものを決める

資料では「やらないこと」を明示している（p.17）。

- Sea / Terrain / NavMeshを使わない。
- 動的更新を減らし、Bakeベースで作る。
- ストリーミングは資料上「Unreal Engine 4世代」と表現される方式へ割り切る。
- Unreal Engine 5世代のNanite / Dynamic GIを断念する。
- Frame Generationを使わない。
- 120fpsを維持した状態でGraphics / Performanceを作り込む。
- 「後から最適化」は間に合わないという前提を置く。

重要なのは、個々の選択が普遍的な正解ということではない。**8.3msを守るために制作可能性の境界を先に決め、その境界内で品質を作る**という順序が採用されている。

### すべての場所を同じ120fpsにしない

最適化リソースはバトル中のGameplayへ集中する（p.18）。

| シチュエーション | 考え方 | 役割 |
|---|---|---|
| Boss Battle | Performance最優先 | 120fps体験が最も重要 |
| 道中 / ザコ戦 | PerformanceとQualityの両立 | プレイ時間が長い |
| Beautiful Corner (BC) | Quality優先 | 戦闘せず背景品質を見せる |
| Cutscene | 最適化対象外 | 全編Pre-rendered |

ここで120fpsは「全画面・全状況で常に120」という単純な条件ではなく、**Gameplay上の価値によって性能予算を変える設計問題**として扱われている。

## 「達成」をfpsの一点ではなく複数ラインで定義する

### シチュエーション別Target

| シチュエーション | Target |
|---|---:|
| Boss Battle | 115〜120fps（8.3〜8.7ms） |
| 道中 / ザコ戦 | 105〜110fps（9.1〜9.5ms） |
| Beautiful Corner | 80〜100fps（10〜12.5ms） |
| Cutscene | 最適化対象外 |

### OK / Safe / NG / Hitch

単純平均だけでは、瞬間的なVFX負荷やHitchを隠せる。そのため資料では複数の判定ラインを持つ（pp.20-23）。

| Line | 目的 | 判定の考え方 |
|---|---|---|
| OK | 安定して目標fpsで遊べること | 10-frame平均でTarget達成Frameが50%以上 |
| Safe | 「処理負荷未達」と感じる割合を抑える | 10-frame平均でSafe Line超過が10%以下 |
| NG | 数Frameだけ重くなる箇所を検知 | NG Line超過を許容しない |
| Hitch | 体感上の「ひっかかり」を検知 | 1Frameでも20msを超えたら検知 |

各Zoneの主要Lineは次の通り。

| Zone | OK | Safe | NG | Hitch |
|---|---:|---:|---:|---:|
| Boss | 8.7ms（115fps） | 9.1ms（110fps） | 11.1ms（90fps） | 20ms |
| 道中 / ザコ | 9.5ms（105fps） | 10.0ms（100fps） | 12.5ms（80fps） | 20ms |
| BC | 11.7ms（85fps） | 12.5ms（80fps） | 16.6ms（60fps） | 20ms |

Boss Battleの例では、100Frame中でNG相当10Frame、Safe相当40Frame、OK相当50Frameとしても、平均は約9.1ms / frame（約109.9fps）になる（p.23）。つまり平均fpsだけを見れば「良さそう」に見えるため、**分布とHitchを別評価する必要がある**という設計になっている。

## 最適化戦略 — 代表3地点で勝ちパターンを作り、全体へ展開する

### Engine最適化だけでは足りなかった

2024年8月末までに、Global設定やEngine側だけで可能な改善はほぼ出し切った。そこで「Assetの設定や作り方はEngine Engineerだけでは直せない」という境界を認識し、Artist / Game Programmerを巻き込む（p.32）。

9月にはHLOD、表示切替、VFXなどContent側の最適化で大きく改善し、Xbox Series Xでは常時60fps以上へ到達。PS5はXboxより重く、追加改善が必要だった（pp.34-35）。

### 3つのOptimization Zoneを選ぶ

全ステージを一度に直すのではなく、異なる種類の問題を代表する3地点を選ぶ（p.37）。

| 地点 | Zone | 主な課題 |
|---|---|---|
| 極楽通り | Beautiful Corner | 描画負荷が高い |
| 2章 Rail移動 | 道中 / ザコ | 高速移動に伴う裏読み・Load頻度 |
| 1章 Boss | Boss Battle | CPU負荷が高い |

この3地点で120fps要件へ届く手法を確立できれば、同じ手法を全体へ展開できるという仮説を置いた。

10月にはLevel Streaming、同期生成、Thread Priority、SpinLock集中、Wwise更新中のMain Thread Accessなど、Hitch原因を潰し、3地点で120fpsへ到達する（pp.38-39）。

### QA / Engine / Game Teamを1つのFlowにする

Vertical Slice全体へ展開する段階では、最適化を個人の調査ではなく運用Flowへ変える（p.41）。

`QA Problem Report → Engine一次調査 → 担当者割当 → 担当者が最適化 → QAが修正確認`

2024年11月末にはXbox Series X / PS5のVertical Slice全域で要件を満たし、その後は同じ勝ちパターンを全ステージへ「Roller作戦」として展開する（pp.42-43）。

### 全ステージ展開を自動計測で支える

12月以降はHitch / NG / Safe / OKの4Lineを全ステージで自動Checkし、未達の場合は自動録画する。最適化Task、計測地点、担当者、区画優先度を表で管理し、担当者の得意領域に応じてTask配分を変え、最新PerformanceをSlackへ共有した（p.45）。

この仕組みにより「120fps化」は単発のProfiler作業ではなく、**大量の問題を検出し、担当者へ流し、修正確認するProduction Pipeline**になっている。

## GPU設計 — 8.3msをカテゴリBudgetへ分解する

### 描画基盤

描画基盤はDirectX 12世代API、Shader Model 6.6、Agility SDK、Bindless Resource、Deferred Rendering、FSR2を共通Upscalerとして組み込んだ構成（p.51）。

### GPU Budget

8.3msをカテゴリごとに割り当てる（p.54）。

| Category | Budget比率 | Target |
|---|---:|---:|
| Opaque | 40% | 3.3ms |
| Translucent | 32% | 2.7ms |
| Shadow | 5% | 0.4ms |
| Filter | 15% | 1.2ms |
| Hair | 3% | 0.3ms |
| Feature | 1% | 0.1ms |
| Others | 4% | 0.3ms |
| **Total** | **100%** | **8.3ms** |

物量のためOpaqueが大きく、Translucentは削減しても2.7msを必要とした。FilterではUpsamplingのWeightが大きかった。

このBudgetにより、「GPUが重い」という曖昧な状態ではなく、**どのCategoryが予算超過しているか**を判定できる。

## GPU最適化 — Pipeline上の無駄を減らす

### ComputeSkinningでSkinning結果を再利用

Skinningを各Passで繰り返さず、前段Compute Shaderで計算してUAVへ出力し、Depth / Shadow / Opaqueなど複数Passで結果を使い回す（pp.69-70）。

**Trade-off:** 出力用UAV Buffer分のMemoryを消費するため、同じMeshを多数描画するケースでは不利。そのためVertex Shader側Skinningも選択可能にしている。

これは「最速方式を一律適用」ではなく、**ComputeとMemoryのどちらが支配的かで経路を選べる設計**になっている。

### EarlyOpacity — Pixel Shaderを走らせない

Alpha Blendせず、discardせず、Pixel ShaderからDepthを書き換えないOpaqueではVertex Shader出力時点でZが確定する。そのためEarly-Z PassではZだけを書き、Pixel Shader実行自体を省く（p.72）。

### EarlyMasked — 先にOpaque Depthを作り、無駄なPixel Shaderを削る

Masked / Dither / DepthOffset / discardを使うMaterialではPixel Shaderが必要で重い。先にOpacity側でDepthを構築し、Depth Testで落とせるPixelを増やす（p.74）。

### GBufferはDepthEqualで処理量を抑える

Masked / OpacityのGBuffer PassではDepthEqualを使い、描画順に左右されず、Visible PixelだけでPixel Shaderを動かす（p.77）。

### Decalは独立Passへ整理

DecalをOpaque直後へまとめる。重なりで見た目が破綻するCase向けにはAlphaBlend版も用意し、Translucent前で実行する（p.79）。

## GPU最適化 — 半透明を「高速化」するより減らす

資料ではTranslucentの問題を、単なるShader ALUではなく次の2点として捉える（p.86）。

1. Overdraw / Alpha TestによるPixel Shader起動数。
2. 多彩なMaterial / ShaderによるContext Roll。

### HairをTranslucentからMaskedへ

120fps ModeではHairのPipeline Stateを軽量化し、TranslucentからMaskedへ切り替える（pp.81-82, 157）。

### 距離・Situationで軽量Materialへ差し替える

Translucent / Masked / Opaque、Shading、Shadow Cast、Fog、120fps専用軽量化などを動的に切り替えられる仕組みを用意し、Artistが対応表を作ってProgrammerが実装する（pp.83-84）。

### Opaque VATを積極利用

Bloodなどの液体表現をOpaque VATで表現し、Qualityを保ちながらOverdrawを削減する（p.87）。

### Particleの「透明部分」そのものを描かない

Billboard Textureの形状に沿ったMeshを生成し、描画対象Pixel数を減らす。資料では約**7割程度まで削減**した例が示される（p.88）。

さらに120fps時に不要なParticleをOFF、Camera Distanceによって表示OFFできるようにし、Artistが見た目を確認しながら削減する（p.89）。

## GPU最適化 — ThroughputとResource Access

### FSR2 + Dynamic Resolution

FSR2をPlatform共通Upscalerとし、Post Process後に実行。Translucent detail消失にはReactive Maskを使う（p.91）。

瞬間負荷では内部解像度を段階的に落とし、最大で864pまで下げてGameplay体験を守る（p.95）。

### Bindless Resource

Bindless化により異なるResourceを使う描画をInstancingしやすくし、Draw Call削減とMaterial Resource制約の緩和を狙う（p.93）。

**制約:** Root Descriptor Table経由よりResource Accessが若干遅い。Wave内で異なるResource Indexを使うときは`NonUniformIndex`が必要。

### Async Compute

GPU ParticleをAsync Computeへ移し、Update Phaseを分離。一部Lighting処理もAsync実行する（p.94）。

### GPU CullingをCPU Cullingへ移す

GPU負荷を下げるため、GPU CullingからCPU Cullingへ変更。IntelのMasked Software Occlusion Cullingを参考に、低解像度Software RasterizationとBox / Plane Occluderを使う（p.96）。

これは「GPU Drivenが常に正しい」という選択ではなく、**120fps時の支配的Budgetに合わせて仕事をCPUへ移す**Decisionになっている。

### その他のGPU最適化

資料の本編・Appendixには以下もある（pp.99, 155-163）。

- Triple BufferでGame / Render / GPUのIdleを減らす。
- Render Targetを`R16G16B16A16_FLOAT`から`R9G9B9E5_SHARED_EXP`へ変更し、64bit→32bitでBandwidthを削減。
- Shadow Penumbra Sampleを減らし、近傍4PixelからUpscale。
- VS / PSを16bit float中心へ寄せてRegister Pressureを削減。
- 2 Textureを`float4`へPackingしSample Costを削減。
- Vertex Output AttributeをPacking。
- Shader Hashで並べ替え、不要なContext Rollを減らし**約1ms**改善した例。
- Heavy ShaderではWave32 / Wave64をPlatformごとにProfileし、数100µs規模の改善。
- VRAM Allocationを、自前事前確保 → D3D12MA → 直接D3D12 Allocationの順でFallback。

これらは同列の万能Tipsではなく、**Budget超過Categoryを特定した後に使う局所的な武器**として読むべきである。

## CPU設計 — GameThreadを中心にしない

### CPU方針

Target Hardwareは8Coreで、SMTを有効にすれば実質16 Hardware Threadを使える。方針は「並列計算を使う」「Idleを減らす」「Cache Missによる待ちを減らす」（p.101）。

### GameThreadを作らない

GameThreadはBottleneckになりやすく、WorkerThreadは実行Timing制御が難しい。そこで専用GameThread中心ではなく、**Job Threadへ処理を統一する設計**を採用する（p.102）。

### Dependency-based Job System

JobをGroup化し、Group間に依存関係を設定。依存しないGroupは並列実行し、Group内でも重い処理を優先する（p.103）。

資料に示される最終Graphは **124 Group / 22,000 Job**。高負荷な多人数BattleではCPU使用率約**87%**まで使えている（pp.103-104）。

### CPU Budget

8.3msのうち固定処理0.6msを除いた**7.7ms**をCategoryへ配分する（p.105）。

| Category | 比率 | Target |
|---|---:|---:|
| Rendering | 35% | 2.7ms |
| Transform | 17% | 1.3ms |
| Behavior | 12% | 0.9ms |
| Entity | 11% | 0.9ms |
| Physics | 4% | 0.3ms |
| Animation | 3% | 0.2ms |
| VFX | 10% | 0.8ms |
| GUI | 3% | 0.2ms |
| Others | 5% | 0.4ms |
| **Total** | **100%** | **7.7ms** |

## CPU最適化 — Lockを速くする前に減らす

### 高頻度Lockを避ける

MutexはContext Switch Costが高いためSpinLockを使う場面があるが、並列Accessが多いとSpinLock取得失敗が増える。Workstation級の多Core CPUではFreezeに至るCaseもあった（pp.106-107）。

対策は、

- ThreadLocalへ結果を集め、後でMergeする。
- 同時Thread数を制限する。
- Lock区間を最小化する。

という、**Lock Primitiveの高速化よりContentionを減らす方向**。

### SpinLock自体もBackoffする

SpinLock集中時に全Threadが衝突し続ける問題へ、Retry回数に応じたRandom WaitとYieldを入れた。資料の計測例では**9.97ms → 9.00ms**へ改善している（pp.108-109）。

この数値は対象Scene / Hardwareの詳細条件が本文では明確ではないため、一般化せずSource上の実測例として扱う。

### Affinity Mask

JobThreadとRHI / RenderThread等を分離し、重要JobThreadへの割込みを防ぐ。資料では**8%改善**を確認（p.110）。

Physical Coreへまとめる方式と分散する方式を計測比較し、最終的に「Physical Coreでまとめる」方式を採用した（p.111）。Wwise ThreadもJobThreadへ割り込まないようInitialization時にAffinityを設定する（p.112）。

## CPU最適化 — 階層更新をRequest / Queueへ変換する

TransformのようなHierarchy更新では、個別Objectをその場で更新すると二重更新とDependency待ちが起きる（pp.113-119）。

採用方式は次。

1. DirtyFlagを付けながら更新Requestを収集。
2. AncestorにDirtyFlagがないRoot RequestだけをUpdate Queueへ入れる。
3. ThreadがQueueからRootを取得して処理。
4. Parent処理完了後、ChildをQueueへ投入。
5. 更新時間のばらつきが大きいTransformはWork Stealing Queueを使う。
6. 処理時間が比較的一定で更新頻度が低いActivity / VisibilityはSpinLock + Queueを使う。

Hierarchyを「Recursiveな即時更新」から、**Dependency-aware Queue処理**へ変換している。

## CPU最適化 — 非同期Task化と小さな削減

非同期Taskを簡単に積めるAPIを作り、Entity破棄、Command Table Clear、Asset Streaming、RHI Resource生成、Material初期化、Graphics Object破棄などをBackgroundへ移す（pp.120-121）。

その他（p.122）:

- `Map`を`UnorderedMap`へ。
- LocalでDynamic Containerを避け、Member Cache / Fixed Length化。
- `String`使用を必要箇所へ限定。
- Math APIをSSE対応。
- Type情報Hashの事前計算で約0.5ms改善。
- Root Collisionの先行実行で約0.5ms改善。

これらは最初に適用するArchitectureではなく、Budgetを詰める最後の局所改善として位置付けられる。

## Profiler設計 — 「次に誰が何をするか」まで出す

Profilerの設計思想は、単に詳細なTimingを表示することではない（p.124）。

| 段階 | 目的 | 例 |
|---|---|---|
| Profiler A | 問題を検知 | 「極楽通りでNG Line未達」 |
| Profiler B | 担当者へ繋ぐ | 「背景描画負荷が増加」 |
| Profiler C | 原因を特定 | 「差し替えModelのLOD未生成」 |
| PIX等 | Profilerで原因不明時の深掘り | GPU / Driver Level |

### QA Profiler

Target達成状況を一目で表示し、未達なら自動録画する（p.125）。これにより問題再現の手間を減らす。

### CPU / GPU Profiler

CategoryごとにBudgetを設定し、どのCategoryが溢れているかを明確化する（p.126）。「なんとなく重い」を廃止するためのProfiler。

### 確認用Profiler

ENV、Collision、Light、Animation、UIなど用途別Profilerを用意し、Sortすれば対応優先順位が見えるようにする（pp.127-129）。Artistが深いProfiler解析をしなくても、自分の作業範囲で修正できることを狙う。

### 詳細Profiler

未知の問題では情報網羅性を優先し、Job / GPU MarkerをAssetやClassへ紐付ける。Asset / Classから担当者を辿れるため、Performance情報をOrganizationのOwnershipへ接続できる（pp.130-131）。

資料ではProfiler群を量産前の2024年11月頃に整備し、全ステージ展開を支えた（p.132）。

## Content / Game最適化 — 品質判断をArtistへ戻す

### Engineerだけでは完結しない

Content側の最適化はContentを知る人に委ね、品質設定を大量に公開し、最終品質をArtistへ移譲する（p.134）。

この方針は「Artistに最適化を任せる」という丸投げではなく、**Engine側が安全に落とせるKnobを用意し、見た目の許容判断をContent Ownerが行う**構造。

### 120fps Modeでの表示切替

- Decal / Propsなど賑やかしを非表示。
- Model / Entity / Decal / VFXへ120fps Flag。
- 軽量Materialへ切替。
- IK / 揺れ物を無効化。
- Force Hide Distance。
- DistanceでVFX OFF。
- Modifier停止を検討。

さらにBattle Modeを追加し、Battle中は通常よりShadow Qualityを下げる。BattleかどうかはContent側が持つ情報なので、Content主導でPerformance Modeを切り替える（pp.135-137）。

### ISM / HLOD / Material Merge

- 近接ObjectをInstanced Static Mesh化。
- 遠景ObjectはHLODで統合 / ReductionしDraw Call削減。
- Merge可能MaterialはTextureへBakeして統合。
- Reductionが苦手な足場などはHLOD除外できるようにする。

「自動最適化が常に正しい」前提を置かず、Artistが例外指定できる（pp.138-139）。

### Scene分割でStreaming Hitchを減らす

大きなSceneを一度にLoadするとHitchするためSceneを分割し、1回あたりのLoad量を減らす。高速移動区間ではAreaをさらに分割し、裏読み開始位置とLoad Unitを細かく調整する（pp.140-145）。

### Animation更新頻度を下げる

遠距離Animationは2Frameに1回など更新頻度を下げ、Start FrameをばらしてSpikeを避ける。Occluderの向こう側は見えないためAnimation更新を止める（p.146）。

## Failure Modes / 制約

この資料で明示・観測できる制約をまとめる。

### 1. Engineer-only optimizationには限界がある

Global設定やEngine実装だけではAssetの作り方を直せず、8月末で限界に到達した。Content Teamを巻き込まなければ60→120fpsへ進めなかった（pp.31-35）。

### 2. Platform差は無視できない

9月時点でXbox Series Xは60fps以上に達した一方、PS5はより負荷が重く追加対応が必要だった（p.35）。同一BudgetでもPlatformごとのProfileが必要。

### 3. Hitchは平均fpsと別問題

Level Streaming、同期生成、Thread Priority、SpinLock、Middleware Accessなど、一瞬だけ発生する問題が120fps体験を壊す（p.38）。

### 4. ComputeSkinningにはMemory Costがある

複数Passでの重複計算を減らせるが、UAV Buffer分のMemoryを使うため、同一Mesh大量Instanceでは不利（p.70）。

### 5. BindlessにもCostがある

Resource AccessがRoot Descriptor Tableより若干遅く、Wave内の異なるIndexでは`NonUniformIndex`が必要（p.93）。

### 6. Quality ScalabilityにはSource Ownerが必要

Hair、VFX、Shadow、Material、HLODなどは単純OFFで済まない。ArtistへQuality Knobを渡し、許容範囲を判断させる必要がある（pp.83-89, 134-147）。

### 7. VRAM Allocationの最終FallbackはFailure Riskを持つ

直接D3D12 Allocationは遅く、VRAM不足時にはAllocation失敗からCrashへ至る可能性がある（p.162）。

### 8. Multi-thread化そのものが新しいBug Sourceになる

Appendixでは依存関係不整合によるCrash / Rendering Bugが多数発生し、Debugが大変だったと記載される。Intel ArcではThread数差、Steam DeckではProton越しのDirectX 12挙動やDebug機能制限にも苦労した（p.169）。

## 解釈 — この事例から再利用できる設計原則

以下はSourceのFactをそのまま転載したものではなく、本資料全体から抽出した**解釈**。

### 1. Performance Targetは「数値」ではなく「制作契約」にする

120fpsを最終Optimization SprintのGoalにすると遅い。使わないFeature、Quality Scalability、Content Rule、MeasurementをProjectの早い段階でContract化する必要がある。

### 2. AverageだけでなくSteady / Tail / Hitchを別に見る

平均Frame Timeが良くても短いSpikeは操作感を壊す。OK / Safe / NG / Hitchのように、平常・悪化・最悪・瞬間停止を分けた方が実運用しやすい。

### 3. 代表Sceneは「負荷の種類」が違うものを選ぶ

描画、Streaming、CPUなど異なるBottleneckを代表する地点を先に攻略すると、全体へ展開可能な手法のCoverageを確認できる。

### 4. BudgetはProfiler UIとOwnershipへ接続する

「GPU 8.3ms」だけでは修正できない。Category Budget → Asset / Class → Ownerまで繋げると、MeasurementがActionになる。

### 5. 最適化可能性をContent Authoringへ埋め込む

Material切替、120fps Flag、Distance Culling、HLOD除外など、Programmerへ依頼しなくてもArtistが調整できるKnobを用意する方がScaleする。

### 6. GPU / CPUの境界は固定しない

GPU CullingをCPUへ移した例のように、「一般にGPUでやるべき」ではなく、そのProjectのFrame Budgetで余っている側へWorkを移す判断が必要。

## 再現・検証するときの観点

Sourceの運用を別Projectで再現するなら、最低限次を確認する。

1. Gameplay SituationごとにTarget Frame Timeを分ける。
2. AverageだけでなくHitch / Worst-case Lineを決める。
3. CPU / GPUをCategory Budgetへ分解する。
4. 異なるBottleneckを持つ代表Sceneを3〜数地点選ぶ。
5. Engine側の改善だけでなくContent側のQuality Knobを用意する。
6. Problem Detection → Ownership → Root CauseまでProfiler導線を作る。
7. 代表Sceneで勝ちパターンが成立した後に全Stageへ自動展開する。
8. Platform別にProfileし、Wave Size / Affinity / Platform Featureの差を吸収する。

> 解釈: 上記は本講演の具体的な進め方を、再利用可能なValidation Flowへ一般化したもの。特定Engine・Projectで同じ数値や技法が有効とは限らない。

## 情報境界

- `source_scope: full`
- `coverage_status: complete`
- 対象原資料は169ページのPDF。
- 全ページをText Layerで抽出し、169ページすべてをRender画像でも確認した。
- PDFのためSpeaker Notesは取得対象外。
- Source内の図・Performance表は視覚確認したが、本テスト版では原図を複製せず、本文の表・説明へ再構成した。
- 外部Sourceによる技術補完は行っていない。FSR2、Bindless、D3D12MA等の外部リンクは原資料中の参考文献としてのみ扱った。
- `9.97ms → 9.00ms`、Affinityの`8%`、Context Roll削減の`約1ms`等はSource上の実測値だが、測定Scene / Platform / Build条件が本文だけでは完全には特定できないため一般性能として扱わない。
- Sourceの「やらないこと」やPlatform固有選択はNINJA GAIDEN 4のProduction Decisionであり、他Projectへの直接推奨ではない。

## Knowledge Notes — 検証チェック

- Source全169ページの処理状態: Complete / Skipを記録済み。
- Critical Evidence: 本文Sectionへ統合済み。
- Decision trail: Feature制約 → Zone定義 → 代表3地点 → VS → 全Stage展開まで保持。
- Performance条件: 8.3ms、Situation別Target、CPU / GPU Category Budgetを条件付きで保持。
- Failure / Trade-off: ComputeSkinning Memory、Bindless、Hitch、Platform差、Multi-thread Bugを保持。
- Presentation Review: Source章順をそのまま再現せず、意思決定 → 運用 → GPU / CPU → Profiler → Content → Failureへ再構成。
