# Physically Based and Unified Volumetric Rendering in Frostbite

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Volumetric, Froxel, Frostbite, ParticipatingMedia, VBuffer, TemporalIntegration, VolumetricShadow
level: foundation / implementation
engine: Frostbite
source_format: PDF
language: ja (technical identifiers preserved in English)
source_scope: primary=Frostbite PB and unified volumetrics.pdf (57 pages); supplemental=matching PPTX speaker notes where available
coverage_status: full_primary_pdf + verified_supplemental_speaker_notes
-->

> **Knowledge Note V2**: SIGGRAPH 2015「Physically Based and Unified Volumetric Rendering in Frostbite」を、講演の設計判断・Pipeline・Data・性能条件・Failure Modeまで追えるよう再構成した日本語技術資料です。主Sourceは57ページのPDF、同名PPTXのSpeaker NotesはPDFだけでは理由が読み取りにくい箇所の補助Sourceとして明示的に利用しています。

## この資料で分かること

- Frostbiteが、distance / height fog、screen-space light shaft、particleへ分断されていたvolumetric表現を、**physically based participating media**として統合した理由。
- Camera frustum aligned 3D texture、いわゆる **Froxel** を使い、Material voxelization → Froxel light scattering → Final integrationへ分けるPipeline。
- `σa / σs / σt / albedo / emissive / phase g` をMaterial parameterとして扱い、Light側からscattering colorを切り離す設計。
- Frostbiteの16×16 tiled deferred lightingのLight Listをvolumetric側でも再利用し、8×8 volume tile / 64 depth slicesを既定構成にした理由。
- 1 sample/froxelのaliasingをTemporal Integrationで抑える方法と、moving light / animated fogで残るtrail問題。
- scatteringとtransmittanceの単純積算がenergy conservationを壊す理由と、slice内をanalytic integrationする修正。
- Opaque / Transparent / Particle / Participating Mediaで共通利用するVolumetric Shadow System。
- PS4 900pでの具体的なGPU cost、particle voxelization cost、quality optionごとのtrade-off。
- Mitsuba path tracerを使ったreference validationと、今後のR&D課題。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| PDF pp.3-10 | 背景、既存方式、Scope、single scattering | 背景と問題設定 / 既存方式との比較と採用理由 |
| PDF pp.11-16 | Froxel、Data Flow、Material parameter、V-Buffer | Pipeline / Froxel / V-Buffer Data Structure |
| PDF pp.17-26 | Froxel Lighting、Temporal Integration、残課題 | Froxel Lighting / Temporal Integration / Failure Mode |
| PDF pp.27-36 | Final integration、Mitsuba Validation、PS4性能 | Energy-Conservative Integration / Validation / Performance |
| PDF pp.37-45 | Volumetric Shadow、Particle shadow、Sky、Future Work | Volumetric Shadow Pipeline / Production Integration / Future Work |
| PDF pp.50-56 | Bonus: particle voxelization、consistency、shadow artifact | Particle Voxelization / Extinction Conservative / Failure Mode |
| PPTX Speaker Notes | PDFスライドだけでは省略された採用理由、memory estimate、temporal/analytic integrationの説明 | 該当Section内で補足 |

## 情報境界

- **Primary Source**: Google Drive上の `Frostbite PB and unified volumetrics.pdf` 57ページを全文抽出し、ページ構成を確認。
- **Supplemental Source**: 同名 `Frostbite PB and unified volumetrics.pptx` のSpeaker Notes。PPTXは100 MiBを超えるためraw downloadはできず、Drive text extractionで取得できたSpeaker Notesを、PDFの該当slideと一致する内容に限定して補助利用。
- Speaker Notes由来の補足は、PDFにある設計内容を拡張説明する用途だけに使い、PDF/PPTXにない新しい性能値・因果関係・実装方式は追加していない。
- 本資料はFrostbiteでの2015年時点の実装。現在のFrostbiteや他Engineへそのまま適用できるという意味ではない。
- Unity / Unreal Engine固有のAPI置換・RenderGraph移植案は、MyResourceCenterのSource Fact境界を越えるためここでは扱わない。

## 1. 背景と問題設定

Frostbiteは先にMaterial/Lightingをphysically basedへ移行し、Surface renderingでは大きな品質向上を得ていた。一方、volumetricは複数の独立技術に分断されていた。

- Global distance / height fog
- Screen-space light shafts
- Particle
- 一部のanalytic fog / analytic light scattering
- Light volume / emissive volume

これらは個別用途では有効だが、Fog、Smoke、Particle、Sun、Local Light、Shadow、Opaque、Transparentが相互作用するproduction sceneでは、**同じ空間現象を別々の近似で扱う**ことになる。

講演で示された目標は、単に「高品質なFogを作る」ことではない。

1. Artistが意味を理解できるphysical parameterを持つ。
2. MaterialとLightingを分離する。
3. Light source側にscattering colorのようなmedia依存parameterを持たせない。
4. Fog / Particle / Local Volumeなどのparticipating mediaを同じ表現へ集約する。
5. Regular shadowとvolumetric shadowを同じLighting interactionへ統合する。
6. Opaque / Transparent / Particle / Mediaが同じVolumetric結果を受け取れるようにする。

つまり主眼は、**一つのeffectではなく、Engine内のvolumetric interaction modelを統一すること**にある。

## 2. 既存方式との比較と採用理由

### Analytic fog / analytic light scattering

講演では、analyticな方式は高速だが、homogeneous media前提になりやすく、shadowingやheterogeneous densityの表現に弱いと整理されている。

### Screen-space light shaft

Post Processとして高品質なshaftを作れる一方、Sun / Skyが画面内に必要などscreen-space制約を持つ。Occluderやview外の影響を世界空間のparticipating mediaとして統一的に扱うものではない。

### Splatting / light volume

Current console generationで高品質なlight volume splattingが使われ始めていたが、Scene内のparticipating media定義とLightingが分離しやすく、Fog全体を一つのphysical modelへ統一するには不足がある。

### Wronski 2014 Volumetric Fog

Sun / Local Light / Heterogeneous Mediaを扱う方向性はFrostbiteの狙いと近く、Frustum aligned volumeの発想も重要な先行例だった。Frostbite側はそこへ、physically based parameter、共通shadow system、opaque/transparent/particle interaction、energy-conservative integrationまで含めたproduction frameworkを構築する。

採用理由をまとめると、**「Effectごとの専用解」より、低解像度3D volumeへMaterialとLightingを分離して集約する方が、Engine全体で再利用できる」**という判断である。

## 3. Single Scattering Model

講演時点のFrostbite volumetricは **single scattering** に限定する。Multiple scatteringまで扱わなくても、view ray上では次の要素を扱う必要がある。

- Lightからsample位置までのtransmittance
- Sample位置でのscattering
- Sample位置からcameraまでのtransmittance
- Phase function
- Regular shadow mapによるopaque occlusion
- Volumetric shadow mapによるmedia / volumetric entityのocclusion

SurfaceのBRDF評価のように1点だけで完結せず、view rayに沿った積分が必要になるため、そのままfull resolutionで多数sampleすると高コストになる。Frostbiteはこの積分問題を**Froxel volumeへ離散化**して扱う。

## 4. Pipeline / Data Flow

全体は3段階で整理できる。

```text
Participating Media Entities
        │
        ▼
[1] Material Properties Voxelization
        │  V-Buffer
        ▼
[2] Froxel Light Scattering
        │  Scattering + Extinction
        ▼
[3] Final View-Ray Integration
        │
        ▼
Integrated Scattering + Transmittance Volume
        │
        ├─ Opaque
        └─ Transparent / Particle
```

重要なのは、**Material property volumeとLighting結果volumeを分けること**。

Material voxelizationではMediaが「何であるか」を記録し、Froxel LightingではSceneのLight/Shadowを使って「どう照らされるか」を評価する。この分離によって、Light entityごとにFog colorを持たせるようなeffect固有のauthoringを避けられる。

## 5. Froxel / Clip-Space Volume

Camera frustum aligned 3D textureを使用し、world space上の各cellをFroxelとして扱う。

![Froxel / clip-space volume の概念図（page 12）](./images/frostbite_vol__012_ja.svg)

*図: Froxel / clip-space volume の概念図（page 12） — **原資料の技術内容を基に日本語で再構成***

Frostbiteは16×16 pixel tileのtiled deferred lightingを採用しており、各tileにはculling済みLight Listがある。Volumetric volumeをこのLight Tileとalignさせることで、**既存のforward/tiled lighting light-culling結果を再利用**できる。

既定値:

- Screen-space volume tile: **8×8 pixels**
- Depth slices: **64**
- Light tile: **16×16 pixels**

Speaker Notesではmemory例も示される。

- 720p: `160 × 90 × 64`、RGBA16F texture 1枚あたり約 **7 MB**
- 1080p: `240 × 135 × 64`、RGBA16F texture 1枚あたり約 **15 MB**

これは「3D volumeだから固定cost」ではなく、screen resolutionとtile sizeでXY dimensionが増えることを意味する。Future Workに「4Kへどうscaleするか」が明示されているのもこのため。

## 6. Participating Media ParameterとV-Buffer Data Structure

Physical parameterは次の通り。

- Absorption `σa`
- Scattering `σs`
- Extinction `σt = σs + σa`
- Albedo `ρ = σs / σt`
- Emissive `σe`
- Phase asymmetry `g`

Artistは `{absorption, scattering}` または `{albedo, extinction}` の組でauthoringできる。

講演では「Artistがparameterの意味を理解すること」が重要だと強調される。Physical parameter化は自動的に使いやすくなるわけではなく、**parameterの意味を教育して初めてcoherentなauthoringになる**というproduction上の注意点である。

Media source:

- Depth fog
- Height fog
- Local fog volume
- Density texture付きLocal fog volume

これらをV-Bufferへvoxelizeする。

![Participating Media voxelization / V-Buffer（page 16）](./images/frostbite_vol__016_ja.svg)

*図: Participating Media voxelization / V-Buffer（page 16） — **原資料の技術内容を基に日本語で再構成***

Per-Froxel dataは概ね2枚のRGBA16F。

| Volume | Channel |
|---|---|
| Material Volume A | Scattering RGB + Extinction |
| Material Volume B | Emissive RGB + Phase `g` |

Scattering / Emissive / Extinctionはlinearに加算できる。Phase `g`は単純加算ではなくaverageし、講演時点ではsingle lobeとする。またExtinctionはmemory costを抑えるためwavelength-independent、つまりRGB別extinctionではなくscalarで保持する。

これは品質を無制限に追うのではなく、**productionで使えるvolume footprintへ抑える設計判断**である。

## 7. Froxel Lighting Implementation

各Froxelで1 sampleを評価する。

### Ambient / Indirect

Local fog volume中心でFrostbiteのdiffuse SH light probeを1つsampleし、phase functionをSH cosine lobeとして積分する。

### Sun

Cascaded Shadow MapをsampleしSun scatteringを評価する。Speaker Notesでは、temporal upsamplingが十分にsoftenするためExponential Shadow Mapは使っていないと説明されている。

### Local Light

既存のtiled lighting codeとpost-culling Light Listを再利用する。

ここで実装上かなり重要なのが、

> Material property上scatteringが無いFroxelでは、Local Light loop自体をskipする。

という最適化。

Volumetricは「画面全体の3D gridを必ず重く計算する」のではなく、**Mediaが存在しない領域でLighting workを早期に除外**する構成になっている。

Shadowは通常のShadow Mapと後述するVolumetric Shadow Mapを同じLight評価に組み込む。

## 8. Temporal Integration

1 sample / Froxelだけでは、strong media・camera motion・shadow境界でaliasingが目立つ。

![Temporal volumetric integration（page 21）](./images/frostbite_vol__021_ja.svg)

*図: Temporal volumetric integration（page 21） — **原資料の技術内容を基に日本語で再構成***

対策:

1. Halton sequenceでsample位置をjitter。
2. 同じview ray上のsample offsetをframeごとに変える。
3. Material sampleとScattering sampleを**同じoffsetでjitter**する。
4. Previous frameのScattering / Extinctionをreproject。
5. Currentを約 **5%** blend。
6. Exponential Moving Averageを使う。
7. Previous frustum外ならhistoryを使わない。

MaterialとLightingを別々のjitterでsampleすると、densityとlightingの位置関係がframeごとにずれて不整合が起こり得るため、同期jitterがポイントになる。

また、非線形なtransmittanceではなく**linearなextinctionをtemporal integrateする**ことも設計上重要である。

## 9. Failure Mode / Temporalの残課題

Temporal accumulationはaliasingを大きく減らす一方、講演は未解決問題も明示している。

- Animated materialがtrailを残す。
- Moving local fog volumeのreprojectionにvelocityが必要になる。
- 複数Volumeがintersectした場合、単一velocityでは扱いにくい。
- Fluid simulationのようなanimated volumeはhistory対応が難しい。
- Moving lightもtrailを残す。
- Neighbor clampingは候補だが完全解ではない。

特に「複数Volumeのintersection」はscreen-space object motionより難しく、Speaker Notesではdeep compositingに似た問題として扱われている。

したがってTemporal Integrationは「完成した万能解」ではなく、**低sample countをproduction品質へ持ち上げる代わりにhistory failureを受け入れるtrade-off**である。

## 10. Energy-Conservative Final Integration

Material / Lighting volumeができた後、camera方向へfront-to-backでintegrateして、各Froxel位置までのScatteringとTransmittanceを保持する。

単純な実装は次のような形になる。

```hlsl
float4 accum = float4(0, 0, 0, 1);

for (uint z = 0; z < volumeDepth; ++z)
{
    float4 scatteringExtinction = LoadScatteringExtinction(z);
    float transmittance = exp(-scatteringExtinction.a * stepLen);

    accum.rgb += scatteringExtinction.rgb * accum.a;
    accum.a   *= transmittance;

    StoreIntegrated(z, accum);
}
```

講演ではこの考え方を明確に **Wrong** として示している。

問題は1 Froxel内で、Scattered Lightは1 sampleでも「slice内でほぼconstant」と近似できる一方、Transmittanceはnear interfaceからfar interfaceまで連続的に変化すること。

そこでScattered Light `S`をslice内一定、Extinctionを`σt`、slice widthを`D`として、Transmittanceに対してanalytic integrationする。

```text
∫[0,D] exp(-σt x) S dx
= S (1 - exp(-σt D)) / σt
```

これにより、

- high extinction
- large depth slice
- strong scattering

でのenergy inconsistencyを減らし、Volumetric Shadowがある場合のlight leakingも改善する。

このSectionは、Froxel方式の品質を決める重要点で、**「低解像度volumeにしたこと」より「volume内の積分をどう定義したか」**がphysical correctnessに効いている。

## 11. Sceneへの適用

Final integrated volumeは、cameraまで到達するScattered Light RGBとTransmittanceを持つため、premultiplied color/alphaに近い形でSceneへ適用できる。

原資料:

- Opaque: per pixelで適用
- Transparent: 当時は効率優先でper vertex評価しper pixelへ適用
- Speaker Notes: Transparentもquality向上のためper pixel化を検討

この差は、Opaque/Transparentを同じVolumetric Systemへ統合できても、**sampling rateはsurface種別ごとにperformanceとのtrade-offが残る**ことを示している。

## 12. Validation / Reproduction

物理ベースを名乗るため、Frostbite結果をMitsuba path tracerと比較する。

Validation条件:

- Mitsubaをsingle scatteringへ制限
- Exposure等をFrostbite test sceneと揃える
- Thick participating media
- Light above / light inside
- Phase `g = 0`
- Phase `g = 0.9`
- Renderだけでなくluminance gradientも比較

![PS4 900p performance breakdown（page 35）](./images/frostbite_vol__035_ja.svg)

*図: PS4 900p performance breakdown（page 35） — **原資料の技術内容を基に日本語で再構成***

再検証する場合、見た目だけを比較するのではなく、

1. 同じsingle-scattering条件にする。
2. Exposureを揃える。
3. Media parameterを固定する。
4. Light位置をmedia外 / media内で分ける。
5. Isotropicとforward-scatteringのphase条件を分ける。
6. Luminance profileを比較する。

という手順がSourceに近い。

## 13. Performance / Quality Trade-off

PS4 / 900p / 64 depth slicesでの計測。

Scene条件:

- Sun + shadow cascade
- 14 point lights
- うち2 lightsはregular & volumetric shadow
- 6 local fog volumes
- 全fog volumeにdensity texture

| Stage | 8×8 tile | 16×16 tile |
|---|---:|---:|
| PM Material voxelization | 0.45 ms | 0.15 ms |
| Light scattering | 2.00 ms | 0.50 ms |
| Final accumulation | 0.40 ms | 0.08 ms |
| Fog application | +0.10 ms | +0.10 ms |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8のLight scattering内訳:

- Local lights: **1.1 ms**
- Sun scattering追加: **+0.5 ms**
- Temporal integration追加: **+0.4 ms**

ここから分かるのは、tile sizeを16×16へ粗くするとTotalが大幅に下がる一方、spatial resolutionも落ちること。

講演でも、

- high / low frequency media
- local lightが必要か
- emissiveが必要か

をuse caseごとに計画するよう述べている。固定Presetを押し付けるのではなく、**Media frequencyとLighting requirementに応じてvolume resolutionを選ぶ**設計である。

## 14. Volumetric Shadow Pipeline

Volumetric shadowには追加のExtinction Volumeを使う。

- Camera周辺: frustum-oriented **3-level clip-map**
- out-of-view shadow casterを扱うために必要
- Light側: 3D textureへTransmittanceを保持
- Spot: perspective mapping
- Light typeに応じたprojection
- Common Light Shadow Systemの一部として扱う

そしてShadow receiverは、

- Opaque
- Transparent
- Particle
- Participating Media

まで共通。

これは「Fog専用Shadow」を作るのではなく、**Lightが持つShadow representationをScene全体のreceiverへ共有する**設計である。

Bonus slideでは、heterogeneous mediaでsecondary ray shadowingを正しく扱うためVolumetric Shadowが重要だと示され、無い場合はLight位置の`σt`で近似することになる。

## 15. Particle Voxelization / Data Path

ParticleがLocal LightへVolumetric Shadowを落とすには、Particle ExtinctionをShadow Volumeへvoxelizeする必要がある。

SourceのData Path:

```text
1. UINT extinction volume clear
2. particleCount threadsでvoxelize
   - InterlockedAdd
3. Float16 extinction volumeへconvert + add
```

Intermediate UINTを使う理由は、多数Particle threadが同じvoxelへcoherent writeするため。

- `extinction = 1.0` を `2048u`へmapping
- `InterlockedAdd`でaccumulate
- 最後にFloat16 volumeへ変換

Voxelization quality:

- Point
- 2×2×2 cube
- Trilinear: default
- Sphere: high quality、per-emitter selectable

High Quality Sphereはparticle sphereが覆う範囲をより正確にvoxelizeする代わりにcostが増える。

## 16. Particle Performance / Failure Mode

PS4の計測:

- Spot Light volumetric shadow: **0.04 ms**
- Point Light volumetric shadow: **0.14 ms**
- 1K particles / default voxelization: **0.03 ms**
- 1K particles / high-quality voxelization: **0.25 ms**

品質面の制約:

- Volumetric shadowはsoftで、sharp detailを持ちにくい。
- Moving Lightではhigh extinction時にshadow flickerが起こり得る。
- Coarse cascadeでは同じParticleが少数Voxelへ集中writeしやすく、overshadowを起こす。

### Extinction Conservative

Coarse voxelほど1 particleのcontributionが同じvoxelへ過剰集約されるため、単純なaccumulationではcascade resolutionによってExtinction量が変わってしまう。

そこでparticleのExtinctionを、更新するvoxel countとvoxel volumeでnormalizeし、**resolutionが変わっても総Extinctionが保存される**ようにする。

Sourceでは概念的に、

```text
σt' = σt / (voxelCount * voxelVolume)
```

として示されている。

これはVolumetric Shadowをmulti-resolution化するときの重要なproduction detailである。

## 17. その他のProduction Integration

### Particle / Sun

SunとParticleの高品質なscattering / self-shadowingには **Fourier Opacity Maps [Jansen10]** を使用し、講演時点でproduction利用済み。

### Physically Based Sky / Atmosphere

[Elek09]を改良した、[Bruneton08]よりsimple / fastなSky・AtmosphereをFrostbite / Ghost / DICE共同でproduction投入。

講演中のproduction例:

- Mirror's Edge Catalyst
- Need for Speed
- Mass Effect Andromeda

ここでもVolumetric Systemを単体Fog effectにせず、Sky / Particle / ShadowまでEngine-wideに繋げる方向が一貫している。

## 18. Future Work / 制約

講演で明示された今後の課題:

- Area Light solid angleに対するPhase Function integral
- Reflection viewへのVolumetric inclusion
- Graph-based Material definition
- GPU simulation
- Streaming
- Better Temporal Integration
- Sun volumetric shadow
- Transparent surfaceからのtransparent shadow
- V-Buffer packing
- Particle voxelization最適化
- Volumetric Shadow Map生成最適化
- 4K screenへのscaling

特に4K scalingは、Froxel XY resolutionがscreen resolutionと連動する設計上の課題である。2015年のPS4 900p性能値を、そのまま現在の4K targetへ線形換算して良いという資料ではない。

## 19. 設計判断のまとめ

この講演の本質は「Froxelを使う」だけではない。設計判断は次の連鎖になっている。

1. Volumetric effectが複数systemへ分断されている。
2. Participating Mediaをphysical parameterで統一する。
3. Camera-aligned 3D volumeへMaterialをvoxelizeする。
4. Existing tiled Light Listを再利用してLighting costを抑える。
5. 1 sample/froxelに落とし、Temporalでspatial/temporal qualityを回収する。
6. Extinctionを保持し、final stageでanalytic integrationしてenergy conservationを改善する。
7. Shadowをcommon light systemへ統合する。
8. ParticleもExtinction Volumeへvoxelizeし、Opaque/Transparent/Mediaと同じShadow interactionへ入れる。
9. Resolution / temporal history / voxelization qualityはproductionごとのtrade-offとして残す。

つまりFrostbiteのunified volumetricは、**Data representation・Lighting reuse・Temporal reuse・Shadow reuseを揃えてEngine architectureとして成立させたもの**と理解すると読み解きやすい。

## Knowledge Notes — 検証チェック

- [ ] SourceのPS4性能値を使う場合、900p / 64 slices / Light数 / Fog Volume数まで一緒に引用したか。
- [ ] Froxel resolutionを変更するとき、XY tile size・Depth slice・VRAM・Light scattering costを同時に計測したか。
- [ ] Temporal historyを有効化した状態でmoving light / animated fog / intersecting volumeを確認したか。
- [ ] ScatteringだけでなくExtinctionを保持し、slice内integrationのenergy conservationを検証したか。
- [ ] OpaqueだけでなくTransparent / Particle / Participating Mediaへの適用順とsampling rateを確認したか。
- [ ] Volumetric Shadowのcoarse cascadeでExtinction conservationが崩れていないか。
- [ ] Quality comparisonではMitsuba等のreferenceとexposure / scattering order / phase parameterを揃えたか。
