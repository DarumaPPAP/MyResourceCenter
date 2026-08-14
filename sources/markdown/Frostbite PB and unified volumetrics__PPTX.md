# Physically-Based & Unified Volumetric Rendering in Frostbite — Speaker Notes版

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full_pptx_text_and_speaker_notes
coverage_status: complete
language: ja
source_id: 1OkbS7E0wkly1drrra9afwBK1Zco8bT_k
document_id: DOC-7E8B968F5D91
-->

## この資料で分かること

- Fog、light shaft、particleを別々の特殊Effectとして増やすのではなく、**Participating Mediaの共通Material / Lighting contractへ戻す**設計思想。
- Camera frustum aligned 3D textureをFroxelへ分割し、既存のtiled lightingとlight listを共有する理由。
- V-Bufferへ`scattering / extinction / emissive / phase g`を保持し、Material生成とLighting評価を分離するData Flow。
- 1 sample / FroxelをTemporal Integrationで成立させる方法と、moving material / moving lightでtrailが残る限界。
- Source自身が`Wrong`とした単純なfront-to-back accumulationを、Froxel内部の解析積分へ置き換える理由。
- PS4 / 900p条件における8×8と16×16 Froxelのcost差、およびXY resolutionが強いQuality / Performance scalerになること。
- Volumetric shadow map、particle voxelization、sun向けFourier Opacity Mapsを、共通化できる部分と特殊解が残る部分に分けて読む方法。
- 同名PDFでは落ちやすい、Speaker Notes由来の実装理由・失敗・将来課題。

## この版の位置づけ — Speaker NotesでImplementation Contextを補う

この資料は、同じ講演のPDF版Knowledge Noteとは別に、Google Driveへ登録されているPPTXとSpeaker NotesをPrimary Sourceとして扱う。

スライド本文だけを見ると「Froxelを使う」「Temporalを使う」「Volumetric Shadowを使う」という機能一覧になりやすい。一方Speaker Notesには、なぜ既存方式では不足したのか、どのdataを線形量のまま保持するのか、どこを安価な近似とし、どこを物理的に直したのか、さらに何が未解決なのかが明記されている。

したがって本稿の中心は、Feature listではなく次の責務境界である。

```text
Participating Media Material
    ↓ voxelize
V-Buffer / Froxel Data
    ↓ evaluate with scene lights
Scattering + Extinction
    ↓ temporal integration
History-stabilized Volume
    ↓ analytical front-to-back integration
Final {Li, Tr}
    ↓
Opaque / Transparent Scene Composition
```

## Problem — 個別Volumetric Effectを増やし続けない

Frostbiteでは既にdistance / height fog、screen-space light shafts、particles等のVolumetric表現が存在していた。しかしSourceが置いた問題は「それらの品質が低い」ことだけではない。

用途ごとに別Systemを持つと、Fog、Particle、Opaque / Transparent Surface、Light、Shadowの相互作用がそれぞれ別契約になりやすい。そこで講演では次を要求として置く。

| Requirement | Source上の意味 |
|---|---|
| Physically based volumetric rendering | 吸収・散乱・位相など意味のあるMaterial parameterを使う |
| Decouple material from lighting | Media自身の物性と、どのLightで照らすかを分離する |
| Coherent results | Effectごとに光学挙動が変わる状態を避ける |
| Unified interactions | Regular / volumetric shadow、opaque、transparent、particleを同じ系へ接続する |
| Art-direction freedom | 物理量を基礎にしつつproductionで制御可能にする |

Speaker Notesは「全てを完全に一つへ統合した」とは述べない。後述するsun / particle向けFourier Opacity Mapsは、品質のために残した**non-unified special case**として明示される。ここが“Unified”を過剰一般化しない重要な境界である。

## Material Contract — 物理量をLightingから切り離す

Participating Mediaは次の量で定義される。

| 量 | Source記号 | 意味 |
|---|---|---|
| Absorption | `σa` | 単位距離あたりの吸収 |
| Scattering | `σs` | 単位距離あたりの散乱 |
| Extinction | `σt` | `σs + σa` |
| Albedo | `ρ` | `σs / σt` |
| Phase | `g` | Henyey-Greenstein系の散乱方向性 |
| Emissive | `σe` | Media自身の発光 |

Artistは`{absorption, scattering}`または`{albedo, extinction}`でauthoringできる。Speaker Notesは、この値を単なる見た目用sliderとして扱うのではなく、Artistが意味を理解するtrainingが重要だと強調する。

このMaterial contractを先に固定することで、Fog volumeをどのLightが照らすかというLighting responsibilityを後段へ分離できる。

## Froxel / Clip-Space Volume — 見える領域へ3D Sampleを集中する

Camera frustum aligned 3D textureを使い、world-space上の各cellを**Froxel（Frustum Voxel）**として扱う。

![Froxel / Clip-Space Volume](./images/frostbite_vol__012_ja.svg)

*PPTXのclip-space volume / tiled-lighting説明を基に再構成。*

Frostbiteは16×16 pixel tileのtiled deferred lightingを持つ。Volume tileをこのlight tileへalignし、既存のculled light listをVolumetric Lightingでも再利用する。

Sourceのdefault設定は次の通り。

| Item | Source値 |
|---|---:|
| Volume tile | 8×8 pixels |
| Depth slices | 64 |
| 720p | 160×90×64 Froxels |
| 720p RGBA16F texture | 約7 MB / texture |
| 1080p | 240×135×64 Froxels |
| 1080p RGBA16F texture | 約15 MB / texture |

この数値は「Froxel方式なら常にこのMemory量」という一般値ではない。講演時点のformat / resolution / slice条件に対応するSource値である。

ここで重要なのは、Volume resolutionが単なる画質設定ではなく、**Memory、Light evaluation数、Temporalで隠す必要のあるaliasing量を同時に動かす設計変数**であることだ。

## V-Buffer — Material Dataを線形量のまま保持する

Depth fog、height fog、local fog volumeをFroxelへvoxelizeし、V-BufferへMaterial propertyを蓄積する。

![V-Buffer Data Flow](./images/frostbite_vol__016_ja.svg)

*PPTXのParticipating Media property voxelizationとLighting分離を基に再構成。*

Speaker Notesでは、Scattering / Emissive / Extinctionは線形量なので加算し、Phase `g`はaverageすると説明される。また講演時点ではExtinctionをwavelength independentにしてVolume costを抑えている。

V-Bufferは2本のRGBA16Fとして説明される。

| Buffer | R | G | B | A |
|---|---|---|---|---|
| PM properties 0 | Scattering R | Scattering G | Scattering B | Extinction |
| PM properties 1 | Emissive R | Emissive G | Emissive B | Phase `g` |

ここでMaterialをLighting済みColorとして焼き込まないことが重要である。同じMedia fieldをSun、Ambient、Local Light等へ接続できる。

## Lighting — Surface用Light Cullingを再利用する

各FroxelではMaterial propertyをsampleし、Scattered LightとExtinctionを評価する。

### Ambient / Indirect

Local fog volumeの中心でFrostbite diffuse SH light probeをsampleし、phase functionに対してSH cosine lobeとして積分する。Speaker Notesでは**1 local fog volumeにつき中心の1 probe**という具体的な近似が説明される。

### Sun

Sun Lightはcascaded shadow mapをsampleする。

### Local Lights

既存のtiled-lighting codeとpost-culling forward tile light listを再利用する。さらにMaterial property上Scatteringが無いFroxelではLocal Light処理自体をskipする。

これは「Volumetric専用のLight管理を別に作る」のではなく、既にSurface Lightingで払っているVisibility / Culling結果を共通resourceとして使う設計である。

## Temporal Integration — 1 Sample / Froxelの代償を時間方向へ移す

Sourceは1 Froxelあたり1 scattering / extinction sampleを使う。厚いMediaやShadowではunder-samplingが目立ち、Camera motionで強いaliasingが出る。

採用策はTemporal Integrationである。

![Temporal Volumetric Integration](./images/frostbite_vol__021_ja.svg)

*PPTX Speaker Notesのsample jitter / reprojection / EMAを基に再構成。*

処理は次の通り。

1. Halton sequenceでsample位置をframeごとにjitterする。
2. 同一view ray上では同じoffsetを使う。
3. Material sampleとScattering sampleを同期してjitterする。
4. Previous frameのScattering / Extinctionを現在Froxelへreprojectする。
5. Current frameを**5%**としてhistoryとExponential Moving Averageでblendする。
6. Previous frustum外ならhistoryを使用しない。

ただしSpeaker Notesは、この手法を完成解として扱わない。

- Material animationはtrailを残す。
- Moving lightもtrailを残す。
- Volumeが交差した場合のvelocityをどう扱うかが難しい。
- Fluid simulationのようなanimated volumeはさらに難しい。
- Neighbour clampingは候補として挙がるが、完全解とはしていない。

つまりTemporalはSample costを下げる代わりに、**History validityという別の問題を導入する**。

## IntegrationはPhysical Modelの最終Gate

Scattering / Extinction Volumeをview ray方向へfront-to-backで積む際、Sourceは単純実装を明示的に`Wrong`とする。

```text
accum.rgb += scattering * accum.transmittance
accum.transmittance *= exp(-extinction * stepLength)
```

問題はScattered Light sampleを1個しか使わないこと自体ではなく、Froxel内部で変化するTransmittanceを一つの値で代表させることにある。高ExtinctionではEnergy conservationが崩れ、Volumetric Shadowがあってもlight leakが生じる。

Sourceの採用判断は、Froxel depth `D`の中でScattered Light `S`とExtinction `σt`を一定と仮定し、Transmittanceに対して解析積分すること。

```text
∫[0..D] exp(-σt x) S dx
    = (S - S exp(-σt D)) / σt
```

これは「Sampleを大量に増やす」のではなく、1 sampleというbudgetを維持したまま**step内部の積分式を正す**Decisionである。

またScattering/Transmittance BufferではTransmittanceそのものよりExtinctionを保持する。Speaker NotesはExtinctionが線形量であり、Temporal Integrationにも適していることを理由としている。

## Final Scene Composition — OpaqueとTransparentでCostを分ける

Final VolumeはView ray上の`{Li, Tr}`を保持し、pre-multiplied color / alphaに似た形でSceneへ適用する。

- Opaque surface: per pixelで適用。
- Transparent surface: Source時点ではVolumeをper vertexで評価し、per pixelへ適用。
- Speaker NotesではTransparentもper pixelへ切り替えることを検討していると説明する。

ここでも完全な一律処理ではなく、QualityとCostの違いに応じてSurface typeごとに評価頻度を変えている。

## Performance — XY Froxel Resolutionが強いScalerになる

講演のPS4性能例は900p / 64 depth slicesで、Sun + shadow cascade、14 point lights、うち2 lightsがregular + volumetric shadow、6 local fog volumes、全てdensity textureありというScene条件を持つ。

![PS4 900p Volumetric Performance](./images/frostbite_vol__035_ja.svg)

*PPTXのPerformance値を再構成したBar Chart。*

| Stage | 8×8 tile | 16×16 tile |
|---|---:|---:|
| PM Material voxelization | 0.45 ms | 0.15 ms |
| Light scattering | 2.00 ms | 0.50 ms |
| Final accumulation | 0.40 ms | 0.08 ms |
| Application / Fog pass | +0.10 ms | +0.10 ms |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8時のLight Scatteringは次の内訳で示される。

| Component | GPU time |
|---|---:|
| Local lights | 1.1 ms |
| Sun scattering | +0.5 ms |
| Temporal integration | +0.4 ms |

16×16は大幅に軽いが、XY方向のVolume resolutionは粗くなる。Sourceの結論は「16×16が正解」ではなく、high / low frequency media、Local Light、Emissive等のuse caseに合わせて計画すること。

これらはPS4 / 900p / 当該SceneのSource値であり、現代GPUや別resolutionへそのまま換算しない。

## Volumetric Shadow — Secondary Rayを共有VolumeへCacheする

Heterogeneous Mediaでは、Light位置のExtinctionだけではLight-to-sample間のTransmittanceを表せない。またCamera frustumだけのMedia dataでは、画面外のShadow casterを拾えない。

Sourceは追加のExtinction VolumeとVolumetric Shadow Mapを用意し、LightからのTransmittanceを3D textureへ保持する。

![Volumetric Shadow Architecture](./images/frostbite_vol__shadow_architecture_reconstructed_ja.svg)

*同一講演のVolumetric Shadow構成をSource Factのみで再構成。*

講演ではCommon Light Shadow Systemに次を接続する。

- Opaque
- Particles
- Participating Media

Regular Shadow MapとVolumetric Shadow Mapは代替関係ではなく、Visibilityを掛け合わせる関係にある。

PS4上のSource例では、Volumetric Shadow Mapのray marchingについてSpot Light **0.04 ms**、Point Light **0.14 ms**が示される。Particle voxelizationは1k particlesでDefault **0.03 ms**、High Quality **0.25 ms**。これらもMap size / quality / platformを含む講演条件に限定する。

## Particle / Sun — Unifiedにしない特殊解も残す

Speaker Notesで特に重要なのは、「Unified systemを作ったから全特殊解を捨てた」とはしていないことだ。

SunとParticleの高品質なScattering / Self-shadowingには**Fourier Opacity Maps**を使い、productionで利用していると説明する。同時にSpeaker Notesはこれを「sun向けのspecial caseで、non-unified」と位置づける。

理由は、Sunが要求するsharp silver-lining等の品質へ対応するためである。

この判断から得られるのは、「統一Architectureは特殊最適化を禁止する」という原則ではない。**共通Contractへ寄せる範囲と、品質のために例外を残す範囲を明示する**ことが重要になる。

またPhysically-based sky / atmosphereについても、Frostbite / Ghost / DICEの協業でproduction利用されている例が示される。ただしこれを本稿のUnified Froxel Pipelineと完全に同一実装だとは扱わない。

## Decision Trail

| Problem / Requirement | 代替・Failure | Adopted Design | 残るConstraint |
|---|---|---|---|
| Fog / shaft / particleが別System | EffectごとにMaterial / Light interactionが分散 | Physically meaningful Participating Media contract | Artist trainingが必要 |
| Volume Lighting専用Light Cullingは重複 | 全LightをVolumeごとに再評価 | Screen tiled-light listを再利用 | Tile alignment / resolution管理が必要 |
| 1 sample / Froxelでaliasing | Spatial sample増は高Cost | Halton jitter + reprojection + EMA | Moving media / lightでtrail |
| 単純front-to-back積分がEnergyを壊す | Source上で`Wrong` | Froxel内部を解析積分 | Froxel内でS / σt一定という近似 |
| Camera外MediaがShadowへ必要 | Main-view V-Bufferだけでは不足 | Additional Extinction Volume + Volumetric Shadow Map | Volume生成 / ray marching cost |
| Unified化だけではSun quality不足 | 共通系だけで全品質を賄う | Fourier Opacity Mapsをspecial caseとして残す | 完全統一ではない |
| Qualityを上げたいがConsole budgetがある | 8×8固定 | 8×8 / 16×16等をuse caseで選択 | XY resolution低下とのtrade-off |

## Future Workを実装済みと読まない

Speaker Notes / Conclusionでは、Unified Volumetric FrameworkをFrostbiteの将来ゲームへ使う方向性を示す一方、次をFuture Workとして残す。

- Area Light solid angleに対するPhase Function integration。
- Reflection viewへの組み込み。
- Graph-based Material definition。
- GPU simulation / Streaming。
- Better Temporal Integration。

したがって「Frostbite Volumetricsがreflectionやdynamic volumeのhistory問題まで解決済み」と読むのは誤りである。

## 情報境界

- **Primary Source**: Google Drive登録`Frostbite PB and unified volumetrics.pptx`（Drive ID `1OkbS7E0wkly1drrra9afwBK1Zco8bT_k`）。PPTX本文とSpeaker Notesの抽出textを全体Sourceとして確認した。
- Drive connectorからbinary checksumは得られていないため、本稿では暗号学的hashを新規に断定しない。Evidence Workspaceの`sourceHash`はDrive source + reviewed text/notesを識別する運用markerとして扱う。
- 同名PDF版のV2 Knowledge Noteが別に存在する。本稿はPDF版を要約して複製するのではなく、PPTX Speaker Notesで補える設計理由、近似、Failure、Production上の例外を中心に構成した。
- 8×8 / 16×16、64 slices、約7 MB / 15 MB、PS4 GPU time、5% current blend、1k particle cost等は講演時点のSource条件。別GPU / resolution / engineへの保証値ではない。
- Fourier Opacity MapsはSource自身がsun向けspecial case / non-unifiedと説明する。Unifiedという名称を「全Volume処理が一つのAlgorithmへ統合された」と解釈しない。
- Moving Material / Moving LightのTemporal trail、Reflection view、Graph Material、GPU simulation等は未解決またはFuture Workとして扱う。
- Source内の外部論文・参考文献は講演の背景として扱い、本稿ではそれらを独立に検証して追加主張していない。
