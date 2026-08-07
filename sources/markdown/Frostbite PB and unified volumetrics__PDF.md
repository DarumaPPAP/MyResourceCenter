# Physically Based and Unified Volumetric Rendering in Frostbite

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Volumetric, Froxel, Frostbite, ParticipatingMedia, Summary
level: overview / reference
engine: Frostbite
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Frostbite unified volumetric renderingの要点を短く把握できる
- participating mediaとFroxel/V-Bufferの基本関係
- volumetric lightingを物理ベースで統一する発想

## 実装・設計へ持ち帰るポイント
- 詳細実装はPPTX版を参照し、このPDF版は概念確認用として使う
- volumetricの用語定義をチーム内で揃える入口資料に向く

## 読むときの注意点
- PDF版はspeaker notes由来の詳細が少ないため、数値・実装判断はPPTX版を優先する

## 検索キーワード

`Volumetric`, `Froxel`, `Frostbite`, `ParticipatingMedia`, `Summary`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `Frostbite PB and unified volumetrics.pdf`
- **イベント**: SIGGRAPH 2015 Advances in Real-Time Rendering
- **発表**: Sebastien Hillaire / Electronic Arts Frostbite
- **注記**: 同名PPTXもSourcesにあるため、本ファイル名へ`__PDF`を付与。

## 目的

Frostbiteの従来volumetricはdistance/height fog、screen-space light shaft、particleに分断されていた。これをphysically basedな participating media modelとして統一し、opaque / transparent / particle / local fog / light / shadowを同一frameworkで扱う。

## Participating Media Parameters

- Absorption `σa`
- Scattering `σs`
- Extinction `σt = σs + σa`
- Albedo `ρ = σs / σt`
- Emissive `σe`
- Phase asymmetry `g`

Artistは `{absorption, scattering}` または `{albedo, extinction}` でauthoring可能。

![Froxel / clip-space volume の概念図（page 12）](./images/frostbite_vol__012_ja.svg)

*図: Froxel / clip-space volume の概念図（page 12） — **原資料の技術内容を基に日本語で再構成***

## Froxel / Clip-Space Volume

Camera frustum aligned 3D textureを使い、world-spaceでのvoxelを **Froxel** と呼ぶ。

Frostbiteは16×16 tileのtiled deferred lightingなので、volume tileをlight tileへalignし、culled light listを再利用。

Default:

- Volume tile: **8×8 pixels**
- Depth slices: **64**

![Participating Media voxelization / V-Buffer（page 16）](./images/frostbite_vol__016_ja.svg)

*図: Participating Media voxelization / V-Buffer（page 16） — **原資料の技術内容を基に日本語で再構成***

## V-Buffer

Participating mediaをclip-space volumeへvoxelize。

| Texture | Format |
|---|---|
| Scattering RGB + Extinction | RGBA16F |
| Emissive RGB + Phase g | RGBA16F |

Depth fog / Height fog / Local fog volume / density textureを同じ表現へ集約する。

## Froxel Lighting

Froxelごとに1 sampleで:

- indirect SH probe
- Sun + cascaded shadow map
- local lights
- regular shadow map
- volumetric shadow map

を評価。

Tile light listを再利用し、materialにscatteringが無ければlocal-light loop自体をskipできる。

![Temporal volumetric integration（page 21）](./images/frostbite_vol__021_ja.svg)

*図: Temporal volumetric integration（page 21） — **原資料の技術内容を基に日本語で再構成***

## Temporal Integration

1 sample/froxelではaliasingが出るためtemporal accumulation。

- Halton jitter
- view ray上のsample offsetをframeごとに変更
- material / lighting sampleを同じoffsetでjitter
- Previous scattering/extinctionをreproject
- Currentを約5% blend
- Exponential Moving Average
- Previous frustum外はhistory skip

課題はanimated fog/lightのtrail、multiple intersecting volume、velocity reprojectionなど。

## Energy-Conservative Final Integration

単純にsliceごとにscatteringを加算してからtransmittanceを掛けるとenergy conservationを満たさない。

1 froxel内でscattered light `S` を一定とみなし、extinction `σt` によるtransmittanceをdepth `D` に沿ってanalytic integrationする。

```text
∫[0,D] exp(-σt x) S dx
= S(1 - exp(-σt D)) / σt
```

これによりthick mediaやlarge depth sliceでのlight leakingも改善。

## Validation

Mitsuba path tracerをsingle scattering / same exposure条件へ合わせて比較し、phase `g=0` / `g=0.9`等で近い結果を確認。

![PS4 900p performance breakdown（page 35）](./images/frostbite_vol__035_ja.svg)

*図: PS4 900p performance breakdown（page 35） — **原資料の技術内容を基に日本語で再構成***

## PS4 900p Performance

64 depth slices。

| Stage | 8×8 | 16×16 |
|---|---:|---:|
| PM voxelization | 0.45 ms | 0.15 ms |
| Light scattering | 2.00 ms | 0.50 ms |
| Final accumulation | 0.40 ms | 0.08 ms |
| Fog apply | +0.1 ms | +0.1 ms |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8 light scattering内訳:

- Local lights: 1.1 ms
- Sun: +0.5 ms
- Temporal integration: +0.4 ms

## Volumetric Shadow Maps

Camera周辺へ3-level cascaded extinction clipmapを作り、out-of-view casterもvoxelize。

Lightごとに3D transmittance textureを持ち、Spotはperspective、他は適切なprojectionを利用。Atlas化してbindingを集約。

Opaque / Particle / Participating Mediaすべて同じlight shadow pipelineでsampleする。

## Particle Voxelization

Particleもextinction volumeへvoxelize。

- Default: trilinear
- High Quality: particle sphereが覆うvoxelを広く更新

Intermediate UINT volumeへ `InterlockedAdd`。`extinction=1.0`を2048uへmapし、最後にFloat16 volumeへconvert/add。

PS4例:

- Spot volumetric shadow map: **0.04 ms**
- Point: **0.14 ms**
- 1K particles default voxelization: **0.03 ms**
- High quality: **0.25 ms**

Coarse cascadeほど同じparticleが同一voxelへ重複writeしやすいため、voxel volumeでextinctionをnormalizeし **extinction conservative** にする。

## その他

- Sun/particle high-quality interaction: Fourier Opacity Maps
- Physically-based Sky / Atmosphere: Elek 2009ベースを改良
- Production例: Mirror’s Edge Catalyst、Need for Speed、Mass Effect Andromeda

## Knowledge Library 向け要点

- 現代的volumetric fogの基礎形である **Froxel + Temporal Integration + analytic transmittance integration** がまとまっている。
- Light culling結果をvolume lightingと共有することが重要。
- Extinctionを保持してから最後にanalytic integrationするとenergy conservationとtemporal stabilityを両立しやすい。
- Volumetric shadowをlighting共通systemへ統合するとopaque/particle/fog間のinteractionを統一できる。
- Particle voxelizationはatomic accumulationとcascadeごとのextinction normalizationが鍵。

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
