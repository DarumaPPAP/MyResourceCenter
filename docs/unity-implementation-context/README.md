# Unity Implementation Context

Unityでの実装・設計・検証に使う **派生実装Knowledge** の正本です。

ここはDocument OriginalやSource本文のMarkdownコピーではありません。Source Factは `catalog/` / `sources/` / Google Drive `KnowledgeLibrary/Sources` を正本とし、Unity API、Render Pipeline、Platform制約、実装形、検証方法、失敗条件などを付加した派生Contextだけを置きます。

## Ownership

- Human向けUnity派生実装Knowledge: `MyResourceCenter/docs/unity-implementation-context/`
- Raw / canonical source facts: MyResourceCenter Catalog + Google Drive KnowledgeLibrary/Sources
- AI実行用Knowledge Contract: UnityAgent
- Public presentation: MyResourceCenter-Portal

## Domains

### AI
- [DevelopmentAgentAdoption](AI/DevelopmentAgentAdoption.md)
- [PerforceAIWorkflow](AI/PerforceAIWorkflow.md)

### Animation
- [ECSAnimationGraphics](Animation/ECSAnimationGraphics.md)
- [VertexAnimationTexture](Animation/VertexAnimationTexture.md)

### Architecture
- [CardLogicCodegen](Architecture/CardLogicCodegen.md)
- [CoreCLRMigration](Architecture/CoreCLRMigration.md)

### Audio
- [InteractiveMusic](Audio/InteractiveMusic.md)
- [SoundDirection](Audio/SoundDirection.md)

### Camera
- [CinemachineLiveCamera](Camera/CinemachineLiveCamera.md)

### DCC
- [FlowStudioPipeline](DCC/FlowStudioPipeline.md)

### Organization
- [EngineeringDeliveryTA](Organization/EngineeringDeliveryTA.md)

### Rendering
- [CharacterRendering](Rendering/CharacterRendering.md)
- [DynamicGI](Rendering/DynamicGI.md)
- [FFTConvolution](Rendering/FFTConvolution.md)
- [FFTOcean](Rendering/FFTOcean.md)
- [GPUDrivenRendering](Rendering/GPUDrivenRendering.md)
- [MobileHybridRendering](Rendering/MobileHybridRendering.md)
- [MotionVectors](Rendering/MotionVectors.md)
- [OutlineRendering](Rendering/OutlineRendering.md)
- [ReflectionPipeline](Rendering/ReflectionPipeline.md)
- [RenderGraphMultipass](Rendering/RenderGraphMultipass.md)
- [RenderingFundamentals](Rendering/RenderingFundamentals.md)
- [ShaderVariants](Rendering/ShaderVariants.md)
- [SharpeningUpscaling](Rendering/SharpeningUpscaling.md)
- [SpecularStability](Rendering/SpecularStability.md)
- [TemporalAntiAliasing](Rendering/TemporalAntiAliasing.md)
- [TransparentRendering](Rendering/TransparentRendering.md)
- [UIComposition](Rendering/UIComposition.md)
- [VisualRegression](Rendering/VisualRegression.md)
- [VolumetricRendering](Rendering/VolumetricRendering.md)

### Tools
- [ProjectOperations](Tools/ProjectOperations.md)
- [TimelinePostEffects](Tools/TimelinePostEffects.md)

### VFX
- [VFXProduction](VFX/VFXProduction.md)

### Visual
- [Lighting](Visual/Lighting.md)
- [LiveStageDirection](Visual/LiveStageDirection.md)
- [SceneLookDevelopment](Visual/SceneLookDevelopment.md)

## Migration

2026-10-01 に `DarumaPPAP/Unity-Knowledge-Products` の維持対象Knowledgeを統合しました。詳細は [移行仕様](../migrations/unity-knowledge-products-retirement.md) を参照してください。
