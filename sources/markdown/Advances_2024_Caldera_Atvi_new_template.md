# Open Sourcing Call of Duty®: Warzone™'s Caldera Map

> **Source-faithful rebuild** of `Advances_2024_Caldera_Atvi_new_template.pptx`  
> SIGGRAPH 2024 / Activision  
> Speaker: **Marc Chevalier** — Distinguished Technical Artist  
> Topic: **Call of Duty: Warzone Caldera / OpenUSD dataset**  
> Primary source coverage: **14 / 14 slides reviewed, including Speaker Notes**

## 0. Source fidelity policy

このKnowledge NoteはGoogle Drive上の原PPTXを正本として、スライド順とSpeaker Notesを照合しながら再構築した。本文・数値・URL・注記・AppendixのUSD例を保持し、図表は読みやすい表またはsource-reconstructed図に正規化する。

原資料のslide bodyとSpeaker Notesに数値差がある場合は、勝手に一方へ統一しない。特にUSD translationの所要時間は、**slide body: 2 min / streaming cell, 3 h / entire level**、**Speaker Notes: roughly 3 min / cell, about 6 h for all geometric data** と別々に記録する。

---

## 1. Title / session context（slide 1）

**Open Sourcing Call of Duty®: Warzone™'s Caldera Map**

- Marc Chevalier — Distinguished Technical Artist
- SIGGRAPH 2024
- sourceのProceeding参照先: `https://advances.realtimerendering.com/s2024/`
- presenter handle（Speaker Notes）: `marcInTheCloud`
- project write-upとしてNotesに記載: `https://research.activision.com/publications/2024/08/open-sourcing-caldera`

Speaker Notesでは、project vision/supportに対してRobert DuffyとDylan Barrie、さらにActivision / Infinity Ward / Beenoxへのacknowledgementがある。

---

## 2. Agenda（slide 2）

原資料の進行は以下。

1. **Statistics**
2. **Demo**
3. **Access**
4. **Contribute**

Speaker Notesでは、まずdatasetの規模をnumbersから確認する流れとして導入される。

---

## 3. CalderaをOpenUSDとして公開する目的（slide 3）

Calderaは原資料で **“Our largest USD donation!”** と位置付けられている。

### World partition

- primary gridは **8 × 8 cells**。
- 各streaming cellはgeometryとmaterialsを保持。
- cellはshared trunk filesを除き、基本的にindependent。

### OpenUSD化

- **Based on OpenUSD**。
- PBR texturesをPNGとしてreference。
- proprietary materials/shadersは、そのままのruntime shaderではなく、flattened materialのbake、average color、texture channelなどを用いて近似する。

Speaker Notesが説明するproject目的は、これまで外部から利用しにくかった**大規模・高複雑度の実ゲームscene dataset**をindustryに提供し、将来のrendering systemやtoolのtestingに使えるようにすること。

元データはproprietary game-engine formatで、third-party rendererと直接互換ではなかった。そのためOpenUSDへconversionした。ただしconversionはgame imageを基準に設計されており、すべてのproprietary behaviorを完全再現するものではない。

Notesでは以前の類似公開例としてCall of Duty: Modern Warfare II（2022）の一部scene、いわゆる **“Giga Triangle Scene”** にも触れている。

---

## 4. Dataset statistics（slide 4）

![Caldera statistics](images/caldera__statistics_reconstructed_ja.svg)

原スライドの統計値をそのまま保持する。

| Metric | Source value |
|---|---:|
| Raw Game Assets | **580 GB** |
| Objects | **1.3 M** |
| Triangles | **5 Billion** |
| Images | **46 K** |
| Instances | **683 K** |
| Cg Materials | **13 K** |
| Materials | **43 K** |
| Terrain Size | **4 Km × 4 Km** |

Data sourceとしてslideに記載: `https://github.com/Activision/caldera/blob/main/caldera_data.csv`

Speaker Notesでは、580 GBはCaldera単体の最終配布物サイズという意味ではなく、Warzone experiencesやsingle-playerを含めてassets/resourcesが共有される**raw game install側の規模**として説明される。

13Kのproprietary **Cg materials**は、season / time of day / weather等のvariationを含むUSD表現へ変換され、slide上では43K materialsとして示される。

---

## 5. Demo / viewing environment（slide 5）

原資料は **“Let’s see it on the screen!”** として実データ閲覧へ移る。

- Pixar/NVIDIA系のUSD viewer用途の参照: `https://developer.nvidia.com/usdview`
- screenshot / viewing environment: `https://developer.nvidia.com/omniverse`

Speaker Notesでは、developer向けにはVisual Studioでdebugし、artist向けにはOmniverseでsceneを確認する例を説明する。USD assetsはOmniverseでも開ける。

また、OpenUSD sample collectionとしての公開先候補に `https://developer.nvidia.com/usd` が示され、当時example assetsを整備中であると説明される。demoではloadingとshader quality/performanceを見る意図がある。

---

## 6. Access — OpenUSD / NVIDIA / Activision（slide 6）

**Accessible in the OpenUSD sample collection.** という文脈で、原資料は以下のrepositoryを案内する。

- OpenUSD: `https://github.com/PixarAnimationStudios/OpenUSD`
- NVIDIA Omniverse: `https://github.com/NVIDIA-Omniverse`
- Activision Caldera: `https://github.com/Activision/caldera`

Speaker NotesではOpenUSD側をassets / APIs / SDKの入口、NVIDIA Omniverse側をrendererやPhysX等を含むopen-source examplesの入口として紹介する。

Calderaのproprietary assetsは元々複雑であるため、USD translationでは単純にfile formatを置き換えるだけではなく、何をneutral representationとして残すかを判断する必要がある。

---

## 7. Runtime game data と USD data の違い（slide 7）

### Data — Game

- efficient optimized runtime read
- changing system
- visibility systems
- game-engine固有のpracticeが統合されている場合がある

### Data — USD

- simple static data read
- normalized representation
- bake済みruntime形式ではないため、real-time向けに直接最適化されたdataではない

原スライドは、この違いを踏まえて **“So, forget your traditional loading time!”** と強調する。

Source-specific facts:

- mapは **772,722 individual files** で構成。
- OpenUSDはread/writeを高速化するため**blosc encoded archives**を作る、とslide注記に記載。
- extracted Seasons / Time of Dayを閲覧できる。

Speaker Notesでは、各USD cellはindependentだがroot構造を必要とし、**1 cell ≈ 500 MB、load ≈ 15 sec**程度と説明する。Caldera全体を一度にloadする場合は**order of one hour**の待ち時間になり得る。

---

## 8. In-game USD translation pipeline（slide 8）

![Caldera USD conversion](images/caldera__conversion_reconstructed_ja.svg)

原資料の概念フロー：

```text
Game data
  ├─ Game Materials
  ├─ Environment + Materials
  └─ Decals, etc.
        ↓ USD translation
USD data
  ├─ USD Materials
  ├─ Geometry + Materials
  └─ ...
        ↓
USD Graphic Stack
```

streaming cell側は、`Map01`, `Map01CT02`, `Map02`, `Map02CT02` 等のModels and Materialsから、USD側の`Models map00/map01/map02...`、`Materials map00/map01/map02...`、PBR Imagesへ変換する構造として示される。

### Slide bodyに書かれた所要時間

- **2 min for each streaming cell**
- **3 h for entire level**
- `* Converting only the objects.`
- `** Environment / Characters / Procedural`

### Speaker Notes側の説明

- conversionにはgame内の**hot reload pipeline**を利用。
- shipping featureへ影響させず、できるだけ多くのassetsをextractすることを優先。
- proprietary assetsは開発中に継続的に変更されるため、game内からextractする方式を採用。
- gameにはsource formatとpreprocessed formatがあり、一部textureはdisk package側の都合でsourceへ直接accessできない。
- **roughly 3 minutes per streaming cell** と説明。
- **exporting all geometric data takes about 6 hours** と説明。
- converterはfailureを追跡し、複雑なdataをsimple neutral archetypeへflattenする。
- Caldera公開dataにはgeometry / colors / lightsを含むが、**soundやgame logicは含めない**。
- empty materialやrender-state approximationも考慮が必要。

したがって、原資料内部には時間値の差がある。Source-faithful rebuildでは**2 min / 3 h（slide）**と**~3 min / ~6 h（notes）**の両方を保持し、どちらかに訂正・統一しない。

---

## 9. Caldera Player Data — next dataset（slide 9）

![Caldera player data](images/caldera__player_data_reconstructed_ja.svg)

原スライドは、AAA Open World Game MapとしてのCalderaに、別の**Player Data**を組み合わせる次のreleaseを紹介する。

Player Data fields:

- **Cadence (position)**
- **Death**
- **Danger areas**
  - Protected: Safe Zone
  - Danger: Gas
- **Weapon use and target**

Speaker Notesではdataset量を **4 million player frames** と説明する。sampleされたgameplay sessionsから、world position、gaze direction、death flags、player周辺のdanger zone、weapon fire有無、weapon target position等を扱う。

このslideは、単にscene geometryを公開するだけでなく、player behaviorに由来するview / usage dataを将来組み合わせる方向性を示している。

---

## 10. Research / project access（slide 10）

原スライド：

- `https://research.activision.com/`
- `research-inquires@activision.com`

Speaker NotesではCaldera自体のaccess先として再度以下を案内する。

- `https://github.com/Activision/caldera`

sourceはresearch siteとGitHubを、project / research resourceへ到達するための入口として扱っている。

---

## 11. Thank you / Questions（slide 11）

- **Thank You!**
- **Questions?**
- Marc Chevalier — Distinguished Technical Artist

Speaker Notes: “Thanks for your time and listening. Any questions?”

---

## 12. Caldera links（slide 12）

slide 12はQR codeとともに、すでに複数回登場したproject URLを再掲する。

- `https://github.com/Activision/caldera`

Preservation Mapでは**duplicate access pointerでunique technical informationがない**ため`omitted-with-reason`に分類する。ただしURL自体は本Markdownのslide 6 / 10で保持している。

---

## 13. Appendix（slides 13–14）

slide 13はAppendix divider。slide 14ではOpenUSD scene構成を、**Referencing / Payloads / Camera**という観点で補足する。

### References と Payloads

Speaker Notesの説明では、USDは複数streamからsceneを構成できる。

- **references**: external sourceからdataをloadし、scene graphへcomposeする。
- **payloads**: referenceに似るが、loadをdefer/controlできる。

原スライドのcode screenshotには、asset payload、variant set、reference、purpose、PointInstancer、metadataの組み合わせが示される。source screenshotの構造を読みやすく正規化すると次のようになる。

```usda
#usda 1.0
(
    payload = @tree.usda@
    variants = {
        string lod = "0"
    }
    prepend variantSets = "lod"
)

def Xform "Tree" (
    prepend references = @./worldly.usda@
)
{
    token purpose = "proxy"

    variantSet "lod" = {
        "0" { }
        "1" {
            over "tree"
            {
                def UsdGeomMesh "Eucalyptus_Tree_a_lod1" (
                    prepend references = @./asset.usda@</Eucalyptus_Tree_a_lod1>
                )
                {
                }
            }
        }
        ...
    }
}

def PointInstancer "Bramble_Tree" (
    prepend references = @./instances.usda@</Bramble_Tree>
)
{
    uniform int[] invisibleIds = [1111, 2222, 3333, 4444, 5555, 6666]
    custom point3f delta = [(-44, -77, 0), (554, 341, 0)]
    ...
}
```

source screenshot下部にはmetadata側の例としてasset path群、`tags = ["large", "typeTree"]`、特定要素の`active = false`等も表示される。これはOpenUSDでscene構造だけでなく、instance / LOD / metadata / activation stateを別streamからcomposeする例として提示されている。

### Camera / player data

Speaker Notesでは、gameplay camera dataも有用なdata sourceになり得ると説明する。artistがsceneを見るcameraとconsumer/playerが実際に見るcameraは異なるため、player dataからcameraを選択・parameterizeすることで、SP/MPそれぞれに対するgraphics optionやoptimizationの評価へつなげられる可能性を示す。

---

## 14. Source-derived takeaways

この資料がsourceとして直接示す主題は次の4点に整理できる。

1. **Production-scale scene datasetをOpenUSDへ移植すること自体がrendering R&D assetになる。** Calderaは5B triangles / 1.3M objects規模で、そのsizeとcomplexityが価値の中心。
2. **game runtime formatとneutral USD representationは目的が異なる。** runtime向けbake / visibility / proprietary material behaviorを、そのまま1対1で移せない。
3. **conversionはgame内pipelineへ組み込むことで継続的なasset変化へ追従する。** 一方でmaterial approximationやload timeなどtrade-offを持つ。
4. **geometryだけでなくplayer/camera dataを組み合わせる方向性がある。** 原資料は4M player framesを次datasetとして紹介している。

このsectionはsourceの内容を再整理したnavigation用まとめであり、上のslide-by-slide記録を置き換えるものではない。
