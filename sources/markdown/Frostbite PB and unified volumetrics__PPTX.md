<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Volumetric, Froxel, VBuffer, Frostbite, ParticipatingMedia, PhysicallyBased
level: foundation / implementation
engine: Frostbite
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Physically-Based & Unified Volumetric Rendering in Frostbite — Speaker Notes版

## この資料で分かること

- FrostbiteがVolumetricをMaterial/Lighting/Integrationの共通Frameworkへ統一した設計理由。
- Froxel resolution、VBuffer format、Local Light tile list再利用など実装寄りのData Flow。
- Scattering coefficient / Extinction / Emissive / Phase parameterをScene Lightingから分離するPhysical Model。
- Temporal jitter/reprojection、Local Light shadow、Final integrationのTrade-off。
- 同一講演PDF版よりSpeaker Notes側に残る設計理由を、Implementation Contextとして読む方法。

## Media MaterialとLightingを別責務にする

MediaはAbsorption/Scattering/Emission/Phase等のPropertyを宣言し、どのLightが存在するかを知らない。Lighting SystemはVBufferへVoxelize済みのMedia Dataを読み、Surface Lightingと同じScene Light/Shadow informationをVolumeへ適用する。

![Unified volumetric overview](./images/frostbite_vol__012_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

この分離によってFog/Smoke/CloudごとにLighting codeを複製せず、**Material authoringとLight integrationをOrthogonalに拡張**できる。

## Froxel / VBuffer Data Layout

![Froxel / VBuffer](./images/frostbite_vol__016_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Screen Lighting TileをDepth方向へ伸ばすCamera-aligned Volumeを使う。Default tile 8×8、Depth 64の例。720pでは160×90×64、1080pでは240×135×64となり、RGBA16Fのfieldが数MB〜十数MB級になる。

VBufferは概ね:

- Scattering RGB + Extinction
- Emissive RGB + Phase g

へ分け、Media voxelizationとLighting evaluationのBoundaryにする。

## Local Light — 既存Tile Listを再利用する

Surface Deferred Lightingですでに作っているLight tile listをVolumeにも使う。Local Light数が増えても全Light×全Froxelを評価せず、Screen/Depthで候補を絞る。Shadowも同じScene Lighting contractから参照する。

![Volumetric data flow](./images/frostbite_vol__021_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Temporal Reprojection

毎Frame同じFroxel sampleを計算する代わりにSampling位置をJitterしHistoryへReprojectする。Sourceの設定例ではCurrent frame contribution約5%。

BenefitはSampling cost/noise低減。一方、Fast motion、Camera movement、変化の速いMediaではHistoryがTrailを作る。Motion Vectorが正確でないVolumeではTemporal ErrorがVisibleになりやすい。

## IntegrationはPhysical Modelの最終Gate

Ray segment内でScattered LightをExtinction込みで積分する。単純`radiance += scattering * step`ではStep size依存やEnergy errorが出るため、Constant coefficientを仮定したAnalytical integrationを用いる。

![Integration / validation](./images/frostbite_vol__035_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Reference rendererとのComparisonを使い、Parameterの意味とEnergy behaviorを検証する。Physically BasedというLabelはBRDFだけでなく、**Volume Parameter → Lighting → Integrationが一貫した意味を持つこと**を指す。

## PDF版との関係

Catalogには同講演のPDF/PPTXが別Originalとして登録されている。PDF版は完成SlideとしてのCompactなReference、PPTX版はSpeaker Notesを含むImplementation Contextを保持するDocumentとして分ける。Knowledge自体を二重に増やすためではなく、**Source representationの差を失わないため**に両方を残す。

## 情報境界

- Google Drive原本PPTXのSlide text / Speaker Notesを直接再取得して確認した。
- PDF版と内容が重なる箇所は共通知識として同じ4 Source-backed SVGを使う。
- Speaker Notesに存在しない外部の現代Volumetric技法を補完していない。
