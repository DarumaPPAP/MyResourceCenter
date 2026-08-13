<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, Unity6, URP, MobileRendering, PSO, SurfaceCacheGI, PhysicsCore2D, 2D3D
level: platform / graphics roadmap
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# Unity 3D & 2D グラフィックス最新情報

## この資料で分かること

この資料はUnity Graphicsの個別Feature紹介を並べるだけではない。2026年時点のUnity 6系で、**Render Pipelineの整理、Tile GPU向けPost Process、PSO事前収集、Realtime GI、2D/3D統合、Physics Core 2D**がどこへ向かっているかを横断的に確認できる。

Feature名だけを抜くとRoadmap資料になるが、実装者に重要なのは「どのProblemを解くFeatureか」「どのVersion / Pipelineに属するか」「どの制約があるか」である。

---

## Render Pipeline Strategy — Built-in RPからURP / HDRPへ

資料ではBuilt-in Render Pipeline（BIRP）について、Unity 6.5でDeprecatedへ進み、少なくともUnity 6.7 LTSまでSupport予定、2028年末までを予定とする情報を示す（p.7）。既存BIRP ProjectはURP Migrationを強く推奨し、新規BIRP Projectは推奨しない方向で説明される。

ここでの設計判断は、Legacy Compatibilityへ新機能を積み続けるのではなく、Graphics InvestmentをSRP側へ集中することにある。

## On-tile Post Processing — Tile GPUで「外へ出さない」

Mobile Tile GPUではTile Memory上にDataを保持できればBandwidthを削減できる。資料のOn-tile Post ProcessingはPost Effectを1 passで実行し、Tile上で完結させる方向（p.11）。

一方、On-tile化できるEffectには制約があり、資料ではColor Grading / Tonemapping / Film Grain / Vignette等の範囲が示される。

つまり「全部のPost EffectをTile化」ではなく、**Tile Memory内で閉じられるEffectだけを制約付きでまとめるOptimization**である。

---

## GraphicsStateCollection — PSO生成をRuntime surpriseにしない

GraphicsStateCollectionはUnity 6.5からExperimentalを外れた機能として紹介される（p.20）。従来のBeginTrace / EndTraceでGameを動かしながらStateを集める手順だけでなく、対象Mesh / Materialを指定してGraphicsState / PSOを生成するFlowを使える。

利点は、対象が分かっている場合にRuntime Traceを省けること。一方でFramebuffer状態等、描画時のGraphics Stateを把握して指定する必要がある。

これはPSO Stutter対策を、**事後TraceだけでなくAuthoring / Build時に明示的に定義できる方向**へ広げる。

## Surface Cache GI — Surface PatchへIrradianceをCacheする

Surface Cache GIはRealtime GIとして、Scene SurfaceをVoxel Grid上のPatchへ割り当て、Ray TracingでPatch間のIndirect Irradianceを計算し、CacheしたIrradianceを隣接Patch間でBlendしてPer-pixel Indirect Lightingへ使う流れ（p.24）。

資料ではURPへの追加とSSRとの組合せを紹介し、Unity 6.6 betaで`SURFACE_CACHE`経由のTest例を示す。

ここでのPointは毎Pixelへ高CostなGIを直接求めず、**Surface単位のCacheへ再利用可能なIrradianceを持つ**ことにある。

---

## 3D as 2D — Renderer TypeではなくSorting / Lightingを統合する

2D Projectでも3D Characterや3D Objectを混ぜたい要求に対し、MeshRenderer / SkinnedMeshRendererへ2D Sortingや2D Lightingを適用する方向が紹介される（p.35）。

統合FeatureにはSorting、Z-write、Sprite Mask、2D Lighting、Shader Graph、Camera Sorting Layer、VFX Graph等が挙げられる（p.38）。

2Dと3Dを別Worldとして分けるのではなく、**3D Rendererを2D Production Ruleへ参加させる**Approachである。

## Physics Core 2D — GameObjectから切り離せるCoreへ

Physics Core 2DはBox2D v3を基盤とするModern Multi-threaded 2D Physicsとして紹介される（pp.52-53）。CoreはGameObject / Componentに固定せず、

- 複数の2D Transform Plane
- 高並列処理
- Struct API / DOTS Native Container
- Debug Drawing
- 3D空間上の任意Planeで2D Physics

を扱う方向。

Unity 6.5ではBuilt-in Moduleとして提供しつつ、将来のHigh-level Component側では従来に近いWorkflowも維持する構想が説明される。

### Featureを採用判断へ使うための整理

| Feature | 解くProblem | 主要Constraint / 注意 |
|---|---|---|
| On-tile PP | Mobile Bandwidth / Tile外ReadWrite | On-tile可能Effectへ限定 |
| GraphicsStateCollection | PSO生成Stutter / Trace手間 | Graphics/Framebuffer State理解が必要 |
| Surface Cache GI | Realtime indirect lighting cost | Patch Cache / Ray Tracing前提の技術 |
| 3D as 2D | 2D Worldへ3D Asset統合 | Sorting / Lighting Rule統合 |
| Physics Core 2D | 2D PhysicsのParallel化 / Decoupling | Low-level CoreとHigh-level APIの層分離 |

## 情報境界

Version番号・Roadmap・Experimental statusは講演時点の情報であり、現在のUnity最新状態をこのNoteで更新していない。Featureの内部Algorithmは資料で明示された範囲のみ。BIRP Support予定も将来計画であり確定保証として扱わない。
