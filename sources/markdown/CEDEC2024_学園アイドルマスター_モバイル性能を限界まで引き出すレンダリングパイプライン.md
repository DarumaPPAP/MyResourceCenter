<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Unity, URP, MobileRendering, TileBasedDeferred, Forward, SSR, PlanarReflection, TAA, FSR, Optimization
level: production / rendering architecture
engine: Unity 2022.3.21f1 / URP 14.0.10 / custom mobile pipeline
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# 学園アイドルマスター — Mobile GPUの制約からRendering Pipelineを組み直す

## この資料で分かること

- 背景Deferred・Character Forward・Transparent Forward系を使い分けた理由。
- Tile Memory / Memoryless Attachment / SubPassのBenefitと256-bit Attachment Budget等の制約。
- `DepthID`、GBuffer、Shadow/AO/Reflection BufferをLife-timeごとに再利用するData Layout。
- Heavy Transparentを1/4 resolution、Scene全体を低Internal Resolution + FSRへ寄せ、Featureを消さずSpatial Resolutionと交換する設計。
- SSRとPlanar Reflectionを役割分担し、CharacterをSSR traceから外してFailure probabilityを下げる判断。
- Lighting Authoring / Monitor / Decal Lightまで含めRendererとContent Workflowを一体化したProduction事例。

## Requirements — Featureを削るよりCostの払い方を変える

1 Character約6万polygons、Scene約100万polygons。MobileでもPBR、Reflection、Decal、高品質AA/Postを残したい。一方で端末幅が広いため、全処理をNative Resolutionで実行できない。

High-cost 3DをLower Internal Resolution + FSR、さらに重いTransparentを1/4 resolutionへ。**Visual Featureを消すのではなく、処理ごとにSpatial Resolutionを交換する**のが基本方針。

## Hybrid Pipeline — Content Classごとに最適Pathを選ぶ

![Rendering pipeline](./images/gakumas__015_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

- Opaque Background: Deferred
- Character: Forward
- Transparent: Forward系
- Heavy Transparent: quarter-resolution + upscale

全Objectを同じDeferred/Forwardへ押し込まず、Data requirementとLighting densityでPipelineを分ける。

## Tile-based Deferred — 「まとめれば速い」ではない

Mobile GPUのTile MemoryへIntermediateを置くためRenderPass/SubPass/Memoryless Attachmentを使うが、Sourceは制約も明示する。

- Neighbor pixelをTile inputだけで取れない。
- Attachment合計は256bit以内を目安。
- SubPass switchにもCostがある。
- 無理に1 RenderPassへまとめるよりTexture sampleへ出した方が速いCaseもある。

GoalはExternal memory accessゼロではなく、**Lifetimeが短くTile内で完結できるBufferだけをMemoryless化する**こと。

## GBuffer / Shared BufferをLife-timeで設計する

![GBuffer / shared data](./images/gakumas__026_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

`DepthID`はFace Normal + MaterialID/SSR Maskを持ち、SSR/GTAO/Decalへ共通利用する。GBufferもAlbedo/Metallic/Occlusion/Smoothness/Normal/MaterialID/Environment Emission/GIを、Memorylessにできるものと後段まで残すものへ分ける。

これはDesktop Deferredの理想形ではなく、**Tile Memory budgetに合わせたProduction Data Layout**。

## Reflection — SSRを万能にしない

![Reflection pipeline](./images/gakumas__037_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Hi-Z SSRはScreen上で得られる情報へ強いが、Characterのように動きが大きくTrace Failureしやすい対象を含めると不安定になる。そこでCharacterをSSR Trace対象から除外し、Planar Reflectionなど別手段へ役割分担する。

Reflection ResolveではSSR / Planar / Reflection Probe等をWeight付きで統合する。1 Algorithmへ統一するより**Failure DomainごとにTechniqueを分ける**。

## TAA / FSR — Upscalerの前提をRenderer側で作る

Unity TAAへ`ExcludeTAA` / `NoJitter`系制御を追加し、EmissionやMirror等、Temporal accumulationと相性が悪い対象を分離する。FSRも単体でSharpにする道具ではなく、Noiseが少なく十分SmoothなTAA inputが必要だったとSourceは説明する。

## Lighting AuthoringもPipelineの一部

Scene内には多数Lightがあるが、画面内約32 Lights・重なり4程度を目標に管理。Monitor texture / Emission Mesh / Point・Capsule・Area系Decal Light等を使い、見た目とRuntime costをAuthoring側で制御する。

Device-specific FailureとしてMRT制約、GPU/Driver/OS/Unity実装差も挙げられ、AlgorithmだけでMobile compatibilityを保証できないことが示される。

## 情報境界

- 原本69ページPDFをRaw取得し、Text Layerと全ページRenderで再確認した。
- Production実装はUnity 2022.3.21f1 / URP 14.0.10。
- Sourceは各PassのGPU msを公開していないためPerformance値を外部知識で補っていない。
- 既存3図はPipeline / GBuffer・Data Layout / ReflectionというCritical Clusterへ対応するため継続採用した。
