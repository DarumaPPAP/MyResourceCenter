# Physically Based and Unified Volumetric Rendering in Frostbite

> Primary Source: `Frostbite PB and unified volumetrics.pdf`  
> Google Drive ID: `1E2HT57uLj3v6Fghj2_4odWqII3uIOJWB`  
> Source Units: **57 PDF pages**  
> Document ID: `DOC-FD9778E67484`  
> Speaker: Sébastien Hillaire — Electronic Arts / Frostbite  
> Session: SIGGRAPH 2015 — Advances in Real-Time Rendering course

このMarkdownはPrimary Source PDFの**57ページすべて**をページ順に確認し、本文、数式、図、比較、性能値、失敗・制約、Bonus slidesをSource-faithfulに再構築したものです。PDFには独立したSpeaker Notesストリームは存在しないため、外部の講演ノートを本文へ混ぜていません。2015年時点のFrostbite固有の判断・性能・将来計画は、その時点のSource記述として保持します。

![Froxel / clip-space volume](images/frostbite_vol__012_ja.svg)

## 1. 背景・目的（p.1–10）

### 1.1 Frostbiteと講演の位置づけ

p.1はFrostbiteのブランドスプラッシュ、p.2が講演タイトルです。講演は、FrostbiteがPhysically Based Renderingへ移行して画質を大きく上げた一方、当時のvolumetric renderingは以下に限定されていた、という問題設定から始まります。

- Global distance / height fog
- Screen-space light shafts
- Particles

p.5では実世界のvolumetric現象として、atmosphere/clouds、varying density、scattering events、more fog、scattering occlusionを画像で提示します。

### 1.2 Previous work

Sourceが挙げる既存アプローチは次の通りです。

- Billboards
- Analytic fog `[Wenzel07]`
- Analytic light scattering `[Miles]`
- Light shafts
  - Post process `[Mitchell07]`
  - Epipolar sampling `[Engelhardt10]`
- Splatting
  - Light volumes `[Valliant14][Glatzel14][Hillaire14]`
  - Emissive volumes `[Lagarde13]`
- Volumetric fog `[Wronski14]`
  - Sun and local lights
  - Heterogeneous media

### 1.3 Scope and motivation

Sourceの目的は、単なるfog追加ではなく、**physically based volumetric rendering**と**unified volumetric interactions**です。

Physically based側では、

- Meaningful material parameters
- Decouple material from lighting
- Coherent results

を要求します。

Unified側では、

- Lighting + regular and volumetric shadows
- Opaque / transparent / particlesとのinteraction

を一つの枠組みで扱うことを目標にしています。

p.9は到達結果のvisual、p.10は以下の講演構成です。

1. Volumetric rendering
2. Volumetric shadows
3. More volumetric rendering in Frostbite
4. Conclusion

---

## 2. Single ScatteringとFroxel（p.11–13）

### 2.1 Single-scattering formulation

p.11ではcamera ray上のsingle scatteringを、surface term、transmittance、in-scatteringの積分として示します。Sourceの意味を保つ形で書くと、概念上は次の関係です。

- Cameraへ届くradianceは、surface radianceを媒質透過させた項と、ray上で積分したin-scatteringの和。
- Transmittanceはextinction `σ_t` の積分を指数関数で減衰したもの。
- Scattered lightはalbedo `ρ`、phase function `f(v,l)`、visibility、各lightのincident radianceから構成。
- Visibilityはregular shadow mapとvolumetric shadow mapの両方を含む。

ここでSourceはvolumetric shadowをregular shadowとは別の補助効果ではなく、single-scattering評価のvisibility項へ入れるものとして扱っています。

### 2.2 Clip-space volume / Froxel

p.12の基本構成は**frustum-aligned 3D texture**です。

- Frustum voxel in world space = **Froxel**。
- Frostbiteのtiled-based deferred lightingは**16×16 tiles**でculled light listを持つ。
- Volume tilesをlight tilesへ揃え、per-tile culled light listを再利用する。
- Volume tileは8×8や4×4のようにlight tileより小さくできる。
- Resolution integer divisionにはcareful correctionが必要。
- Sourceのdefaultは**8×8 volume tiles / 64 depth slices**。

この設計は、volumetric lighting専用に全lightを再走査するのではなく、既存のtile light culling結果を再利用する構成です。

### 2.3 Data flow

p.13の全体データフローは3段です。

1. **Material properties** — participating media entitiesをclip-space volumeへvoxelize
2. **Froxel Light Scattering** — lighting / shadowing informationを統合
3. **Final integration** — view ray方向へ最終積分

![V-Buffer / data flow](images/frostbite_vol__016_ja.svg)

---

## 3. Participating Media material / V-Buffer（p.14–18）

### 3.1 Material parameters

p.15では参加媒質をPBR理論に沿った量で定義します。

| Parameter | Source notation / meaning |
|---|---|
| Absorption | `σ_a` `(m^-1)` |
| Scattering | `σ_s` `(m^-1)` |
| Phase | `g` |
| Emissive | `σ_e` `(irradiance · m^-1)` |
| Extinction | `σ_t = σ_s + σ_a` |
| Albedo | `ρ = σ_s / σ_t` |

Artist authoringは `{absorption, scattering}` または `{albedo, extinction}` のどちらでもよいとし、Sourceは**値の意味をartistが理解することが重要**と強調します。

### 3.2 Participating media sources

p.16のPM sourceは以下です。

- Depth fog
- Height fog
- Local fog volumes
  - density textureあり / なし

これらを**V-Buffer**へvoxelizeします。

### 3.3 V-Buffer format

Per-Froxel dataはSource上2本の`RGBA16F`として示されます。

| Buffer | R | G | B | A | Format |
|---|---|---|---|---|---|
| PM properties 0 | Scattering R | Scattering G | Scattering B | Extinction | `RGBA16F` |
| PM properties 1 | Emissive R | Emissive G | Emissive B | Phase `g` | `RGBA16F` |

- Scattering / Emissive / Extinctionは加算。
- Phase `g` はaverage。
- Multi-lobe phaseは扱わない。
- Source時点では`σ_t`はwavelength independent。

### 3.4 Scattering / Transmittance buffer

p.18ではper froxelで以下を行います。

1. PM propertiesをsample。
2. Scattered light `L_scat` とExtinctionを評価。

Outputは`RGBA16F`で、RGBにcamera方向のscattered light、Aにextinctionを保持します。

Scattered light側は、

- **1 sample per froxel**
- indirect + sun + local lightsを統合

という構成です。

---

## 4. Froxel lighting（p.19–20）

### 4.1 Indirect / Sun / Emissive

Local fog volumeのindirect lightにはFrostbiteのdiffuse SH light probeを使用します。

- Volume centreに**1 probe**。
- Phase functionをSH cosine lobeとして積分 `[Wronski14]`。

Sun lightはcascaded shadow mapsをsampleします。

### 4.2 Local lights

Local lightは既存のtiled-lighting codeを再利用します。

- Forward tile light list post-cullingを利用。
- Scatteringがない場合はlocal lightsをskip。
- Shadowはregular shadow mapsとvolumetric shadow mapsを利用。

---

## 5. Temporal Volumetric Integration（p.21–26）

### 5.1 問題

Sourceは**1 scattering/extinction sample per frame**を前提とします。そのため、

- 強いmaterialでundersampling
- camera motionでaliasing
- shadowでさらに悪化

が発生します。p.22はそのvisual exampleです。

### 5.2 Temporal integration

p.23のsolutionはtemporal integrationです。

- **Jittered samples (Halton)**。
  - 同じview ray上の全sampleでsame offset。
  - scattering sampleとmaterial sampleを同期してjitter。
- Previous scattering/extinctionをre-project。
- Currentをpreviousへ**5% blend**。
- Exponential moving average `[Karis14]`。
- Out of frustumではhistoryをskip。

p.24–25はTemporal integration適用後のvisual comparisonです。

### 5.3 Remaining issues

p.26は未解決問題を明示します。

- Material animation leaves trails
  - velocityでre-projectできるか？
  - 複数volumeが交差した場合は？
  - fluid simulationのようなanimated volumeは？
- Moving lights leave trails
  - neighbour clamping `[Karis14]` を使うか？
- Source自身が**challenging R&D area**と評価。

このため、temporal integrationを完全解としては扱いません。

---

## 6. Final PM volume integration（p.27–31）

### 6.1 View ray accumulation

p.27でdata flowの3段目へ移り、p.28でfroxelの`{scattering, extinction}`をview ray方向へ積分します。

Sourceは最初の単純なaccumulationコードを**Wrong**と明示します。問題は、froxel内部でscattered lightを一回sampleし、transmittanceも一回sampleしただけでは、extinctionが大きいとenergy-conservativeにならないことです。

### 6.2 Corrected integration

p.29では、froxel depth `D` 内でlightingをtransmittanceに対して積分します。

Source式の意味を保つと、constant scattered-light `S` とconstant extinction `σ_t` を仮定したfroxel内積分は、

`∫[0,D] exp(-σ_t x) S dx = (S - S exp(-σ_t D)) / σ_t`

です。

Sourceの比較では、`σ_s`が5、50、5000と大きくなるにつれ単純sampleの破綻が目立ち、修正式で高extinction時のlight leakingを抑えます。p.30ではvolumetric shadowを含む場合にも改善することをvisualで示します。

### 6.3 Sceneへの適用

Final PM volumeの `{L_i, Tr}` はpre-multiplied color/alphaに似た扱いとされます。

- Opaque surface: per pixelで適用。
- Transparent surface: per vertexでevaluateし、per pixelで適用。

p.31はcamera viewとPM volumeを固定した別viewを比較し、volumeがcamera-facing spriteではなく3D空間に保持されていることを示します。

---

## 7. Result validation（p.32–34）

SourceはFrostbite結果を**Mitsuba physically based path tracer**と比較します。

- Same conditions
- Single scattering only
- Same exposure等

p.33はscene 1でlight above / light insideをrenderとluminance gradientで比較。
p.34はscene 2でphase `g=0` と `g=0.9` を比較します。

これらは「完全一致」という一般化ではなく、Sourceがsingle-scattering条件下でreference比較を行ったvalidationとして保持します。

---

## 8. Performance — PS4 / 900p（p.35–36）

測定sceneの条件は次の通りです。

- Sun + shadow cascade
- **14 point lights**
  - **2** with regular & volumetric shadows
- **6 local fog volumes**
  - all with density textures
- **64 depth slices**

![PS4 900p performance](images/frostbite_vol__036_ja.svg)

### 8.1 Volume tile resolution comparison

| Stage | 8×8 | 16×16 |
|---|---:|---:|
| PM Material voxelization | **0.45 ms** | **0.15 ms** |
| Light scattering | **2.00 ms** | **0.50 ms** |
| Final accumulation | **0.40 ms** | **0.08 ms** |
| Application (Fog pass) | **+0.1 ms** | **+0.1 ms** |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8時のLight scattering component内訳は、

- Local lights: **1.1 ms**
- + Sun scattering: **+0.5 ms**
- + Temporal integration: **+0.4 ms**

です。

Sourceは一律に8×8を推奨するのではなく、high/low frequency media、local lights、emissive等、**use caseに応じて計画する**よう求めています。

---

## 9. Volumetric Shadow Maps（p.37–41）

### 9.1 Additional extinction volumes

Out-of-view shadow castersを扱うため、p.38では追加extinction volumeを用います。

- **3 levels clip-map** oriented on frustum
- Extinctionをstore

Volumetric shadow mapは、

- 3D textureにtransmittanceをstore
- Point / spot lightにortho / perspective mapping

という構成です。

### 9.2 Common shadow systemへの統合

p.39ではvolumetric shadow mapをFrostbiteのcommon light shadow systemの一部として扱い、

- Opaque
- Particles
- Participating media

を同じshadowing frameworkへ入れます。

### 9.3 Particle volumetric shadows

p.40ではparticle shadow voxelizationのqualityとしてtrilinearをdefault、sphereをhigh-quality optionとして比較し、emitter単位で選択可能とします。

### 9.4 Performance — PS4

SourceのPS4実測は次の通りです。

- Ray marching of `32^3` volumetric shadow maps
  - Spot light: **0.04 ms**
  - Point light: **0.14 ms**
- **1k particles voxelization**
  - Default quality: **0.03 ms**
  - High quality: **0.25 ms**

---

## 10. More volumetric rendering in Frostbite（p.42–44）

### 10.1 Particle / Sun interaction

p.43ではSunとParticlesの高品質scattering / self-shadowingに**Fourier Opacity Maps `[Jansen10]`**を使用し、Source時点で**used in production now**としています。

### 10.2 Physically-based sky / atmosphere

p.44のsky/atmosphereは、

- `[Elek09]`からimproved
- `[Bruneton08]`よりsimpler but faster
- Frostbite / Ghost / DICEのcollaboration

とされます。

Sourceが「in production」として挙げるtitleは、

- Mirror’s Edge Catalyst
- Need for Speed
- Mass Effect Andromeda

です。これは2015年講演時点の記述として保持します。

---

## 11. Conclusion / Future work（p.45–48）

### 11.1 Conclusion

Sourceの結論は、physically-based volumetric rendering frameworkをFrostbiteの将来gamesへ使用する、という当時の方針です。

核となる要素は、

- Participating media material definition
- Lighting and shadowing interactions
- Participating media / volumetric shadows / particles / opaque surfaces等を扱うunified system

です。

### 11.2 Future work

Sourceが未完として列挙する項目も保持します。

**Improved participating media rendering**

- Phase function integral w.r.t. area light solid angle
- Reflection viewsへのinclusion
- Graph-based material definition
- GPU simulation
- Streaming
- Better temporal integration
- Sun volumetric shadow
- Transparent surfaceからのtransparent shadows

**Optimisations**

- V-Buffer packing
- Particle voxelization
- Volumetric shadow map generation
- 4K screenへ効率良くscaleする方法

p.47はreferences、p.48はthanks / contactです。

---

## 12. Bonus — Volumetric shadows / particle voxelization（p.49–57）

p.49はBonus slidesの区切りタイトルのみです。以下のBonus内容はすべて保持します。

### 12.1 Volumetric shadows are important

p.50–51はvolumetric shadow mapのvisualと、secondary ray shadowingの重要性を示します。

- Heterogeneous mediaでは特に重要。
- Volumetric shadowがない場合はlight positionの`σ_t`で近似する、とSourceは説明。

### 12.2 Particles affect volumetric lighting

p.52ではparticle shadowを、sunだけでなくlocal lightのvolumetric shadow mapへ統合します。

Local lightsのvolumetric shadowは、

- opaque surfaces
- other effects / transparents
- participating media

へcastされます。そのためparticle自体をvoxelizeする必要があります。

![Particle voxelization pipeline](images/frostbite_vol__053_ja.svg)

### 12.3 Particle voxelization

p.53ではintermediate **uint cascaded extinction volume**を使います。

- Extinction `1.0f` → **2048u**
- `InterlockedAdd`でvoxelize
- particleCount分のcompute threadがmemoryへcoherent writeするために必要
- 手順: clear → voxelize → convert/add
- IntermediateはUINT、final extinction volumeはFloat16

### 12.4 Voxelization methods

p.54は、

- point
- 2×2×2 cube
- trilinear — default
- sphere — high quality, selectable per emitter

をvisual比較します。

### 12.5 Discussion

p.55では、

- Soft shadows — sharp detailなし
- Moving lightではhigh extinction時にshadowがflickerし得る
- Opaque / transparent / particles / participating mediaがshadowをreceive

という性質を挙げます。

### 12.6 Extinction conservative voxelization

p.56ではparticle voxelizationが**extinction conservative**である必要を述べます。

大きいvoxel cascadeでは同じparticleが同じvoxelへより多くwriteし、normalizationなしではovershadowになります。Sourceはparticleのextinctionをvolumeへ分配し、per-voxel extinctionをvoxel countとvoxel volumeでnormalizeする式を提示します。

p.57は最終visual resultです。

---

## 13. Source-faithful implementation checklist

Sourceから直接読み取れる実装要点を、一般化せず整理すると以下です。

1. Frustum-aligned 3D textureをFroxel gridとして使う。
2. Tiled lightingのculled light listsをvolume lightingへ再利用する。
3. PM materialをPBR parameterで定義し、V-Bufferへvoxelizeする。
4. Per froxelでsingle-scattering lightを評価する。
5. 1 sample/frameのundersamplingをHalton jitter + history reprojectionでtemporalに補う。
6. Froxel内scatteringをtransmittanceに対して解析積分し、高extinctionでのlight leakingを抑える。
7. Final `{scattering, transmittance}`をview ray方向にaccumulateしてsceneへcompositeする。
8. Volumetric shadow mapをcommon shadow systemへ統合する。
9. Particle extinctionをvoxelizeし、volumetric shadowへ参加させる。
10. Tile size / depth slices / local-light costはuse case別に選ぶ。

このチェックリストはSourceをUnityや別engineへ直接移植する指示ではありません。Frostbiteの2015年時点の構成を、Source内の依存関係を保ったまま読み取るための索引です。

## 14. Preservation boundary

- SourceのPS4性能値は**PS4 / 900p / 64 depth slices / 指定scene条件**に限定して保持します。
- Temporal integrationにはtrail / moving-light問題がSource自身で残っています。
- `wavelength independent σ_t`、single-lobe phase、1-probe local fog indirect等はSource時点の制約です。
- 「all games powered by Frostbite in the future」は2015年講演の将来方針であり、現在のFrostbite全titleの実装状況を主張するものではありません。
- Bonus slidesのparticle voxelizationも本資料の一部として保持しています。
