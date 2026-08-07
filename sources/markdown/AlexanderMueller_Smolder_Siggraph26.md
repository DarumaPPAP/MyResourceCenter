# Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light*

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Volumetric, Smolder, MBOIT, AdaptiveSampling, OpenVDB, GPUCompute, 007FirstLight
level: production / implementation
engine: Glacier
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- 失敗したvolumetric particle案からSmolderへ切り替えた設計判断
- MBOIT-style momentsをvolumetric shadowへ利用する方法
- OpenVDB由来のsparse brick runtime formatとadaptive lighting sample sharing
- low-end PC / Steam Deck / Series Sまで同一authoringでscaleさせる方法

## 実装・設計へ持ち帰るポイント
- ボリュームは「raymarch回数」よりlighting sampleが支配的なら、density精度を維持したままlightingだけ共有できる
- shadow rayをmain rayから分離し、async computeで空きGPU時間へ逃がす設計は有効
- artist workflowを最上位要件に置き、fallback用content二重authoringを避ける

## 読むときの注意点
- TAAとの相性が強く、per-pixel noise patternを壊す最適化はghostingを悪化させる
- Moment shadowは高品質だがstorage/bandwidthが必要。resolution/cullingが前提
- volume animation streamingが弱いとSeries S級ではmemory pressureが顕在化する

## 検索キーワード

`Volumetric`, `Smolder`, `MBOIT`, `AdaptiveSampling`, `OpenVDB`, `GPUCompute`, `007FirstLight`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


- **原資料**: `AlexanderMueller_Smolder_Siggraph26.pptx`
- **講演者**: Alexander Mueller / Senior Render Programmer / IO Interactive
- **Engine**: Glacier
- **対象**: *007 First Light*
- **主題**: Gameplay VFXとして自由に配置でき、low-endまでfallbackなしでscaleするgeneric volumetric effect renderer

> `Smolder`, `MBOIT`, `DDGI`, `Wave64`, `OpenVDB`, `NanoVDB`, shader/API名などは原語を維持しています。

## 1. Smolderの目標

IO Interactiveが目指したのは、Volumetric Effectを特殊機能ではなく**Glacierのfirst-class citizen**にすること。

Artist側の理想:

- dynamic gameplay VFXへvolumetricsを自由に使える
- set dressing / gadget / cutscene / action sequenceに同じsystemを使える
- volume配置時にrendering limitationを意識しなくてよい
- high-endとlow-endでcontentを二重authoringしない
- platformごとのfallbackを作らない

Target hardwareはかなり広い。

- RTX 5090級 high-end
- Xbox Series S
- Steam Deck
- GTX 1660
- RX 5700
- Switch 2も想定

またfast-moving effectやcamera近傍でghostingしやすいため、Smolder自身はtemporal accumulationへ依存しない方針を取った。

## 2. 必要だったLighting Integration

### Sun

007 First Lightのsun shadow:

- Cascaded Shadow Maps: 3 cascades / camera前方約25 m
- Scrolling Cascade: 約200 m、static shadowのみ
- Global Shadow Map: map全域、最大4 km × 4 km級

### Local Lights

heavy viewでは:

- 150〜200 lights visible
- 旧tile-based cullingでは最大60 lights/tile程度
- spot / omni / projector / static / dynamic shadow / penumbra color等をすべて扱う

### Global Illumination

DDGI-style real-time probes:

- Irradiance / Radiance / Depth
- 8×8 octahedral textures
- 3 cascade levels
- 64×64×16 probes
- spacing: 0.6 m / 1.2 m / 2.4 m+

Surfaceならnormal方向のirradianceを読むだけで済むが、volumeではincoming radianceをsphere上でintegrateする必要がある。

## 3. Volumetric Shadowの問題

通常のraymarchでsampleごとにsecondary shadow rayを飛ばすと:

- costがsample数×light数へ増える
- wave divergenceが増える
- cache localityが悪い
- 隣pixel/ray間で同じvolumeを何度もsampleする

Environment上へvolume shadowを落とす場合もper-pixel shadow rayが必要になる。

これを全lightで実行するのは現実的ではない。

## 4. Transparency / FogとのCircular Dependency

Opaqueはscene depthでraymarchを止めればよい。

しかしTransparencyでは:

- volumeがtransparent surfaceをocclude
- transparent surfaceもvolumeをocclude

するため、raster pipelineではcircular dependencyになる。

さらにVolumetric Fogも加わる。

GlacierはMoment-Based Order-Independent Transparency (MBOIT)を使っていたため、このtransmittance representationをSmolder integrationへ活用する。

## 5. MBOIT

MBOITはoptical depthのpower momentsからtransmittance functionを近似する。

Glacier側では:

- 6 power moments
- precise 0th moment
- 32 bit/moment
- 合計 **224 bits/pixel**

Log-spaceなのでmoment blendを加算として扱え、differentiableでfilterしやすい一方、memory/bandwidthは重い。

![Volumetric ParticlesからSmolderへの設計転換](./images/smolder__attempts_reconstructed_ja.svg)

*図: Volumetric ParticlesからSmolderへの設計転換 — **原資料の記載内容・数値を基に再構成***

## 6. Attempt 1 — Volumetric Particles

最初はGPU Particle Systemをbaseにした。

期待した利点:

- existing tooling
- fluid simulation integration
- collision等既存機能

Software rasterizerでparticle sphereを解析的にintegrateし、transmittance momentsを生成。

大きいparticleが大量pixelを覆うため、particle sizeによってmipを変えるmulti-scale renderingも試した。

問題:

- small particle → dotted look
- large particle → blurry
- multi-scale depth artifact
- cubic filterが必要
- moment accumulationが高価
- volumetric shadowも高価
- authoringが非常に難しい
- system complexityが増え続ける

特に**workflowが悪い**ことが決定打となり、この案を破棄した。

## 7. Attempt 2 — Smolder

再設計ではsampling-based Raymarchingへ戻った。

Volumetric Shadow候補:

- Frostbite-style Volumetric Shadow Cascades
- Adaptive Volumetric Shadow Maps
- Beer Shadow Maps
- MBOIT-style moment shadow

Beer Shadow Mapは安いがuniform density assumptionでself-shadow qualityが不足。

最終的に**Moment Shadow**を採用。

Shadowは元々blurryなため、low resolution + large stepでもqualityが保ちやすい。

### Early prototype performance

3050 Ti Laptop:

- shadow texture: **20〜30 µs**
- main view 1080p: **約0.7 ms**

7900 XTX:

- shadow texture: **約10 µs**
- main view 1080p: **約90 µs**

Attempt 1よりvisual/perf scalingとも大幅に改善した。

## 8. Moment Shadow Format

Spot Light等のvolumetric shadow:

- 0th Moment + 4 Power Moments
- 16 bit / moment
- `R16` + `RGBA16`
- **80 bits/texel**
- 64×64〜1024×1024

### Sampling Cost

2-step lookup:

1. 0th momentだけ先にsample
2. shadow外ならearly out
3. 必要なときだけremaining momentsをsample

Momentはdifferentiableでsingle bilinear lookupが使え、PCF不要。

007ではregular shadow sample costの**約30%**でvolumetric shadowをsampleできた。

## 9. Omni Light Shadow

Raymarched shadowは固定projectionへ縛られないため、omni lightをoctahedral textureへ**single pass**で書ける。

Rasterized cube shadowと比べてsystemを単純化できる。

## 10. Smoke GadgetからProduction投入

当初Smolderは007用ではなかったが、既存Smoke Gadgetに:

- visual issue
- performance issue
- gameplay readability issue

があり、Smolder採用へ発展。

Full realtime fluid simulationはriskが高すぎたため、007版ではscopeを絞り**prebaked volumetric simulation**を使う方針にした。

## 11. OpenVDB → Custom Runtime Format

Artist authoringはOpenVDBを採用。

- Houdini
- EmberGen
- その他DCC

との互換性が高い。

GPU runtime候補NanoVDBも試した。

- integrationは簡単
- sparse
- fp4 compressionあり

しかしregister pressureが高く、狙ったperformanceに届かなかったためcustom formatへ移行。

![Custom Sparse Brick Runtime Format](./images/smolder__runtime_format_reconstructed_ja.svg)

*図: Custom Sparse Brick Runtime Format — **原資料の記載内容・数値を基に再構成***

## 12. Custom Sparse Brick Format

Resource構造:

```text
Resource Header
Smolder Header
Frame Header 0..N
Frame Data 0..N
```

### Smolder Header

- frame count
- voxel size
- animation bounding box

### Frame Header

- frame data offset/size
- brick count
- tight frame bounds
- bitmask grid offset/size
- indirection grid offset/size
- GI occlusion grid
- brick metadata
- brick data

### Indirection Grid

- 16-bit brick index
- `0xFFFF` = empty
- 最大65535 bricks/frame

一部artist contentでは上限へ到達したため、将来的に32-bit化候補。

## 13. Empty Space Skipping

Brickはlogical 4×4×4 voxel。

別途1 bit/brick occupancy bitmaskを持つ。

- `uint32` 1個 = 4×4×2 bricks
- Amanatides & Wooのvoxel traversal
- groupが0なら一括skip

Indirection gridを逐次読むよりcullingが速い。

## 14. GI Occlusion Grid

Volume内部がGIでflatになりすぎるため、非常にlow-resなprebaked occlusionを追加。

- **1 byte / 8×8×8 bricks**
- offline uniform random raysで生成

Cheapだが内部のdarkeningを戻すのに有効だった。

## 15. Density Compression

各brickごとにmin/maxを保存し、voxelを量子化。

Shipping:

- **4 bit / voxel**
- quality lossほぼなし

2 bitも試したがshadow/detailが失われた。

Trilinear filteringをbrick内部だけで行えるよう、4×4×4 logical brickにpositive-side borderを複製し、実dataは**5×5×5**を持つ。

Memoryは増えるがruntime sampleを単純化できる。

## 16. Overlapping Volumes

Smolderはwave単位でray segmentをprecomputeする。

- Wave32: 8×4 pixels
- Wave64: 8×8 pixels
- wave sizeごとにdedicated shader permutation
- 007では最大4 overlapping volumes / wave

各volumeはentry/exitの2 segment boundsを追加。

Store:

- segment bitmasks
- 8 × FP16 depth
- wave volume bitmask

Occupancy情報でsegment boundsをtightenするため、raymarch中のper-sample OBB testを避けられる。

### Cutesort

Intersection distanceのsortには`WaveActiveBallot`ベースのrank sort、通称**cutesort**を利用。

Wave全体でsmall fixed setをsortするのに適している。

## 17. OIT / Volumetric Fog Integration

理論上は:

1. OIT transmittanceを生成
2. Fog transmittanceを生成
3. Smolder transmittanceを生成
4. unified functionを使って各systemをresolve

すれば完全統合できる。

しかしSmolderを2-pass化するとRaymarchを二重実行するため高価。

さらにlate-productionでpipeline rebuildはriskが大きく、moment transmittanceを各raymarch stepで評価するとsample costが**約20%増加**した。

### Shipping版のpragmatic integration

既存frame順序を大きく変えず:

1. Volumetric Fog integration
2. Fogをopaque sceneへapply
3. Blur / Refraction
4. OIT moment generation
5. Smolder raymarch
6. Smolder momentsをlocalにaccumulate
7. blue-noiseでjitterしたintegration depthを記録
8. そのdepthまでのfogを一度remove
9. Smolder transmittanceをbackgroundへapply
10. partial fogを戻す
11. Fog + Transparent transmittanceをSmolder scatteringへapply
12. Smolder momentsをOIT momentsへadd
13. OIT resolve

数学的に完全ではないが、production timeline上のtradeoffとして十分なqualityを得た。

## 18. Global Illumination Sampling

GIはRaymarch loop前にprefetchしてLDSへ保存。

1 waveにつき最大4 visible volumes。

Wave64:

- 16 threads/volume
- 8 probes
- 2 threads/probe
- 2 directions sampled

Wave32:

- 8 threads/volume
- 1 thread/probe
- 2 directions/thread

各threadでtrilinear weightを掛け、`WaveActiveSum`でvolumeごとに集約する。

## 19. Clustered Lightingへ移行

Production optimizationの一環で旧tile-based cullingをClustered Lightingへ更新。

Smolder向けにcontext-specific bitmaskを持つ。

- character-only lights等を事前排除
- cluster Zがthread間で異なる場合はbitmaskをOR
- segment boundsから不要clusterをskip

例ではvolume周辺に最終的に約7〜8 lights/clusterまで減らせた。

## 20. Volumetric Shadow Culling

最終目標は**全lightがSmolder shadow対応**し、artistが必要なものだけONにする設計をやめること。

Culling:

1. frustum-visible lights
2. type/flag等でfilter
3. visible Smolder volumeとoverlapしないlightを除外

通常areaではvolumetric shadowが必要なlightを**約10〜20**まで減らせた。

これでvolumeをrandomな場所へ置いてもlighting/shadow/transparencyが自動で機能するworkflowを実現した。

## 21. Async Compute Shadow

Volumetric Shadow renderingは完全Compute Shader。

- frame data dependencyが少ない
- graphics queueが使えないframe gapへ投入可能
- consoleではgraphics queueをstallしないようthrottle

そのためshadow workloadは多くの場合idle GPU resourceを使え、実質的にかなりcheapになる。

## 22. TAA / Upscaler Integration

Smolder内部ではtemporal accumulationを行わないが、frame全体のTAA/upscalerは使う。

Raymarch sample depthをper-pixel Blue Noiseでjitterし、banding/structure artifactをnoise化する。

### FSR 3

- Reactive Mask必須
- transmittanceが低いほどreactiveを強く

### DLSS

- CNN preset E/F: 良好
- early Transformer J/K: ghostingに苦戦
- 2nd-gen L: 良好
- M: 非常に良好
- per-pixel noiseを保つことが重要

### upgraded PSSR

- dedicated workなしでも良好

## 23. Core Performance Optimization

元々のarchitectureで:

- high wave coherency
- segmentでsample range最小化
- voxel sizeに応じたadaptive step
- overlapping volumeではsmallest stepを選ぶ
- Wave Intrinsicでdata load vectorize
- transmittanceがほぼ0ならearly out

を実施。

残った大きな問題は、perspectiveによりcamera近傍でsample densityが急増すること。

## 24. Full/Half/Quarter Resolution Renderingは失敗

単純なhalf/quarter-res renderingを試したが:

- spatial upscale quality不足
- per-pixel Blue Noiseが失われる
- block noise
- TAA ghosting

が大きく不採用。

![Adaptive Sampling Groups / platform scaling](./images/smolder__adaptive_performance_reconstructed_ja.svg)

*図: Adaptive Sampling Groups / platform scaling — **原資料の記載内容・数値を基に再構成***

## 25. Adaptive Sampling Groups

Capture上、sample costの**80〜85%がlighting**だった。

そこでdensity/depth integration自体はper-pixelのまま、lightingだけgroup shareする。

Wave内で:

- Full rate
- Half rate
- Quarter rate

を切り替える。

transmittanceが一定以下になったら、volume内部の精度要求が低いと判断してsampling rateを下げる。

Group sampleをLDSへ保存しper-pixel raymarchへ再利用する。

## 26. Blue-noise InterpolationでAdaptive Samplingを成立させる

単純shareではTAAがblock artifactを拾った。

そこでgroup内の2 samplesを**per-pixel Blue Noise offsetでinterpolate**。

これにより:

- per-pixel noise characteristicを維持
- aggressive thresholdが可能
- dense Smoke Gadgetで最大**約50% performance saving**

Quality scaling parameterとして:

- starting group size
- adaptive threshold

を持てる。

## 27. Series S向けMemory Optimization

Smolder animationはframe単位streaming未対応で、sceneによって数百MB使用することがあった。

Series S対策としてresource bakerでhalf-resolution mipを生成。

- memory footprintを**約80〜85%削減**
- runtime code変更ほぼなし
- Series X/Sは同じdisc resourceに両mipを保持しload時に選択
- PC 6 GB VRAM minimum settingでもlow mipを利用

## 28. Performance Numbers

資料のPS5-equivalent quality settingsで示された代表値。Shadow async costは含まない。

| GPU / Resolution | Case A | Case B | Case C |
|---|---:|---:|---:|
| RTX 3060 / 1080p | 1.230 ms | 1.080 ms | 3.462 ms |
| RX 6700 XT / 1080p | 0.775 ms | 0.642 ms | 1.970 ms |
| RTX 5060 Ti / 1080p input 720p DLSS Quality | 0.367 ms | 0.299 ms | 1.020 ms |
| RTX 5060 Ti / 1080p | 0.637 ms | 0.630 ms | 1.820 ms |
| RTX 5060 Ti / 4K | 2.410 ms | 2.010 ms | 7.160 ms |

資料では各rowに複数scene/caseが並んでおり、ここではその数値をそのまま保持している。

### Wave64

AMD GPU / AMD-based consolesはSmolderで比較的良いperformanceを示す。

理由はSmolderがwave collaborationを多用し、Wave64で効率よくwork sharingできるため。

### Resolution scaling

5060 Tiの1080p/4K比較ではsample/pixel数にほぼlinearにscalingする。

Primary rayとshadow rayをdecoupleした設計が効いており、Dynamic Resolution Scalingとの相性が良い。

## 29. Shipping Result

007 First Lightでは:

- generic volumetric effect rendererとしてshipping
- Xbox Series S
- Steam Deck
- GTX 1660 / RX 5700 low-end PC

でも同一systemを使用。

ゲーム内には**450以上のSmolder volumes**が配置された。

もともとはSmoke Gadget専用候補だった技術が、cloud/set dressing/action/cutsceneなどへ急速に広がった。

## 30. 今後の課題

- near-camera performance
- mip利用拡張
- SDF based empty space skipping
- FP16活用
- individual frame streaming
- high-end向けquality scaling
- realtime fluid simulation
- OIT / Fogとの完全統合
- color / emissive
- per-volume phase function
- artist-authored volumetric material

## 31. まとめ

Smolderの本質は、単なる高速Raymarcherではなく**authoring workflowを最上位要件に置いたrender architecture**である。

成功要因:

1. Artistがvolumeを置くだけでLighting/Shadow/Transparencyへ統合
2. expensive secondary shadow rayをMoment Shadowへdecouple
3. sparse brick + occupancy bitmaskでempty spaceをskip
4. wave単位のsegment cullingでoverlap判定をsample loop外へ出す
5. Clustered Lighting / dynamic shadow culling
6. Async Computeでshadow workloadを隠す
7. per-pixel integrationは維持し、lightingだけadaptive group share
8. Blue Noiseを使ってTAAとperformance optimizationを両立
9. low-endも同一content/systemでshipping

特にゲーム開発上重要なのは、**性能だけでなく「artistが制約を意識しないこと」をsystem successの指標にした点**である。

## References mentioned in the talk

- Wronski — Volumetric Fog
- Hillaire — Frostbite Unified Volumetrics / Beer Shadow Maps
- Schneider — Nubis series
- Bauer — Red Dead Redemption 2 Atmosphere
- Salvi — Adaptive Volumetric Shadow Maps / Pixel Synchronization
- Muenstermann et al. — Moment-Based Order-Independent Transparency
- Majercik et al. — DDGI
- Amanatides & Woo — Fast Voxel Traversal
- Malan — BCn compression tricks

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
