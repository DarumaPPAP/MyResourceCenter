# Caldera — Call of Duty: Warzone OpenUSD Data Set

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: OpenUSD, Dataset, Warzone, SceneGraph, AssetPipeline, PlayerData, Validation
level: reference / dataset
engine: Call of Duty / OpenUSD
source_format: PPTX
language: ja (technical identifiers preserved in English)
source_scope: original_pptx_slide_text_and_speaker_notes_slides_1_14
coverage_status: complete
-->

> **Knowledge Note V2**: SIGGRAPH 2024 Advances in Real-Time Renderingで紹介されたCalderaを、公開目的、規模、Constructionの取捨選択、Production graphからOpenUSDへのConversion、DCCでの制約、Player point cloudsまで追えるように再構成した日本語技術資料です。

## この資料で分かること

- Calderaが完成画像を再現するasset packではなく、Production級game sceneの**spatial relationship、object hierarchy、metadata**を研究するためのOpenUSD datasetであること。
- 約2 miles × 2 miles、約17.5M primitives、20億超pointsという規模と、Mesh / Geom Subset / Instance / Skeleton / XForm等の構成。
- Texture / Materialを意図的に含めず、Proxy variants / Point instancing / Sub-mapsで公開dataをmanageableにした判断。
- `map files` / `xmodels` / `GDTs`等を参照するdeeply nested graphを、重要なgame-specific featuresを残しながらOpenUSDへほぼ1:1で移した流れ。
- 古いCaldera sourceを後発のUSD toolsがある最新depotへ移して変換できた理由と、DCC interoperabilityだけでは解消しないlarge-scene制約。
- 36 matchesのanimated player positionsと100万player death positionsをGeometryと同じ空間で扱う意味。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| slides 1–2 | Presentation identity、release scope、非商用条件、約3 GB、proxy / high-detail / metadata | 資料の位置づけ / 公開範囲と利用条件 |
| slide 3 | Visual fidelityよりscene relationshipを重視する研究目的 | 研究対象は完成画像ではなくSceneの関係構造 |
| slide 4 | 座標系、world scale、primitive / point / prim type統計 | 規模と座標系 |
| slide 5 | `usdview` walkthrough、hierarchy、variant、camera、death heat map | usdviewで確認できる構造 |
| slide 6 | Texture / Material除外、Proxy variants、Point instancing、Sub-maps、Filmとの対比 | Construction / Film datasetとの違い |
| slides 7–8 | Bespoke graph、既存converter、near-1:1対応、後発toolchain、DCC確認と制約 | Conversion / DCC互換とLarge-scene制約 |
| slide 9 | 2種類のPlayer point cloudとSource内の観察例 | Player Data |
| slides 10–11 | Credits、release / download / feedback経路 | Credits / 入手とFeedback経路 |
| slides 12–14 | Q&A / Appendix終端 | Technical claimなしとして確認済み |

## 情報境界

- **Primary Source**: Google Drive上の`Advances_2024_Caldera_Atvi_new_template.pptx`。Drive file IDと、取得時点で唯一確認できたrevision IDを固定し、slide textとspeaker notesを14 unitすべて再取得した。
- Connectorが元PPTX binaryのchecksumを返さず、opaqueなstream referenceをrepository shellへmaterializeできなかったため、binary SHA-256は未取得。代わりに取得した全文snapshotをEvidence Workspaceへ保存し、SHA-256 `2dfc0b78a9feb231a0a2dab122c5aa1dcc5ed47833a524abf863328e81796b0f`で固定した。
- `source_scope`は取得できたslide textとspeaker notesの全14 units。Original slide visual自体をEvidenceとして採用してはいない。本資料の3図はtext / notesのFactから作った**再構成図**である。
- Introductionは`most of the geometry`、`complete geometric representation`、`conversion of parts`を併記する。本Noteはこれを「production sourceのlossless copy」とは解釈せず、公開OpenUSDの厳密な完全性範囲は未定義として扱う。
- 非商用利用という説明はSource Factだが、実際の利用条件はDataset repositoryの`LICENSE`が正本。
- 「deathのmajorityがinside buildings」は収録dataについて講演内で示された観察例であり、他mapや全player behaviorへ一般化しない。
- Translationで破棄された全field、各DCC testの完全なhardware条件、full-dataset open/loadのbenchmark値はSourceにないため補っていない。

## 資料の位置づけ

Calderaは、`Call of Duty: Warzone`の同名mapに由来するgeometryをOpenUSD sceneとして公開したdatasetである。講演はこれをactual production dataそのものではなく、production dataの一部をopen-source USD形式へ変換したものと説明する。

公開版には複数levelのproxy、高詳細geometry、cover nodesやlighting volumes等の意味を持つmetadataが含まれる。配布規模は約**3 GB**。研究、DCC demo、benchmark等の非商用用途を想定して公開された。

## 公開範囲と利用条件

このdatasetを読むときは、次の3点を分ける必要がある。

1. Warzone runtimeが直接読むproduction depot全体ではない。
2. Geometry / hierarchy研究に重要な関係構造をOpenUSDへ変換した公開物である。
3. Texture / Materialを含む最終画の再現資料ではない。

Sourceはgeometry範囲について複数の言い方をしているため、「Caldera mapのすべてのproduction fieldが無損失で入っている」とは断定できない。一方、Proxy levels、高詳細geometry、cover nodes、lighting volumes等、scene relationshipを調べるための主要要素があることは明示される。

## 研究対象は完成画像ではなくSceneの関係構造

講演が不足領域として挙げるのは、画像や単体Meshの生成ではなく、次のようなscene-levelの問題である。

- object hierarchyを含むsemantically rich environmentをどう構築するか。
- 大規模なenvironment geometryをどう解析するか。
- 一度作ったsceneをどう継続的に変更するか。

そのため、Calderaの価値はmodel単体の見た目だけではなく、sub-map、instance、transform、skeleton、annotation等が作る**関係の密度**にある。

## 規模と座標系

![Calderaの規模とprim type構成](./images/caldera__statistics_reconstructed_ja.svg)

*原資料slide 4の統計を基に日本語で再構成。Barは共通unitのprim/node countだけをzero baselineで比較し、world extentとpoint countは別metricとして表示。*

| 項目 | Source値 |
|---|---:|
| Up axis | `Z` |
| Unit | inch |
| Logical area | 約2 miles × 2 miles |
| Primitives | 約17.5M |
| Points | 20億超 |
| Mesh | 5.47M |
| Cubes | 373.11K |
| Geom Subset | 5.89M |
| Instances | 2.8M |
| Point Instancer | 14 |
| Scope | 1.61M |
| Skeleton | 167.6K |
| XForm | 3.99M |

この内訳は、単にtriangleやpointが多いというだけでなく、多数のtransform、scope、instance、skeletonを持つscene graphであることを示す。なおSourceはこれらをnode / object typeのbreakdownとして示すが、全categoryの排他性までは説明しないため、単純合計を「総primitive数」として再計算しない。

## usdviewで確認できる構造

講演のwalkthroughでは、`usdview`上で次を確認できると説明する。

- hierarchyを辿ってscene内部へ入る。
- proxy geometryとhigh-detail geometryを切り替える。
- camera scenes間を移動する。
- player dataを表示する。
- player death locationsをdensity heat mapとして見る。

このwalkthroughは、Calderaが静的なmodel collectionではなく、variant、camera、hierarchy、spatial dataを含むsceneであることを示す。

## Construction：何を残し、何を外したか

| 判断対象 | 採用内容 | Sourceが示す理由 / 結果 |
|---|---|---|
| Texture / Material | 公開版へ含めない | Dataが巨大になり、Material translation問題を生む。今回の中心はvisual outcomeではない |
| Geometry representation | Proxy variants | Proxyとhigh-detailの切替を持たせる |
| Repeated content | Point instancing | 大規模sceneをmanageableにする |
| World partition | Sub-maps | 一枚岩ではないhierarchyを保つ |
| Research focus | Geometry / object relationships | Construction、analysis、modification研究へ焦点を合わせる |

重要なのは、Texture / Materialが「変換できなかったから偶然欠けた」のではなく、容量・translation complexity・研究目的を揃えるために外された点である。結果としてCalderaはfinal-frame visual fidelityのreferenceではなく、scene graph研究用inputとして位置付けられる。

## Film datasetとの違い

講演はFilm dataとの対比を次のように説明する。

| 観点 | Film data per shot | Caldera / game scene |
|---|---|---|
| Model fidelity | 極めて高い傾向 | decent fidelity |
| Scene graph complexity | 比較的低い傾向 | 非常に高い |
| 目立つ構造 | Shot内の高品質asset | sub-map / instancing / hierarchy等の関係密度 |

これは全Film/Game datasetへの普遍的分類ではなく、講演者がCalderaの特徴を説明するために置いた対比である。

## Conversion：Production structureを残す

Call of Dutyのmapは、`map files`、`xmodels`、`GDTs`等を参照するdeeply nested graphとして構成される。社内には、third-party applicationでのscene load、animation reference、cinematics、outsourcing、forked technology間の交換等のため、すでに複数formatからのconversion経路があった。

![CalderaのProduction graphからOpenUSDへの変換](./images/caldera__conversion_reconstructed_ja.svg)

*原資料slides 7–8のConversion説明を基に日本語で再構成。*

採用したのは、独自形式を平坦なgeometry dumpへ潰す方法ではなく、元file structureと**ほぼ1:1**の対応をOpenUSD sceneに作る方法だった。一部dataは破棄されたが、Sourceが保持例として明示するのは次の3つである。

- Skeletons
- Instancing
- Scene annotations

「OpenUSDにした」ことより、production sceneの関係を調査できる形で残したことがDecisionの中心にある。

## Conversion：後発USD Toolchainへ移す

Caldera map制作時点より後に、内部USD toolsの多くが開発された。Call of Dutyではproject contentとtoolsが複数branchを持つ単一depotに密接に結び付いているため、公開変換では古いCaldera source dataを最新depotへspliceし、後発toolchainを利用した。

Branch間が概ねbackward compatibleだったため、必要なfixはminimalだったと説明される。ただしこれは「年代の違うassetは常に自動変換できる」という一般則ではなく、このdepot / branch構成で得られた結果である。

## DCC互換とLarge-scene制約

| 観点 | Sourceで確認できる内容 |
|---|---|
| 主なvalidation surface | Windows上の`usdview` |
| 他のDCC例 | Houdini、Omniverse、Blender |
| OS / hardware例 | 複数OS、Mac Studio 128 GB memory構成を含む |
| 残る制約 | Full dataset表示はcurrent hardware上の多くのapplicationでchallenging |

OpenUSD化はinteroperabilityの入口を作るが、巨大sceneを各DCCが効率よくload、traverse、displayできることまでは保証しない。講演は、公開datasetがlarge-data handling改善を促すことも期待している。

## Player Data：Geometryへ実プレイ文脈を重ねる

![CalderaのGeometryとPlayer point clouds](./images/caldera__player_data_reconstructed_ja.svg)

*原資料slides 5 / 9のPlayer Data説明を基に日本語で再構成。Movementとdeathは独立したPoint Cloud inputとして表示。*

収録される2種類のPlayer dataは次の通り。

| Point Cloud | Source量 | 意味 |
|---|---:|---|
| Animated player positions | 36 matches | Map内でplayersがどう移動したか |
| Player death positions | 1,000,000 positions | Playersがどこでdefeatedされたか |

これらはDCCへsceneとしてloadするか、`OpenUSD API`からscriptで扱える。Geometry / hierarchyと同じspatial contextにplayer dataがあるため、空間構造とmovement / death densityを結び付けたvisualizationやanalysisの入力になる。

講演では、teamがdeathの多くはopen spacesにあると予想した一方、実際にはmajorityがinside buildingsだった例を紹介する。この観察は、geometryだけでは得にくいbehavior contextを重ねる価値を示すが、因果関係や全mapへの一般則までは示していない。

## 入手とFeedback経路

公開先は`https://github.com/activision/caldera`。講演では、USD blobsをbinaryとして管理しているため、Git cloneよりGitHub Releaseのtarball / zipを取得する方が容易と説明する。

Data上の問題や要望はGitHub issue trackerで受け付け、datasetを更新・改善していく方針も示された。

## Decision Trail

```text
Image / Mesh単体より、semantically richなScene研究用dataが不足
    ↓
Visual fidelityではなくspatial relationship / hierarchyを中心に置く
    ↓
Texture / Materialは容量・translation complexity・非中心領域のため除外
    ↓
Proxy variants / Point instancing / Sub-mapsで巨大Sceneをmanageableにする
    ↓
Bespoke formatsを参照するdeeply nested production graphが入力
    ↓
後発USD toolsを使うためCaldera sourceを最新depotへsplice
    ↓
Backward compatibilityによりminimal fixesで移行
    ↓
最新depot内で既存converter経路と後発USD toolchainを利用
    ↓
元構造とほぼ1:1のOpenUSD対応を作り、Skeleton / Instancing / Annotationを保持
    ↓
Geometry + Player point cloudsを同一空間で研究可能にする
    ↓
ただしTexture / Material、破棄data、DCC full-scene表示制約は残る
```

Sourceにない「比較検討した別の公開format」や定量performance thresholdは追加していない。明示されたRejected / Excluded choiceはTexture / Materialをrelease scopeへ含める案であり、Conversionでは既存converterとdepot compatibilityを活用した採用経路が中心である。

## Credits

Original Caldera mapは主にRaven Softwareが制作し、Beenox、High Moon Studios、broader Call of Duty teamsが支援した。Dataset releaseにはKoen Vroeijenstijn、Mathew Varghese、Xav de Matos、Senwhaa Lim、Michael Vance、Natasha Tatarchukが関与し、Pixar、NVIDIA、SideFX、Stanfordのstaff / facultyからearly feedbackを得たと記載される。
