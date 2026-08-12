<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Volumetric, Froxel, Frostbite, ParticipatingMedia, PhysicallyBased, VBuffer
level: overview / reference
engine: Frostbite
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Physically Based and Unified Volumetric Rendering in Frostbite — PDF版

## この資料で分かること

- VolumetricをFog/Smoke個別Effectではなく、Physically meaningfulなParticipating Mediaとして統一する設計。
- Material propertyとLightingを分離し、同じLight/Shadow SystemをVolumeへ適用する考え方。
- Camera-aligned Froxel / VBufferを使い、Screen tileとDepthを3D Gridへ拡張するArchitecture。
- Scattering / Extinction / Emission / PhaseをどのDataへ持たせるか。
- Temporal reprojectionでCostを下げる一方、Motion/Trail Artifactを持つTrade-off。
- Final integrationでEnergy Conservationを守る必要がある理由。

## Goal — VolumeをSpecial Caseにしない

従来のVolumetricはFog、Cloud、Smoke等ごとに別実装になりやすく、Lighting/Shadow/Materialとの相互作用が揃わない。SourceのGoalは、Physically meaningfulなParameterを持つMedia MaterialとScene Lightingを分離し、**同じVolume representationへ異なるMedia/Lightを統合**すること。

![Unified volumetric overview](./images/frostbite_vol__012_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Froxel Volume — Screen Tileを3Dへ延長する

Lightingの16×16 screen tileに合わせてCamera frustumをDepth方向へ切り、Froxel Gridへする。Default volume tileは8×8、Depth 64 slices。Source例では720pで160×90×64約7MB、1080pで240×135×64約15MB（RGBA16F構成例）。

![Froxel / VBuffer](./images/frostbite_vol__016_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Volume resolutionをFull pixelへ合わせず、Lighting/Media propertyを低解像度3D fieldへ集約することで、Overlapping mediaと多数Lightの重複評価を減らす。

## VBuffer — Media DataをLightingから分離する

VBufferにはScattering RGB + Extinction、別fieldへEmissive RGB + Phase g等を保持する。Media materialのVoxelizationを先に行い、後段でLight tile listを再利用してScatteringを評価する。

![Volumetric data flow](./images/frostbite_vol__021_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

この分離によりMaterialが「自分を照らすLightを知る」必要をなくし、Lighting側も個別Effect implementationへ依存しない。

## Temporal — 安いがHistoryを持つ

Froxel samplingをFrameごとにJitterし、HistoryからReprojectしてNoiseを減らす。SourceではCurrent frame寄与を約5%とする設定例がある。

ただしCamera/Object motion、Fast changing media、DisocclusionではHistoryがTrail/Ghostingを作る。Temporalを入れた瞬間に、Volume renderingは**Current-frame accuracyではなくHistory validityもQuality parameter**になる。

## Final Integration — 単純な足し算ではEnergyが壊れる

Camera rayに沿ってScatteringとExtinctionをFront-to-back積分する。Constant scattered lightを区間内で扱う場合も、Extinction下でAnalyticalに積分し、Energy conservationを保つ必要がある。

SourceはReference/Mitsuba比較も使い、見た目だけでなくPhysically based parameterizationが期待通りかを検証する。

![Integration / validation](./images/frostbite_vol__035_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## 情報境界

- 原本PDF 57ページをRaw取得し、Text Layerと全ページRenderで再確認した。
- 同じ講演のPPTX版が別Documentとして登録されており、本NoteはPDFで確認できる簡潔なReferenceとして維持する。
- 4図はUnified Goal / Froxel / Data Flow / Integrationという別Knowledge Clusterとして継続採用した。
