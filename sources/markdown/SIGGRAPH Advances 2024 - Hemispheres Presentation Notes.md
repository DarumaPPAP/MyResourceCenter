# Hemispherical Lighting Insights — Call of Duty Production Lessons

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Lighting, BakedLighting, SphericalHarmonics, DirectionalLightmap, CallOfDuty
level: production / lighting
engine: Call of Duty engine
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- hemispherical lightingとSH/directional lightmapのproduction上の使い分け
- baked lightingで方向性と高周波情報をどこまで保持するか
- 見た目とmemory/runtime costを両立する圧縮・近似の考え方

## 実装・設計へ持ち帰るポイント
- GI表現は「係数数」だけでなく、最終BRDFとの再構成相性で評価する
- bake品質とruntime shading costを分離して予算化する
- 方向性情報が必要なmaterialと不要なmaterialを同一表現に押し込まない

## 読むときの注意点
- SH次数を増やせば常に良くなるわけではなく、banding/ringing/memoryとの交換条件がある
- bake assetとruntime shader keywordの不整合は見た目破綻の原因になる

## 検索キーワード

`Lighting`, `BakedLighting`, `SphericalHarmonics`, `DirectionalLightmap`, `CallOfDuty`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`
- **イベント**: SIGGRAPH 2024 Advances in Real-Time Rendering in Games
- **発表**: Thomas Roughton / Activision Central Tech
- **言語**: 日本語訳。数式、SH/HHD/HLSH/IrradZ 等の識別子は英語を維持。

## 目的

Call of Duty の precomputed / secondary lighting pipeline で得られた知見を基に、次を扱う。

1. 既存 runtime format のまま Lightmap encode 品質を改善する方法
2. Lightmap blending に強い **HHD (Hemisphere and Highlight Direction)**
3. Spherical Harmonics（SH）へ高速に hemisphere occlusion を掛ける方法
4. Runtime AO の visibility cone を SH lighting に高速適用する方法

Call of Duty は mobile から current-gen console、high-end PC まで非常に広い性能レンジを持つため、**scalability** が設計の中心にある。

## Baked Lighting の構成

Baked lighting は主に3系統。

- **Lightmaps**: static / parameterization しやすい surface
- **Surface Light Probes**: Lightmap parameterization が難しい object
- **Light Grid**: dynamic object が local probe volume を resample

Light Probe と Lightmap bake の内部表現では Spherical Harmonics が重要になる。

## Spherical Harmonics と Least-Squares

一般の linear basis `A(ω)` で signal `f(ω)` を近似する。

```text
f(ω) ≈ Σ ai Ai(ω)
```

Squared error を最小化すると、basis の Gram matrix `G` を用いて coefficient が求まる。

```text
a = G^-1 ∫ A(ω) f(ω) dω
```

SH は sphere 上で orthonormal なので、sphere 全体なら `G = I`。したがって projection moment がそのまま coefficient になる。

Lighting では通常:

- **SH2 / Linear SH**: 4 coefficients
- **SH3 / Quadratic SH**: 9 coefficients

を使う。

SH は linear basis なので interpolation が安定し、rotation invariant。さらに zonal harmonic との convolution は band ごとの scale に落とせる。Radiance → diffuse irradiance の cosine convolution もこの性質を使う。

## Directional Lightmap

Scalar irradiance lightmap は1 texel に1色の irradiance を持つため、Normal Map による高周波 detail と整合しない。

そのため surface hemisphere 内の方向変化を再構成できる **Directional Lightmap** が必要になる。

代表モデル:

- Ambient Cube
- Spherical Harmonics
- Ambient Dice
- Spherical Gaussians
- H-Basis
- AHD

![Directional Lighting Model / AHD の比較（page 17）](./images/hemisphere__017_ja.svg)

*図: Directional Lighting Model / AHD の比較（page 17） — **原資料の技術内容を基に日本語で再構成***

## AHD — Ambient and Highlight Direction

AHD は ambient term と directional term で irradiance を表す。

```text
I(n) = Ca + max(n · d, 0) Cd
```

軽量で長く実ゲームで使用されてきたが、**nonlinear model** なので parameter を直接補間すると overshoot / filtering artifact が出る。

## IrradZ Encoding

Activision は 2018 年に `IrradZ` encoding を導入。

保持する主な情報:

- `Iz`: vertex / hemisphere normal 方向の scalar irradiance
- `wa`: ambient weight（luminance）
- `d`: highlight direction（octahedral encoding）

AHD parameterそのものではなく `Iz` を補間し、復元時に AHD parameter を作ることで、hemisphere normal の irradiance を invariant に保つ。

Block encoding 込みで **2.5 bytes / texel**。

## Hemisphere Occlusion の重要性

一定 radiance の hemisphere を考えても、normal が vertex normal から傾くほど surface 自身によって見える hemisphere が減り、irradiance は低下する。

そのため単純な constant ambient よりも hemisphere light が物理的挙動に近い。

![HHD の表現とhemisphere encoding（page 26）](./images/hemisphere__026_ja.svg)

*図: HHD の表現とhemisphere encoding（page 26） — **原資料の技術内容を基に日本語で再構成***

## HHD — Hemisphere and Highlight Direction

AHD の ambient を hemisphere light に置き換える。

```text
I(n) = ((1 + nv · n) / 2) Ca + max(n · d, 0) Cd
```

- `nv`: vertex / hemisphere normal
- `Ca`: hemisphere component
- `Cd`, `d`: directional component

これにより「constant ambient + directional light」に対して exact solution を作りやすくなる。

### Self-bounce

HHD の hemisphere model を使うと negative hemisphere 側の occluded energy を推定できる。`IrradZ` と material albedo `α` を使って安価な surface self-bounce を加えられる。

## IrradZ / HHD の最適encode

Bake 側では quadratic SH radiance から HHD を求める。

- `Iz`: bake から直接 sample、または irradiance SH から近似
- `wa`: linear least-squares
- `d`: nonlinear parameter なので search

Highlight direction は SH の L1 だけから取る `optimal linear direction` では不十分。HHD の hemisphere component が L1 の Z 成分を汚染するため、direction が hemisphere normal 側へ寄ってしまう。

そこで direction を search し、`wa` を各候補で解く。

## Spherical Gram Matrix ではなく Hemispherical Gram Matrix

照明評価対象が upper hemisphere だけなら、sphere 全域の error を最小化する必要はない。

資料の例では AHD reconstruction の RMSE が:

- Spherical Gram: **0.0473464**
- Hemispherical Gram: **0.0165971**

まで低下。

別のRGB例でも:

- optimal linear direction + spherical error: `3.795 / 4.874 / 5.159`
- searched direction + hemispherical error: `1.514 / 1.805 / 1.597`

と大幅に改善している。

## HHD の最大の利点 — Blending

Call of Duty では Lightset を runtime で blend する。

例:

- Light ON / OFF
- Door open / closed
- 時間帯・状態差

AHD/HHD は nonlinear なので parameter を直接 blend するとズレる。一方で HHD は **Linear SH と同程度の自由度**を持ち、Linear SH へ投影して blend → HHD へ戻す経路を安価に構成できる。

これにより steep normal でも energy distribution が安定する。

## SH Probe と Normal Map の Light Leak

Dynamic object 等が SH Probe を利用するとき、単純に normal direction の irradiance を reconstruction すると、surface lower hemisphere からの light が混ざり **light leak** を起こす。

本来は radiance SH に hemisphere mask を掛けてから irradiance へ変換する必要がある。

## Quadratic SH → Linear Hemisphere Multiply

Quadratic SH の完全 rotation は比較的高コスト（資料では 57 multiplications/FMAs の例）。そこで output を Linear SH に制限し、world-space のまま必要 component を取り出す最適化を行う。

これにより expensive SH rotation を避けつつ hemisphere occlusion を近似する。

### Low-end path

Vertex Shader:

1. SH Grid sample
2. Hemisphere multiply → Linear SH
3. Linear SH → HHD solve
4. `Iz` / directional component を Pixel Shader へ渡す

Pixel Shader では normal map 方向で HHD を評価。

### High-end path — HLSH

Higher-end では Pixel Shader で直接処理し、**HLSH**（hemisphere 向けに修正した linear basis）へ projection する。

```text
HLSH(x,y,z) = [z, 1-z, x, y]
```

`IrradZ` constraint を維持しつつ quadratic SH input から hemisphere-occluded irradiance を低コストで得る。

資料には `SH_ProjectToHLSHConeMultiplyRGB` の実装例も示され、`cosAlpha = 0` なら hemisphere、値を変えることで cone multiply に拡張できる。

![Hemisphere cone occlusion の見た目比較（page 61）](./images/hemisphere__061_ja.svg)

*図: Hemisphere cone occlusion の見た目比較（page 61） — **原資料の技術内容を基に日本語で再構成***

## Runtime AO を Cone Multiply として統合

AO を scalar multiplier として最後に掛けるだけでは方向性が失われる。代わりに AO の visibility を **cone** として扱い、SH radiance に cone occlusion を掛けてから irradiance を評価する。

これにより:

- normal-map surface の後方から漏れる lighting を抑制
- directional AO と indirect lighting の方向関係が一致
- contact / grounding が改善

## Knowledge Library 向け要点

- SH の least-squares は「評価 domain」を意識する。upper hemisphere だけなら hemispherical Gram matrix が有利。
- AHD は安価だが nonlinear blending が弱い。
- IrradZ は vertex normal 方向の irradiance を invariant にして interpolation artifact を減らす。
- HHD は ambient を hemisphere light へ置換し、blending・hemisphere behavior を改善。
- quadratic SH を毎pixel完全回転する代わりに、world-space で必要成分だけ抽出して Linear SH / HLSH へ落とす。
- Runtime AO は scalar multiply より **visibility cone × SH** として扱う方が directional lighting と整合する。
- Mobile / low-end は per-vertex solve、high-end は per-pixel HLSH といった scalable path が参考になる。

## 関連

- Activision Technical Memo ATVI-TR-24-01 — *Hemispherical Lighting Insights*
- Sloan and Silvennoinen 2018 — IrradZ
- Sloan and Silvennoinen 2020 — dynamic lightmap blending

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
