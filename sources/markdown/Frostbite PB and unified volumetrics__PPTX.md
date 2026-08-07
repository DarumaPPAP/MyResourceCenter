# Physically-Based & Unified Volumetric Rendering in Frostbite

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Volumetric, Froxel, VBuffer, Frostbite, ParticipatingMedia, PhysicallyBased
level: foundation / implementation
engine: Frostbite
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- participating mediaの物理量からFroxel/V-Bufferまでを一続きで理解できる
- volumetric fog、cloud、local volumeを統一的に扱う思想
- frustum-aligned volumeがbandwidthとsamplingに与える利点

## 実装・設計へ持ち帰るポイント
- まずextinction/scattering/transmittanceの定義をshader側で一貫させる
- screen-space depth distributionに合わせたFroxel配置でsample効率を上げる
- lighting injectionとintegrationを分離すると拡張しやすい

## 読むときの注意点
- temporal reprojectionはghosting対策込みで設計する
- 透明物との合成順・depth discontinuity・MSAAとの整合を別途検証する

## 検索キーワード

`Volumetric`, `Froxel`, `VBuffer`, `Frostbite`, `ParticipatingMedia`, `PhysicallyBased`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `Frostbite PB and unified volumetrics.pptx`
- **別source**: 同名PDFも`Sources/pdf`に存在するため、このPPTX由来版は`__PPTX`を付けて区別
- **Engine**: Frostbite
- **主題**: Participating Media、Fog、Smoke、Volumetric Lightingを統一的なFroxel pipelineへまとめる

> 同名PDF版も別Markdownとして保存しています。本稿はPPTX由来の情報を、日本語の技術ノートとして再構成したものです。

## 1. 背景

従来のreal-time volumetric renderingは用途ごとに別systemになりやすい。

- Height Fog
- Light Shafts
- Volumetric Particles
- Local Fog
- Atmospheric scattering

Frostbiteではこれらを**physically-based participating media framework**へ統合し、lighting pipelineとの整合を取ることを目標とした。

重要な狙い:

- heterogeneous media
- local volumes
- multiple lights
- sun / sky
- transparencyとの統合
- volumetric shadow
- production-friendly authoring
- console budget内のperformance

## 2. Participating Mediaの基本量

Volumeは主に以下で表現する。

- absorption coefficient
- scattering coefficient
- emission
- phase function / anisotropy `g`

Extinction:

```text
σ_t = σ_a + σ_s
```

TransmittanceはBeer-Lambert則で減衰する。

```text
T(x) = exp(-σ_t x)
```

Volume renderingではcamera rayに沿って:

- extinction
- in-scattering
- emission

をintegrationする。

![Froxel / clip-space volume の概念図（同一講演PDF page 12）](./images/frostbite_vol__012_ja.svg)

*図: Froxel / clip-space volume の概念図（同一講演PDF page 12） — **原資料の技術内容を基に日本語で再構成***

## 3. Froxel Grid

Main representationはcamera frustumにalignedした3D texture。

いわゆる**Froxel (Frustum Voxel)**。

Typical configuration:

- XY: 約8×8 pixels / froxel
- Z: 約64 slices
- depth方向はlinearではなくcamera近傍へ高densityになるよう分布

720p classではvolume storage約**7 MB**、1080p classでは約**15 MB**規模の例が示されている。

主にRGBA16F系の3D textureへscattering/transmittance情報を保持する。

## 4. なぜFrustum-alignedなのか

Screen-space tiled/clustered lightingと同様のpartitionを3Dへ拡張できる。

利点:

- visible regionだけstorage
- pixelから対応froxelを容易に取得
- Light Cullingとの相性が良い
- camera nearほど高いsample density
- final imageへlookupしやすい

World-space voxelに比べてcamera viewへmemoryを集中できる。

## 5. Pipeline Overview

概念的には以下。

1. Participating MediaをFroxelへVoxelize
2. Light Scatteringを計算
3. Temporal Reprojection / Filtering
4. Front-to-back Integration
5. Scene Colorへapply

Volume materialとlighting calculationを分離し、各stageをcomputeで処理する。

![Participating Media voxelization / V-Buffer（同一講演PDF page 16）](./images/frostbite_vol__016_ja.svg)

*図: Participating Media voxelization / V-Buffer（同一講演PDF page 16） — **原資料の技術内容を基に日本語で再構成***

## 6. Participating Media Voxelization

Local fog volumeやvolumetric particleをFroxel gridへ書き込む。

Volume property:

- extinction
- albedo / scattering
- emission
- phase anisotropy

複数volumeが重なる場合はphysically meaningfulな形で係数をcombineする。

Particle voxelizationにはquality/cost tradeoffがあり:

- default trilinear style
- HQ sphere-like contribution

などを使い分ける。

資料中の例では約1000 particlesで:

- default: 約**0.03 ms**
- HQ: 約**0.25 ms**

程度の差が示されている。

## 7. Light Scattering

各Froxelでlightingを評価。

対象:

- Sun
- Ambient / Sky
- Local Lights

Froxelがscreen tileとalignedしているため、既存のtiled light listを流用しやすい。

主要costはLocal LightとSun Shadow sampling。

PS4 900p付近の例では8×8設定のScatteringが約**2.0 ms**で、その内訳例:

- Local Lights: 約1.1 ms
- Sun: 約0.5 ms
- Temporal処理: 約0.4 ms

![Temporal volumetric integration（同一講演PDF page 21）](./images/frostbite_vol__021_ja.svg)

*図: Temporal volumetric integration（同一講演PDF page 21） — **原資料の技術内容を基に日本語で再構成***

## 8. Temporal Reprojection

Low sample densityでbanding/noiseを抑えるためtemporal integrationを使う。

- Halton sequenceでjitter
- camera ray方向のsample locationをframeごとに変える
- material voxelizationとscatteringのjitterを同期
- previous-frame volumeをreproject
- frustum外historyはreject

Blend例:

- current frame contribution: 約**5%**
- historyを大きく利用するEMA

Static/slow volumeではqualityが大きく向上する。

## 9. Final Integration

Froxel内のscattering/extinctionをcamera前方からbackへintegrateし、2D resultへ変換する。

単純な離散式で:

```text
scattering += transmittance * source * stepLength
transmittance *= exp(-extinction * stepLength)
```

のように積むだけだとenergy conservationが崩れ、step sizeによってbrightnessが変化したりlight leakが発生しうる。

## 10. Analytic IntegrationによるEnergy Conservation

Step内部でscattering sourceとextinctionをconstantと仮定し、exponential transmittanceに対して解析的にintegrationする。

Conceptually:

```text
S_integrated ∝ (1 - exp(-σ_t Δx)) / σ_t
```

これにより:

- step size依存を低減
- bright leakingを減らす
- Mitsuba等offline referenceへ近づける

Volume renderingでは「細かくmarchすれば正しい」だけでなく、**各stepの積分式自体をenergy-conservingにすること**が重要。

## 11. Volumetric Shadow Map

Main-view raymarchごとにlight方向へsecondary raymarchすると高価。

そこでlight-spaceにvolumetric transmittanceをpre-integrateした**Volumetric Shadow Map**を用意する。

Frostbiteでは3D grid / cascaded clipmap的なrepresentationを利用。

- extinctionをlight-spaceへvoxelize
- light方向にintegrate
- sample pointからlightまでのtransmittanceをlookup

これでmain scattering pass中のsecondary raymarchをtexture lookupへ変えられる。

## 12. Cascaded Volumetric Shadow

Large worldではsingle volume textureではresolution不足になるためcascadeを使う。

- camera/light近傍: high resolution
- far: coarse
- clipmap的にupdate

Directional light向けに有効。

Local Spot/Point Lightについてもshadow volume representationを利用できる。

資料中の例:

- Spot volumetric shadow map: 約**0.04 ms**
- Point: 約**0.14 ms**

程度のケースが示されている。

## 13. 3D Transmittance Texture

Shadow volumeは単なるdensityではなく、lightからのaccumulated transmittanceを保持する。

こうすることでshader側は:

```text
T_light = SampleVolumetricShadow(worldPosition)
```

とするだけでshadowed in-scatteringを計算できる。

複数pixel/froxelで同じlight pathを何度もmarchする重複をなくすのが大きな利点。

## 14. Fourier Opacity Maps

複雑なtransparent/volumetric blockerのshadow representationとしてFourier Opacity Maps系の手法も扱う。

Transmittance functionをfrequency-domain coefficientへ圧縮して、depthに応じたopacityを再構築する考え方。

利点:

- layered opacityをcompactに表現
- hair/particle/volume等のsoft shadowへ応用可能

ただしcoefficient countとringing/precision tradeoffを持つ。

## 15. Volumetric Particle

ParticleをFroxelへ直接voxelizeすることで、従来のscreen-facing smoke spriteとは違い:

- lighting consistency
- volumetric shadow
- local light interaction
- camera-angle independent appearance

を得られる。

一方でFroxel resolutionより細かいparticle detailは失われるため、foreground/high-frequency effectでは別表現との併用も必要。

## 16. Sky / Atmosphere Integration

Unified volume pipelineはfogだけでなくatmospheric scatteringにも拡張可能。

Physically-based skyでは:

- Rayleigh scattering
- Mie scattering
- extinction
- Sun transmittance

を扱う。

Atmosphere結果をSky/Ambient Lightingへ接続し、volume全体のcolor consistencyを取る。

![PS4 performance breakdown（同一講演PDF page 35）](./images/frostbite_vol__035_ja.svg)

*図: PS4 performance breakdown（同一講演PDF page 35） — **原資料の技術内容を基に日本語で再構成***

## 17. PS4 Performance例

900p classの例:

### 8×8 Froxel

| Pass | Cost |
|---|---:|
| Voxelization | 約0.45 ms |
| Scattering | 約2.00 ms |
| Final Integration | 約0.40 ms |
| Application | 約0.10 ms |
| **Total** | **約2.95 ms** |

### 16×16 Froxel

| Pass | Cost |
|---|---:|
| Voxelization | 約0.15 ms |
| Scattering | 約0.50 ms |
| Final Integration | 約0.08 ms |
| Application | 約0.10 ms |
| **Total** | **約0.83 ms** |

XY resolutionをhalf-likeに粗くすると大幅に軽くなる。

つまりFroxel pixel sizeは非常に強力なquality/performance scaler。

## 18. Quality Scaling

主なscaling knobs:

- XY Froxel Size: 8×8 / 16×16等
- Z slice count
- local light count
- shadow resolution
- volumetric particle voxelization quality
- temporal accumulation strength

同じarchitectureのままlow/high settingを作れるのがunified systemの強み。

## 19. Memory / Bandwidthの注意

3D textureはresolution増加が急激にmemoryへ効く。

例えばXYを2倍、Zも2倍にすると8倍近いvoxel countへ増える。

そのため:

- half precision
- compact format
- limited Z slices
- froxel size scaling
- cascade

が重要。

Volume systemはALUだけでなく**bandwidth/system memory architecture**を意識して設計する必要がある。

## 20. 実装上の重要ポイント

### 20.1 LightingとDensityを分離

Density/material generationとlighting integrationを別passにすることで、同じvolumeを複数lightから照らせる。

### 20.2 ShadowをCacheする

Secondary raymarchを各sampleで繰り返さず、light-space transmittanceへcacheする。

### 20.3 Camera-aligned Sampling

見える場所だけにsampleを集中する。

### 20.4 Temporal Jitter

Low resolution artifactをhistoryで隠す。

### 20.5 Analytic Integration

粗いstepでも物理的なenergy behaviorを保つ。

## 21. 現代のRenderingへの影響

このFrostbiteのUnified Volumetricsは、後続の多数engineで見られるFroxel-based fog/volumetricsの基本形に近い。

現在でも:

```text
Volume Voxelization
    ↓
Froxel Lighting
    ↓
Temporal Reprojection
    ↓
Front-to-Back Integration
    ↓
Scene Composition
```

という構成はreal-time volumetricsの標準的な設計パターンの一つ。

## 22. まとめ

この資料の中心的なアイデアは、FogやParticleを個別effectとして扱わず、**participating mediaという共通物理modelへ統合する**こと。

性能面では:

- Froxel grid
- Tiled/Clustered light reuse
- Temporal Reprojection
- Volumetric Shadow Cache
- Analytic Step Integration

が核になる。

特に重要なのは、画質を上げるために単純にraymarch stepを増やすのではなく、**重複するlight transportをcacheし、coarse sampleでも正しい積分になるよう数式側を改善している**点である。

## References / Keywords

- Froxel / Frustum Voxel
- Participating Media
- Beer-Lambert Law
- Physically-Based Volumetric Lighting
- Volumetric Shadow Map
- Fourier Opacity Maps
- Temporal Reprojection
- Halton Sequence
- Analytic Scattering Integration
- Frostbite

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
