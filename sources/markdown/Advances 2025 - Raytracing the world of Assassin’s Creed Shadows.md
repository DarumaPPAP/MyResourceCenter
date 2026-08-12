<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: RayTracing, RTGI, GPUDriven, SceneDescription, PlatformScalability, Ubisoft
level: production / implementation
engine: Anvil / Assassin’s Creed Shadows
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Ray Tracing the World of Assassin’s Creed Shadows

## この資料で分かること

- 256km²級Open World、Weather/Time/Season変化を前提にPrecomputed LightingだけではData/Bakeが成立しない理由。
- RTGIのためにRendering SceneをそのままTLASへ入れず、Ray Tracing専用のCoarse Scene Descriptionを作る設計。
- Material/Alpha Test/Seasonal VariationをRay hit側で扱うためのData preparation。
- Screen-space traceとBVH traceを組み合わせ、10k超ProbeをCascaded Volumeで更新するArchitecture。
- GPU/CPU負荷・Platform差を吸収するためにDynamic TLAS、Async work、Scalabilityを組み込んだProduction設計。

## PrecomputeがScaleしない — RTGIはQuality FeatureよりProduction Decision

SourceではOpen WorldのLighting variationを、14 Weather states、11 Time-of-day key frames、4 Seasons等の組合せとして扱う。均一Probeを素朴にBakeすると、資料上の試算では256km²・44 keyframes・624日級・約1.9TBへ膨らむ一方、Shipping用Bakeも33 keyframes / 5日 / 約10GB規模になる。

ここでのRTGI導入理由は「Ray Tracingの方が綺麗」だけではない。**Lighting variationをDataとして事前列挙するProduction ModelそのものがOpen Worldの変化量に追いつかない**ことが中心。

## Ray Tracing専用Scene Descriptionを作る

Raster Sceneをそのまま高DetailでBVH化するとMemory / Build / Update costが大きい。SourceではRay Tracing側へCoarse representationを用意する。

- Low LOD Geometryを優先。
- SkinningやMoving Vegetation等を限定。
- ClutterをCulling。
- TerrainはCamera周辺を中心に管理。
- Ray hitで必要なPer-triangle / Material Dataを別途保持。

![RT scene structure](./images/ac_shadows__028_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.28周辺）。*

これは「RTへGeometryを全部渡す」のではなく、**GI Visibilityに必要なScene fidelityだけを別Data Productとして作る**考え方。

## MaterialをRay Hitで再現する

Alpha TestやSeasonal appearanceがRasterとRTでズレるとGIだけ別世界になる。そこでRT向けMaterial representationを統一し、Alpha-test informationをBake/PackしてRay hitで利用する。Season variationもLUT等へ整理し、同じGeometryでも季節状態を反映する。

![Ray tracing material/data path](./images/ac_shadows__037_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.37周辺）。*

## Screen Trace + BVH Trace

Primary visibilityに近い情報はScreen-spaceで安く拾い、画面外・遮蔽等で不足する部分をBVH traceへFallbackする。RTGIを「全Pixelで高品質なLong Rayを飛ばす」問題にせず、**安いVisibility Sourceから順に使う**。

Ray resultは直接Full-resolution GIとして使うのではなく、Probe / Cacheへ集約する。

## Cascaded Probe Volume

Sourceでは5 cascades、各16×16×8、合計10,240 probesの構成例が示され、Cascade spacingを約2mから32mへ拡大する。Nearは細かく、Farは粗くすることでWorld scaleとUpdate budgetを両立する。

Probeはすべてを毎Frame更新しない。History、Priority、Camera movement、Lighting change等に応じてUpdate対象を選び、Ray budgetを分散する。

この構造はRTGIを「Ray count」だけで管理せず、**Spatial cacheの更新問題**へ変換している。

## Dynamic TLASとAsync Update

Open WorldではObject/Season/Visibilityが変化するためTLASを固定できない。SourceはDynamic rebuild/updateをAsync workへ寄せ、Graphics Queueと重ねる。TerrainやLarge structureもCamera-relativeな更新範囲を使い、World全体を同じ頻度で再構築しない。

## Platform Scalability

RT-capable hardwareでもRay budgetは同じではない。SourceはHardware/Modeに応じてProbe update、Ray count、Distance、Scene fidelity等を調整する前提を置く。

![Platform / RTGI performance](./images/ac_shadows__129_ja.svg)

*原資料の技術内容を基に日本語で再構成（p.129周辺）。*

Productionで重要なのは、RTGIが単一Algorithmではなく、Scene representation / Probe density / Update cadence / Async scheduling / Quality modeをまとめた**Scalable System**であること。

## Failure / Trade-off

- Coarse RT SceneはRasterとの形状差を持つため、代表性が低すぎるとGI/Shadow consistencyが壊れる。
- Dynamic TLASは変化へ追従できるがBuild/Update costをBudget化する必要がある。
- Probe cacheはRay数を抑えられる一方、History/Update delayを持つ。
- Screen-space traceは安いが、画面外情報を持てない。
- Platform差が大きいため「RT On/Off」だけではなくQuality Dimensionを複数持つ必要がある。

## 情報境界

- 原本141ページPDFをText LayerとRender pageで再確認し、既存NoteのFactを照合した。
- Performance/Memory値はSourceの特定構成に依存し、他Engineへの一般値ではない。
- 既存3図はScene Description / Material Data / Platform Performanceという別Clusterを担当するためRepresentation Decisionで継続採用した。Probe Cascadeは数値表とProseの方が正確に条件を保持できるため追加図を作らなかった。
