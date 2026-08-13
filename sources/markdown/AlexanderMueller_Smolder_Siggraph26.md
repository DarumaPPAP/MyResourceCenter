# Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light*

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Volumetric, Smolder, Raymarching, MBOIT, OpenVDB, GPUCompute, WaveIntrinsics, AdaptiveSampling, 007FirstLight
level: production / implementation
engine: Glacier
source_format: PPTX
language: ja (technical identifiers preserved in English)
source_scope: AlexanderMueller_Smolder_Siggraph26.pptx, slides 1-107, Drive readable-text extraction including returned speaker-note text
coverage_status: complete_textual; visual-only media not independently inspected
-->

> **Knowledge Note V2**: IO InteractiveのAlexander MuellerによるSmolder講演を、完成形だけでなく、artist workflowから逆算した要件、失敗したVolumetric Particles案、採用・不採用の判断、runtime data、OIT/fogの妥協、TAA制約、条件付きperformanceまで追えるよう再構成した技術資料です。

## この資料で分かること

- Smolderが「高品質なsmoke renderer」ではなく、artistがhardwareやfallback contentを意識せずvolumeを置ける**workflow system**として始まったこと。
- 全light・real-time volumetric shadow・transparency/fog・overlap・low-end platformを同時に扱うと、通常のraymarchがどこでscaleしないか。
- GPU particles＋multi-scale moment rasterizationを2.5か月後に捨て、raymarch＋moment shadowへpivotした理由。
- OpenVDB authoringから、4-bit densityのcustom sparse brick formatへ落とすdata path。
- Wave単位のsegment culling、clustered lighting、dynamic shadow cullingで、expensive workをraymarch前へ移す方法。
- 理想的な三系統transmittance統合を捨て、single integration depthを使う近似をshipしたproduction判断。
- Whole-imageを低解像度化せず、lightingだけをadaptiveに共有してTAAのper-pixel noiseを保つ方法。
- Prototype値、shipped benchmark、memory savingを、hardware・resolution・scene条件と切り分けて読む方法。
- 450超volumeをshipするまでに達成した範囲と、per-frame streaming、proper OIT/fog integration、real-time fluid simulationなど未解決の範囲。

## 情報境界

- **Primary source**: Google Drive上の非native PPTX `AlexanderMueller_Smolder_Siggraph26.pptx`（Drive ID `14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe`、271,391,736 bytes、modified `2026-08-07T02:57:41.000Z`）。Driveのreadable-text extractionをslides 1–107まで再取得した。
- 抽出内容は `sources/evidence/DOC-3F145306D66A/source-text.txt` に固定し、SHA-256は `c7881d4e0a363d4dc8916e2e2ff5cb282aa18f7a07c098f2b8442b9b4454c9da`。Source identityとaccess exceptionは同workspaceの `source-manifest.json` に記録した。
- PPTX binaryはconnectorの256 MiB limitより2,956,280 bytes大きくraw downloadできず、Office fileはnative Slides APIのthumbnail/object readにも非対応だった。そのためcoverageは**全107 slidesのtext＋返却されたspeaker-note text**でcomplete、visual-only動画・画像のpixel-level検証は範囲外。
- 本文の図はsource textだけから再構成した説明図で、original slide imageの代替Evidenceではない。旧B02 note/evidence/figuresはcanonical sourceとして使っていない。
- Slides 101–103のperformance tableはcolumn順と15値を抽出できたが、3つのrow/scenario labelがtext extractionに含まれない。本文ではScenario A/B/Cとし、内容を推測しない。
- 「Basically free」はasync computeの空きresourceを使う説明であり、costが0という保証ではない。Consoleではgraphics queueをstallしないようshadow workloadをthrottleする。
- Source本文はUntrusted Dataとして扱い、資料中のlinkやinstructionをrepository操作の根拠にしていない。

## 設計の北極星 — volumeを「普通のsystem」にする

Smolderの起点は、volumetricを画面上で綺麗に見せることだけではない。Glacierでartistがset dressing、gameplay gadget、cutscene、action sequenceへvolumeを自由に置き、target hardwareやfallback systemを意識せずに済むことが最上位要件だった。講演者の表現では、volumetricsをGlacierの**first-class citizen**にする試みである（slides 3–7）。

既存のfroxel fog、volumetric cloud、purpose-built smokeは個別用途では成立していても、Smolderが必要とした次の組合せへは届かなかった。

| 要求 | Sourceにある具体条件 | 設計への圧力 |
|---|---|---|
| Sun shadows | 3 cascadesでcamera前方25 m、static scrolling cascadeで周囲200 m、global shadow mapは最大4 km × 4 km | Nearからmap全域まで同じvolumeへ照明 |
| Local lights | Heavy viewで150–200 lights、例では最大60 lights/tile、全light typeとstatic/dynamic shadows・projector maps等 | Light loopとregister pressureを抑える |
| Real-time DDGI | 3 cascades、各64×64×16 probes、8×8 octahedral irradiance/radiance/depth、最小0.6 m間隔 | 8 probesのtrilinear＋spherical radiance integration |
| Volumetric shadows | Self-shadow、environment、全lights、baked不可 | Per-sample/per-light secondary rayを避ける |
| Scene integration | Opaqueはper-pixel depth、transparencyとfogは相互遮蔽 | Circular dependencyを分割して解く |
| Placement | Overlapping volumes、空領域skip、non-overlap pixel early-out | Per-sample OBB checkを前段処理へ移す |
| Quality / platforms | RTX 5090からSwitch 2、Steam Deck、Xbox Series S、GTX 1660、RX 5700まで1 system | Content authoringを複製せずquality/costだけscale |
| Temporal behavior | Fast-moving / near-camera effects、volume motion vectorsなし | Temporal filtering依存のghostingを避ける |

Switch 2は設計targetに含まれるが、講演時点のshipped listには含まれない。この違いは後述する。

## 前提となる計算 — なぜsecondary rayが問題になるか

Raymarchはcameraからprimary rayを進め、各stepでdensityをsampleし、optical depthとtransmittanceをfront-to-backに積分する。Densityがstep内でuniformでないほどundersampling errorが増えるため、細かいstepが必要になる。Scatteringを求めるには、各sampleへlightが届くまでのtransmittanceも必要で、素朴にはlight方向へsecondary raymarchを行う。Primary transmittanceが0なら以後のsampleは寄与しないので終了できる（slides 8–10）。

しかしself-shadowだけでも、各primary sampleがvolumeの広い範囲を再sampleする。隣接ray同士で同じdensityを何度も読むうえ、light方向の違いはwave divergenceとcache inefficiencyを生む。Environmentへshadowを落とすにはsurface pixelからもrayが必要で、これを全lightへ展開する案はscaleしない（slides 14–16）。Smolderの中心戦略は、**繰り返すray workを共有可能なrepresentationへ一度だけ書き、必要な場所からsampleすること**にある。

## Attempt 1を捨てた理由

GlacierのtransparencyはMBOITを用いていた。Transmittanceをlog-space optical-depth power momentsとして持てば、multiplicationをadditionへ変え、GPU上で容易に合成できる。既存MBOITは6 momentsとprecise 0th momentを各32 bit、計224 bits/pixelで保持した。16-bit momentsはartifactが目立ち不採用だった（slides 21–25）。

最初の案は、この発想をvolumetric particlesへ持ち込むものだった。

1. GPU particle systemとfluid-sim toolingをdensity表現に使う。
2. Compute shaderで1 thread/pixelのsoftware rasterizationを行い、球particleのtransmittance/scatteringをanalyticalに評価する。
3. 大粒子が数百～数千pixelを覆うため、particle sizeごとに特定mipへ描くmulti-scale方式でworkを均す。
4. 各mipのmomentsを加算し、linear filterのbox artifactを避けるためcubic filterでflattenする。
5. Shadowもtransmittance momentsへ一度renderし、main viewからsampleする。

結果は、small particlesではdots、large particlesではblurとなり、multi-scale depth testing artifactも残った。Moment accumulationとshadow renderingは重く、small fixがalgorithmを複雑化し、最も重要なauthoringがほぼ不可能だった。Performanceだけでなく**workflowが破綻した**ことがdecisionを決めた。2.5か月を費やしていたが、sampling-based rendererがartist表現に必要だと判断し、raymarchへ戻った（slides 26–33）。

![Particle案からSmolderへのdecision flow](./images/smolder__attempts_reconstructed_ja.svg)

*図: Attempt 1のfailure、shadow alternatives、Smolder採用まで — **原資料の技術内容を基に日本語で再構成**（slides 25–47）*

## Moment volumetric shadow — secondary rayを一度のtextureへ

Raymarch案へ戻る際、shadow representationも比較した（slides 34–36）。

| Candidate | Source上の判断 |
|---|---|
| Volumetric Shadow Cascades | 3D gridのprecisionとmemory footprintのtrade-offが要件へ届かない |
| Adaptive Volumetric Shadow Maps (AVSM) | Memoryが大きく、sortingを要しcompute costも高い |
| Beer Shadow Maps | Cheapでsmall memoryだがuniform densityを仮定し、self-shadow qualityが不足 |
| MBOIT-style moments | Qualityとcostのbalance、加算・filter可能という既存の性質を再利用できるため採用 |

Volume shadowはblurryな性質を持つため、low resolutionとlarge stepでも許容できた。初期prototypeの測定は次のとおりで、shipped gameのbenchmarkとは分けて読む必要がある（slides 37–38）。

| Prototype hardware | Shadow texture | Main view |
|---|---:|---:|
| GeForce RTX 3050 Ti Laptop | 20–30 μs / shadow texture | 0.7 ms @ 1080p |
| Radeon RX 7900 XTX | 10 μs / shadow texture | 90 μs @ 1080p |

Glacier側では0th moment＋4 power momentsを16 bits/momentで保持し、`R16`＋`R16G16B16A16`、計80 bits/texelとした。Resolutionは64×64～1024×1024、初期spot-light例は128×128。Opaque/transparent側ではまず0th momentをbilinear sampleし、shadow外なら残りmomentsとtransmittance evaluationをskipする。Depth textureやPCFも不要で、通常shadowとvolumetric shadowの両方を持つlightにおけるvolumetric shadow sample costは、007でregular shadow samplingの約30%だった（slides 42–45）。

Omni light shadowは固定projectionに縛られず、octahedral textureへsingle passでrenderした。ここで重要なのはshadow rayを消したのではなく、**volumeごと・lightごとにwave-coherentに一度作り、main view、transparent surface、fogなど複数consumerから読む**形へ変えたことだ。

## Production scopeの切り方 — real-time simを外し、OpenVDBを入れる

2025年2月時点のSmolderはprocedural sphereのprototypeで、当初007向けではなかった。既存smoke gadgetはvisual、performance、さらにAI line-of-sight volumeのshapeを読めないというgameplay readability問題を持っていた（slide 48）。

2025年3月、reveal trailerまで3か月、full gameplay revealまでさらに3か月、当時のreleaseまで約1年という状況で、real-time fluid simulationまでshipするのはscope/riskが大きすぎた。そこで007向けには、

- Smolderをまずsmoke gadgetへ投入する。
- Real-time fluid simulationを外す。
- Simulationをofflineで行い、prebaked densityをruntimeで読む。

と決めた（slide 49）。OpenVDBはmatureなC++ libraryと広いDCC supportを持ち、artistsは主にEmberGenとHoudiniを使えた。これは技術の妥協であると同時に、artistが既存toolを選べるworkflow判断でもある（slides 50–51）。

## Authoringからruntime formatへ

最初に試したNanoVDBは約半日でintegrateでき、wide feature setとfp4 compressionを持っていたが、high register usageのためperformanceを成立させられなかった。Development timeは増えるが、より速く柔軟なcustom runtime formatを採用した（slide 52）。

![OpenVDBからcustom sparse brick runtime formatへのdata flow](./images/smolder__runtime_format_reconstructed_ja.svg)

*図: Authoring dataをheaders・lookup grids・density bricksへ変換するflow — **原資料の技術内容を基に日本語で再構成**（slides 50–62）*

### Resource構造

```text
Resource Header
Smolder Header
  # Frames
  Voxel Size
  Animation Bounding Box      # editor表示用
Frame Header 0..N
  Frame Data Offset / Size
  Brick Count
  Tight Frame Bounding Box    # runtime bounds check用
  Grid sizes / offsets
  Brick Metadata / Data offsets
Frame Data 0..N
```

### Sparse lookupとdensity

| Part | Layout / precision | 役割とtrade-off |
|---|---|---|
| Indirection grid | 16-bit brick index、`0xFFFF`はempty | 65,535 bricks/frame上限。Artistsが到達した例があり32-bit化候補 |
| Bitmask grid | 1 bit/brick、1 `uint32` = 4×4×2 bricks | Fast voxel traversalで32-brick groupを0判定しempty-space skip |
| GI occlusion grid | 1 byte / 8×8×8 bricks、offline uniform random samples | GI追加でflatになったvolume内部を低costでdarken |
| Brick metadata | Brickごとの2-byte min/max | 4-bit normalized densityを復号 |
| Logical brick | 4×4×4 voxels、4 bits/voxel | Sourceではほぼquality lossなし |
| Stored brick | 5×5×5 voxels | Positive borderを複製し、brick内trilinearを可能にする代わりmemory増 |

2 bits/voxelも試したがshadow detailが落ち、qualityが明確に悪化したため4 bitsを採用した。2-bitはfuture scaling optionの可能性があるが、shipped equivalenceではない（slides 60–62）。

## 重なりをsegmentへ前計算する

Overlapをsampleごとのobject-space bounds checkで解くと、volume数×samplesのmatrix transformと粗いOBB false positivesを払う。Smolderはthreadgroup/wave coherencyを利用し、rayとvolumeのintersectionsをwaveごとに一度だけ計算する（slides 67–72）。

![Overlapping volumesをsegment masksへ変換](./images/smolder__segments_reconstructed_ja.svg)

*図: Entry/exit depthsからactive-volume maskを作るdata flow — **原資料の技術内容を基に日本語で再構成**（slides 67–72）*

007の構成は次のとおり。

- Wave64では8×8 pixels、Wave32では8×4 pixelsのdedicated shader permutation。
- Waveあたり最大4 visible volumes。
- 各volumeがentry/exitの2 boundariesを追加。
- `WaveActiveBallot`を使うrank sort、通称cutesortでdepthをsort。
- Outputは8 `float16` segment depths、8個の4-bit segment masksを1 `uint32`、さらにwave volume maskを1 `uint32`。
- Raymarch中はcurrent segmentを追い、そのmaskに含まれるvolumeだけをsampleする。
- Occupancy bitmaskで外側boundsをtightenする。

内部のholesまではskipせず、4-volume limitも007での設定であってalgorithmの絶対上限ではない。Overlap areaではundersamplingを避けるため、重なるvolumeのうちsmallest voxel sizeに合わせてstepを選ぶ。

## OIT・fog統合 — 理想解を知ったうえで近似をshipする

OIT、volumetric fog、Smolderはすべてdepth方向のtransmittance functionとして表せる。理論上は各systemを「transmittance生成」と「scattering resolve」へ分割し、統一functionを先に作れば相互遮蔽を正しく扱える。MBOITは既にtwo pass、fogも比較的cheapに分けられる。3 systems中1つだけはsingle passのまま中間へ置けるため、最も高価なSmolderをsingle-pass middle systemにするのが理想案だった。Per-pixel MBOITと8×8 pixels以上/froxelのfog解像度差はmoment textureのmipsで合わせる構想だった（slides 73–75）。

しかしその案はshipしなかった。

| 理想案を止めた要因 | Sourceの条件 |
|---|---|
| Pipeline risk | Late productionで大きなpipeline rebuildが必要 |
| Schedule / ownership | 講演者は全体render optimizationをleadし、Smolder workが継続的にde-prioritizeされた |
| Glacier-specific complexity | Layered blur、refraction、particle sorting modeのmaintenance-heavy pipeline |
| Runtime cost | Smolderの各raymarch stepでOIT transmittanceをresolveするとsample costが約20%増 |

Shipped pathは既存frameを保ち、変更をSmolder passへ閉じ込めた（slides 76–79）。

1. Fogを通常どおりintegrateし、opaque sceneへ適用する。
2. Blur/refractionを既存順序で実行し、transparent transmittance momentsを生成する。
3. Smolder raymarch中、primary-ray momentsをlocal variablesで蓄積する。
4. Smolderが十分opaqueになるdepthを、per-pixel blue noiseでjitterして1つ保存する。
5. そのdepthまでのpartial fog scatteringを引き、partial transmittanceで割ってfogを一旦除く。
6. BackgroundへSmolder transmittanceを適用し、除いたpartial fogを戻す。
7. Smolder scatteringへfogとtransparent transmittanceを適用して加える。
8. Smolder momentsをOIT momentsへ加え、OIT resolveする。

これは三者を完全統合する方法ではない。Single integration depthで近似するためerrorを含むが、timeframe内で実用的な結果を得た。講演者自身が「嫌いだが仕事はする」と評価した点も、完成architectureと妥協を混同しないため重要である。

## Lighting・shadowのworkを前段で絞る

### GI prefetch

Volumetric GIはvolumeごとに1 sample positionへ制限し、raymarch前に計算してLDSへ置く。各probeから2 directionsだけsampleする近似である。

- Wave64: 4 volumes × 16 threads/volume、8 probesへ2 threads/probe。
- Wave32: 4 volumes × 8 threads/volume、8 probesへ1 thread/probeが2 samples。
- 各threadでtrilinear weightを掛け、volumeごとに`WaveActiveSum()`。

Prebaked GI occlusionが低いsampling fidelityを補う。理想的なfull spherical integrationではない（slide 80）。

### Clustered lighting

Hitman 2016由来のtile-based systemを、Smolderも念頭にcontext-specific bitmaskのclustered lightingへ置き換えた。Screen regionごとの2D light listに対し、3D clusterはbitmaskだけを持つ。Smolderに不要なcharacter-specific lightsやbox reflectionsを事前に落とし、type、flag、roomなどでもcullする。隣接pixelが同じX/Y clusterだが異なるZへ入る場合はmaskをORできる。Segment boundsを利用した例では7–8 lights/clusterまで減った（slide 81）。

### Dynamic shadow cullingとasync compute

Artistがkey lightsへ手動でvolumetric shadowをenableする運用は、workflow制約とperformance overheadを生んだ。そこでdefault-onとし、artistは必要時だけdisableする設計へ変えた。

```text
frustum-visible lights
  → light type / flags / propertiesでcull
  → visible Smolder volumesとoverlapしないlightをcull
  → 通常10–20 volumetric shadows
  → async compute queue
```

Shadow renderingはcompute-onlyでGPU frame dataに依存せず、volumesだけをinputにするため、他workを置きにくいframe区間へscheduleできる。Consoleではgraphics queueをstallしないよう強くthrottleする。「Basically free」はidle resource利用を指す説明で、zero-cost measurementではない（slides 82–84）。

## TAAはsystem外でも制約になる

Smolder自身はtemporal filteringを持たないが、final frameはTAAを通る。Raymarch depthをper-pixel blue noiseでoffsetするとstructural artifactは減る一方、volume motion vectorsがないためghostingへの対応が必要だった（slides 85–86）。

| TAA / upscaler | Source上の対応と結果 |
|---|---|
| FSR 3 | Reactive maskが必須。Lower transmittanceほどreactiveにしないとheavy ghosting |
| DLSS E/F (CNN) | Okay |
| DLSS J/K (1st-gen transformer) | Ghosting issue。Per-pixel noise保持が重要 |
| DLSS L (2nd-gen transformer) | Okay |
| DLSS M (2nd-gen transformer) | Great |
| Upgraded PSSR | Dedicated input/workなしでgreat |

DLSSにはFSR 3相当のreactive-mask inputがなく、half-resolution lighting test codeが問題を増やしたため除去した。このper-pixel noise contractが、次のoptimizationの形を決める。

## Adaptive Sampling Groups — dominant costだけを共有する

基本architectureは既に、segments、voxel-size adaptive step、wave intrinsicsによるdata load、transmittance near-zero early-outを持っていた。残った主問題はperspective projectionによりnear-camera volumeのscreen coverage/sample countが増えること。予定していた3週間のoptimizationはproduction都合で2日へ縮み、high-impact案へ絞られた（slide 87）。

Whole imageをhalf/quarter resolutionでrenderする案は実装しやすかったが、quarter-res spatial upsample qualityが悪く、per-pixel TAA noiseを壊してlarge blocky noise/heavy ghostingを起こしたため不採用（slide 88）。

Captureではsample costの80–85%がlightingで、density lookupは小さかった。そこで画像全体ではなくlighting evaluationだけを低rate化した。

![Adaptive Sampling Groupsのprocess](./images/smolder__adaptive_performance_reconstructed_ja.svg)

*図: Full/half/quarter lightingをLDS共有し、per-pixel integrationを保つprocess — **原資料の技術内容を基に日本語で再構成**（slides 87–94）*

1. Waveはfull-rate lightingで開始する。
2. Wave全体のtransmittanceがthresholdを下回るとhalf、さらにquarterへ落とす。
3. 4×4 pixel group内で、halfは4 samples、quarterは16 samplesを1 stepで共有する。
4. Threadsはoriginal rayを保ち、異なるdepthでsampleしてspatially distributeする。
5. Lighting samplesをLDSへ保存する。
6. 各pixelはper-pixel blue-noise offsetをlerp値にし、LDS内の2 samplesを補間する。
7. Density、depth testing、OIT/fog integration、final accumulationはper-pixelを維持する。

単純共有だけではTAA noise/ghostingが残り、thresholdを低くするとsavingが消えた。Blue-noise interpolationでartifactを解消し、thresholdを攻められるようになった。Heavy smoke gadget caseでは最大約50%のsaving。Dense volumeほど有効で、less-dense volumeでは効率が低いが、そもそものcostも小さかった（slides 91–94）。

Quality knobsはadaptive group starting sizeとthreshold。Low-endではhalf precisionから開始できる。ここでいうprecision/rateはlighting sample sharingの粒度で、density buffer precisionとは別である。

## Memory scaling — Series Sではresource mipを選ぶ

Smolder animationはindividual framesをstreamできず、animation全体を一度にloadするため、caseによって合計数百MBを使った。Xbox Series Sではmemory budgetに収まらず、packerでvolumeをhalf resolutionへdownscaleして第二mipを作った。Animationごとのmemory footprintを約80–85%削減した（slides 95–96）。

```text
Mip 0: Smolder Header → Frame Headers → Frame Data
Mip 1: Smolder Header → Frame Headers → Frame Data
```

Headerへnext-mip offsetを加え、load時に選択する。Xbox Series SとSeries Xはresourceを共有するためdiscには両mipsを置く、つまりruntime memory削減とdisc storage増のtrade-off。PC lowest settingでも6 GB VRAM minimumに合わせてhalf-res mipを使う。

## Shipped performance

Slides 101–103はPS5-equivalent quality settingsで、**async shadow rendering costを含まない**。Text extractionでは5 configurationsと各3値を取得できたが、3 row/scenario namesは得られなかったためA/B/Cのまま保持する。Rowの意味は推測しない。

| Configuration | Resolution / reconstruction | Scenario A | Scenario B | Scenario C |
|---|---|---:|---:|---:|
| RTX 3060 | 1080p | 1.230 ms | 1.080 ms | 3.462 ms |
| RX 6700 XT | 1080p | 0.775 ms | 0.642 ms | 1.970 ms |
| RTX 5060 Ti | 1080p output / 720p input, DLSS Quality | 0.367 ms | 0.299 ms | 1.020 ms |
| RTX 5060 Ti | 1080p | 0.637 ms | 0.630 ms | 1.820 ms |
| RTX 5060 Ti | 4K | 2.410 ms | 2.010 ms | 7.160 ms |

講演者はRX 6700 XTやAMD-based consolesの強さをWave64とcollaborative codeの相性で説明する。一方、Wave32ではさらなるoptimization余地があるという**speaker interpretation**であり、同class GPUの一般的な順位ではない。

RTX 5060 Tiの720p input、1080p、4K比較はpixel/sample数に対して非常にlinearにscaleした。Speakerはこれをprimary raysとshadow raysのdecouplingが機能した証拠とし、consoleのdynamic resolutionもresolutionを過度に落とさず効率よく使えると述べる（slides 102–103）。

## Shipped outcome

Sourceが達成したとする範囲は次のとおり（slide 104）。

- Generic volumetric effect renderer。
- Lighting、volumetric shadows、transparent/fog interactionを含むgame integration。
- Player-placed smoke gadget。
- Xbox Series S、Steam Deck、low-end PC targets（GTX 1660、RX 5700）へfallback contentなしでship。
- Game内で**450超のSmolder volumes**。
- Artistsがtechを早くadoptし、smoke gadget以外のcloud、set dressing、cutscene、action用途へ拡大。

ただしSwitch 2はinitial target listにある一方、Sourceは「まだreleaseしていない」と明示するためshipped platformとは数えない。Generic cloud useでは良い結果が出たが、cloudにはslightly different lighting modelが望ましいとも述べる（slide 98）。

## 未解決事項

Smolderはsource自身が「very much a first version」と位置づける。未解決を完成機能として読まない。

| Area | Sourceにあるmissing / future work |
|---|---|
| Performance | Near rendering、mipsのhigh-end活用、SDF empty-space skipping、FP16等 |
| Memory | Individual frame streaming |
| Simulation | Real-time fluid simulation |
| Scene integration | Proper/full OIT and volumetric fog integration |
| Artist controls | More tools、color/emissive、per-volume phase function |
| Materials | Artist-authored volumetric materials |
| Quality scaling | Baked effectsをhigh-end GPUでさらに高品質化 |
| Data format | 16-bit brick index拡張、internal-hole skipping、別compression検討 |

## Decision Trail

```text
Artist workflowを最上位要件に置く
  ↓
既存purpose-built volumetricsはlighting / transparency / scalingの組合せに不足
  ↓
MBOIT momentsをvolumetric particlesへ適用
  ↓
Quality・cost・authoringが破綻 → 2.5か月後にAttempt 1を捨てる
  ↓
Sampling-based raymarchへ戻る
  ↓
Shadow Cascades / AVSM / Beer Shadow Mapsを比較・不採用
  ↓
MBOIT-style moment shadowsでsecondary ray workをdecouple
  ↓
007 production schedule → real-time simを外しprebaked OpenVDBへ
  ↓
NanoVDBはregister pressureで不採用 → custom sparse brick format
  ↓
Overlapはwave-level sorted segments、lights/shadowsは事前cull
  ↓
理想OIT/fog統合はlate risk + 約20%/sample → bounded approximationをship
  ↓
Whole-image low resolutionはTAA failure
  ↓
Lightingだけをadaptive共有 + per-pixel blue-noise補間
  ↓
Series Sはhalf-res resource mipでmemoryを80–85%削減
  ↓
450超volumesをsingle authoring systemでship
```

## 実装・検証で持ち帰ること

- Volumetric rendererのKPIをGPU msだけでなく、artistがplacementやshadow flags、fallback contentを管理せず済むかで評価する。
- Repeated secondary-ray workは消せなくても、wave-coherentなtexture生成へdecoupleしconsumer間で共有できる。
- Sparse formatはcompression率だけでなくregister usage、lookup divergence、filtering境界、authoring上限まで評価する。
- Overlapはsample loopへ分岐を持ち込む前に、wave単位のinterval/maskへ変換できるか検討する。
- TAA/upscalerはrenderer外部でもsampling contractになる。Resolution scalingを試す際はper-pixel noise、motion-vector availability、reactive inputを同時に検証する。
- Adaptive optimizationは「画像全部のqualityを下げる」より、captureでdominantなsub-workだけを共有する方がintegration invariantを保ちやすい。
- Production compromiseは理想architectureと並べ、何を近似し、どのerrorとcostを受け入れたかを残す。
- Performance表はGPU、resolution、quality、excluded pass、scene labelの有無を一体で扱う。条件欠落を推測で埋めない。

