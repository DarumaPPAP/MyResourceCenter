<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: OpenUSD, Dataset, Warzone, AssetPipeline, Validation, SceneGraph
level: reference / dataset
engine: Call of Duty / OpenUSD
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Caldera — Call of Duty: Warzone OpenUSD Data Set

## この資料で分かること

- Calderaが「見た目を再現するAsset Pack」ではなく、Production級Game Sceneの**空間関係・Hierarchy・Metadata**を研究するためのOpenUSD Datasetであること。
- 約2×2 miles、約17.5M primitives、20億超pointsというScene規模と、Mesh / Instance / Skeleton / XForm等の構成。
- Texture / Materialを意図的に含めず、Proxy Variant / Point Instancing / Sub-mapでData sizeとScene Graph complexityを扱う方針。
- Call of Duty内部の深いNested Graphをほぼ1:1でUSD構造へ変換しつつ、Skeleton / Instancing / Annotationを残した理由。
- 36 matchesのPlayer movementと100万death positionsをGeometryと組み合わせ、Scene理解へ使えること。

## DatasetのGoal — Visual FidelityよりScene Relationship

CalderaはCall of Duty: Warzoneの同名MapからGeometryをOpenUSDへ変換した非商用Dataset。Productionの生Dataそのものではないが、Game worldのGeometry representation、Proxy、Hierarchy、Gameplayに意味のあるMetadataを残す。

資料が強調するのはImage生成や単体Mesh生成ではなく、**Semantically richなSceneをどう構築・解析・変更するか**。Film Datasetの高精細Model中心とは異なり、Gameは比較的高いScene Graph complexityを持つため、その研究用入力を公開することが狙い。

## Scale — Scene GraphそのものがResearch Target

![Caldera statistics](./images/caldera__statistics_reconstructed_ja.svg)

*原資料の統計を基に日本語で再構成。*

代表値:

| 項目 | Source値 |
|---|---:|
| Logical area | 約2 × 2 miles |
| Primitives | 約17.5M |
| Points | 20億超 |
| Mesh | 5.47M |
| Geom Subset | 5.89M |
| Instances | 2.8M |
| XForm | 3.99M |
| Skeleton | 167.6K |
| Point Instancer | 14 |

Up axisはZ、Unitはinch。巨大なGeometry量だけでなく、Instance / Scope / Skeleton / Transform等の多様なNodeが同じScene Graphへ存在する。

## Construction — Texture/Materialを捨てた理由

ReleaseではTextureとMaterialを含めない。理由はData sizeとMaterial translation問題に加え、今回の中心がVisual outcomeではなくGeometryとObject relationshipだから。

代わりにDataを扱いやすくするため、

- Proxy variants
- Point instancing
- Sub-maps

を使う。High-detail GeometryとProxyを切り替えられ、巨大Worldを一枚岩にしない。

## Conversion — Production Structureをなるべく壊さない

Call of Duty内部Mapは複数のBespoke formatを参照するDeeply Nested Graph。既存のDCC/Cinematic連携用Converterを活用し、OpenUSD Sceneへほぼ1:1のFile Structure対応を作った。

![Caldera conversion](./images/caldera__conversion_reconstructed_ja.svg)

*原資料のConversion説明を基に日本語で再構成。*

一部Dataは捨てられるが、Skeleton / Instancing / Scene Annotation等、Game特有の意味を持つ要素を残す。これは「USDへFlattenする」のではなく、**Production Sceneの関係性を研究できる形で移植する**Decision。

内部USD ToolはCaldera制作後に発達したため、古いSource Dataを新しいDepotへspliceして変換した。Branch間のBackwards Compatibilityが高く、修正は比較的小さく済んだと説明される。

## DCCで開けることと「扱えること」は別

主なValidationはWindowsの`usdview`。Houdini / Omniverse / Blender等でも試し、Mac Studio 128GB級も含むHardwareで確認したが、Full Dataset表示は現行DCCにとってChallengeだとされる。

つまりOpen Format化だけでLarge Scene問題が消えるわけではない。**Scene Streaming / Proxy / Instance / HierarchyをTool側がどれだけ効率よく扱えるか**もDatasetの研究価値になる。

## Player Data — GeometryへGameplay Contextを重ねる

![Caldera player data](./images/caldera__player_data_reconstructed_ja.svg)

*原資料のPlayer Data説明を基に日本語で再構成。*

Point Cloudとして:

- 36 matchesのAnimated Player positions
- 100万Player death positions

を収録する。Geometryだけでなく、人がその空間をどう通り、どこで倒れたかをOpenUSD APIから分析できる。講演では直感に反し、多くのdeathがOpen spaceではなくBuilding interiorにあった例も紹介される。

## 情報境界

- Google Driveの原本PPTX Speaker Notes / Slide textを直接再取得して全体を再構成した。
- Datasetは非商用利用で公開されたものとして説明される。具体的利用条件はDataset LICENSEが正本。
- 既存3図はStatistics / Conversion / Player Dataという別のKnowledge Clusterで、Proseより速く理解できるためRepresentation Decisionで継続採用した。
