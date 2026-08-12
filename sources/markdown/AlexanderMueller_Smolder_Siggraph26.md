<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Volumetric, Smolder, MBOIT, AdaptiveSampling, OpenVDB, GPUCompute, 007FirstLight
level: production / implementation
engine: Glacier
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Smolder — GlacierでVolumetric VFXをFirst-class Citizenにする

## この資料で分かること

- Volumetricを「特別な高級Effect」ではなく、Artistが通常のVFX同様に自由配置できるSystemへするRequirements。
- Sun / 150–200 Local Lights / DDGI / Volumetric Shadow / Transparency / Overlapを1つのSystemへ統合する難しさ。
- RTX 5090からSwitch 2 / Steam Deck / Series S / GTX 1660 / RX 5700まで、Fallback Contentを別AuthoringせずScaleさせるGoal。
- Temporal Filteringに頼らず、Fast-moving / Near-camera effectでGhostingを避ける理由。
- 複数の失敗案を経て、Runtime Volume RepresentationとAdaptive work allocationへ収束するProduction設計。

## Dream — ArtistがHardware制約を考えずVolumeを置けること

Smolderの最重要RequirementはRendering TechniqueそのものよりWorkflow。VolumetricをGlacierのFirst-class Citizenにし、Set Dressing / Gameplay Gadget / Cutscene / Action Sequenceへ同じSystemで使えるようにする。

既存VolumetricはFog/Cloud/特定Effect向けにPurpose-builtで、Transparency integrationやLight/Shadow supportが限定されやすい。Smolderは**Generic / Fully integrated / Scalable**を同時に狙う。

![Smolder attempts](./images/smolder__attempts_reconstructed_ja.svg)

*原資料の複数Approach / Requirement整理を基に日本語で再構成。*

## Lighting Integrationが最初から重い

007 First Light側のLighting条件はVolumetric専用に単純化されていない。

### Sun

- Cascaded Shadow Maps: 3 cascades、Camera前方約25m。
- Scrolling static cascade: Camera周囲約200m。
- Global Shadow Map: 最大4km×4km級MapをCoverage。

### Local Lights

Heavy viewでは150–200 lights、Tileによって約60 lights。Light type、Static/Dynamic shadow、Projector、Penumbra color等も通常Sceneと同じFeatureを期待される。

### GI

DDGI-style probesは3 cascades、各64×64×16、8×8 octahedral textures。SurfaceならPre-integrated Irradianceを取れるが、Volumetric sampleではIncoming radianceをSphere上で積分する必要があり、Sampling costが高い。

## Volumetric Shadow — Rayを増やせば解決、ではない

Self-shadowingで各SampleからShadow Rayを飛ばすと、Divergence / Cache inefficiency / 同じVolume areaの重複Samplingが増える。EnvironmentへVolume shadowを落とすにはSurface pixelからもRayが必要で、さらに全Light対応なら成立しない。

したがってGoalは「Raymarchを正確にする」より、**重複評価をData Structureへ変換する**ことになる。

## Scene Integration — OpaqueよりTransparencyが難しい

OpaqueはDepthでRaymarchを止めればよいが、Transparent SurfaceとVolumeが重なると、VolumeがTransparentをOccludeし、TransparentもVolumeへ影響するCircular dependencyが生まれる。Volumetric Fogまで加わると3 Systemの順序問題になる。

さらにArtist自由配置のためOverlapping volumesも必須。毎Sampleで各OBBへTransformしてBounds checkするだけでも高Costで、Empty spaceを丸ごとSkipしたい。

## Scaling — 1 System / No Fallback

High-end RTX 5090だけでなくSwitch 2、Steam Deck、Series S、GTX 1660、RX 5700級までScaleする。一方でLow-end専用Fallback ContentをArtistへ二重作成させるのは禁止Goal。

Fast-moving EffectやCamera近傍ではReliable Motion Vectorがなく、Temporal FilteringはHeavy Ghostingを生み得るため、「低解像度+Temporalで隠す」をCore assumptionにしない。

## Runtime Representation — Expensive Workを共有できる形へ

![Smolder runtime format](./images/smolder__runtime_format_reconstructed_ja.svg)

*原資料のRuntime Data/Pass構造を基に日本語で再構成。*

Source全体では、Volume bounds / Lighting / Shadow / Transmittanceを一度構造化して再利用し、Per-ray/per-lightの重複を減らす方向へ進む。重要なのはVolume Effectごとに独自Rendererを持たず、Scene integrationを共通Dataへ寄せること。

## Adaptive Performance — Qualityを固定解像度だけで下げない

![Smolder adaptive performance](./images/smolder__adaptive_performance_reconstructed_ja.svg)

*原資料のAdaptive work allocation / Performance説明を基に日本語で再構成。*

Volumeが存在しないPixel/区間を開始前にRejectし、空間的なCoverageやDensityに合わせてSample workを変える。Scale-downを「全画面一律に粗くする」だけにせず、**見えるVolumeへWorkを集中する**ことでHigh→Low Hardwareを同じAuthoring Dataから成立させる。

## Failure / Production Boundary

- Free overlapを許すほどBounds/Sampling costは増える。
- All-light integrationを保つほどRegister pressureとShadow/GI costが増える。
- Transparency integrationはPass orderだけでは循環依存を解けない。
- Temporalを使わない方針はGhostingを避ける一方、Spatial/Adaptive algorithm側へQuality responsibilityが移る。
- Low-endも同じContentを使うため、Scalability knobはRenderer側に必要。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して再構成した。
- Lighting count / Cascade / Hardware名等はSourceに明示された条件を保持している。
- 既存3図はAttempts / Runtime Format / Adaptive Performanceという独立Knowledge ClusterのためRepresentation Decisionで継続採用した。
