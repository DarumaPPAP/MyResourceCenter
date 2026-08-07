# Real-Time Subsurface Scattering via Hybrid ReSTIR-Path-Tracing and Diffusion

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: SSS, ReSTIR, PathTracing, Diffusion, SkinRendering
level: algorithm / implementation
engine: General
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- ReSTIR Path Tracingとdiffusionを組み合わせたreal-time SSS
- single/multiple scatteringをコストに応じて分担する考え方
- artist-facing material parametersとphysical modelの接続

## 実装・設計へ持ち帰るポイント
- SSSは全距離を同一手法で解かず、近距離の複雑なtransportと遠距離diffusionを分担する
- reservoir reuseはsample効率を上げるがtemporal stabilityまで含めて評価する
- skin/hair/clothなどmaterialごとに許容できる近似を明確化する

## 読むときの注意点
- ReSTIR系はhistory rejectionとdisocclusion時のnoiseが重要
- diffusion approximationはthin geometryや高異方性mediaで誤差が出やすい

## 検索キーワード

`SSS`, `ReSTIR`, `PathTracing`, `Diffusion`, `SkinRendering`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


- **原資料**: `sss-siggraph-2025-advances-published.pptx`
- **講演者**: Tianyi “Tanki” Zhang / Eugene d’Eon
- **Renderer**: Omniverse RTX Renderer / NVIDIA RTX Character Rendering
- **変換方針**: 本文・speaker notesを日本語化。`BSSRDF`、`ReSTIR`、`BSDF`、`Henyey-Greenstein`、数式/識別子は英語表記を維持。

## 1. 目的

リアルタイムSSS（Subsurface Scattering）で、従来のscreen-space diffusion profileよりもgeometryの厚み・曲率を正しく反映しつつ、offline random walk path tracingへ近い品質を得る。

提案法は次のHybrid構成。

1. **Zero scattering / Single scattering**: Ray Tracingで明示的に計算
2. **Higher-order multiple scattering**: Diffusion Profileで高速近似
3. Sampling品質向上にspecialized `ReSTIR`を利用可能

Skin、wax、marble、candy、semi-translucent materialなどを対象とする。

## 2. SSSの物理

SSSはsolid geometryを境界とするhomogeneous participating volume内のlight transportとみなせる。

- Absorption coefficient: `σ_a`
- Scattering coefficient: `σ_s`
- Extinction: `σ_t = σ_a + σ_s`
- Anisotropy: `g`
- SSS内部Emissionは通常0としてsurface側へ含める

光はsurface transmission BSDFを通ってobject内部へ入り、volume scatteringを繰り返して別地点から出る。

Ground Truthはrandom walkで、scattering distanceとdirectionを繰り返しMonte Carlo samplingする。

## 3. Artist向けMaterial Parameters

Renderer内部では`σ_t`, `σ_s`, `g`等が必要だが、artistには直感的ではない。

そのためcolorとMean Free Path（MFP）のような高位parameterからvolume coefficientへ変換する。

- 小さいMFP: dense material、reflection寄り
- 大きいMFP: lightが深く進み、translucent感が強い

Kulla/Conty系のmappingを利用し、surface color + scattering distanceからsingle-scattering albedo等へ変換する。

## 4. Diffusion Profileとは

Diffusion ProfileはBSSRDFの一種で、volume random walkを直接解かず、surface上で「entry pointから距離`r`離れた場所へどれだけenergyが出るか」を1D radial profileとして扱う。

Burley Diffusion ProfileはMonte Carlo simulation + curve fittingにより作られる。

想定:

- semi-infinite surface
- flat
- homogeneous
- infinitely thick

この仮定がよく成立するskin/wax/stone等では高速かつ高品質。

### 失敗条件

- geometryがthin
- 強いcurvature
- mean free pathがgeometry scaleに対して大きい
- back sideからenergyが抜ける

このときProfileは実geometryを知らないため、過剰にblur/bleedする。

## 5. 核となる観察

Random Walkをbounce数ごとに見ると、典型的なassetでは**0 bounce + 1 scatterが重要なdetail/directionalityを大きく支配**する。

一方、高次multiple scatteringが支配するmaterialは局所的にdense/softで、Diffusion approximationと相性が良い場合が多い。

そこで:

> Geometry依存性が強い最初のscatterだけ正確にPath Traceし、高次scatterはDiffusionへ任せる。

![Single / Multiple Scatteringを分離するHybrid SSS Pipeline](./images/sss__hybrid_pipeline_reconstructed_ja.svg)

*図: Single / Multiple Scatteringを分離するHybrid SSS Pipeline — **原資料の技術内容を基に日本語で再構成***

## 6. Single Scatteringの分離

Volume Rendering EquationをSSS向けに、

- **Scattering term**: exactly one scattering
- **Boundary term**: zero scattering / through transmission

へ分ける。

Boundary termはanalyticに扱えるため、Monte Carloが必要なのはsingle-scattering側。

Homogeneous volumeではBeer-Lambertによりtransmittanceがexponential distributionになるため、scattering distance`t`をinverse transform samplingできる。

さらにrayがgeometryを抜ける距離`d`が既知なら、sampling domainを`[0,d]`へrenormalizeして、volume外sampleを捨てるvarianceを減らせる。

Directionは`Henyey-Greenstein phase function`をimportance sampleする。

## 7. Single Scattering Routine

Transmission event後に:

1. Entry transmission BSDFをsampleし内部rayを生成。
2. opposite surfaceまでtraceしexit distance `d0`を取得。
3. Zero-scatter boundary contributionを評価。
4. `[0,d0]`上でsingle scatter distance`t0`をsample。
5. Scatter pointでphase functionをsample。
6. 新directionへray trace。
7. 次のboundaryまでdistance`d1`を取得。
8. sampled distanceがboundary前ならmultiple scattering側なのでこのroutineでは除外。
9. boundaryまでscatter無しで到達するcaseではexit transmission BSDF + light samplingを評価。

Ray orderingは、distanceを先にsampleして`TMax`を短縮する低cost版と、先にinfinite rayで`d1`を正確に取得してvarianceを下げる版のtrade-offがある。

## 8. Diffusionをそのまま足すとDouble Countする

通常Burley Diffusion Profileは**single + multiple scatteringすべて**を含む。

そのためexplicit single scatteringへBurley profileをそのまま加算するとsingle scatterを二重計上し、oversaturated/brightになる。

### Multiple-Scattering-Only Profile

Energy conservationから:

```text
Full Diffusion Profile
= Single Scattering Profile
+ Higher-order Multiple Scattering Profile
```

なので、

```text
Multiple-only = Full Burley - Single-scattering profile
```

とする。

Burley profileをsingle-scattering albedo `α`の関数へ変換し、Taylor seriesの1次係数としてsingle-scattering componentを解析的に取り出す。必要なsurface albedoとのmappingは独自Monte Carlo simulationでfitしている。

## 9. Geometry-aware Heuristic Blending

Multiple-only profileへ修正しても、Diffusionのsemi-infinite/flat assumption自体は残る。

そこでsurface normal derivativeをgeometry flatnessのproxyとして利用。

- Normal variation小: flat/thickとみなしDiffusionを信頼
- Normal variation大: thin/curved featureの可能性が高いためDiffusion contributionを低減

Ear、leaf、thin slabなどでover-scatteringを抑える。

これは完全なgeometry thickness判定ではなくperformance-oriented heuristic。

![ReSTIRによる内部Ray Direction reuse](./images/sss__restir_reconstructed_ja.svg)

*図: ReSTIRによる内部Ray Direction reuse — **原資料の技術内容を基に日本語で再構成***

## 10. ReSTIRによる内部Ray Directionの改善

Single scatteringではvolumeへ入るrefraction directionの選び方がvarianceへ直結する。

重要要因:

- Radiance strength `L`
- Scattering / exit distance `t`

提案ではboundary term自体をRIS target `p_hat`として使う。

### 特徴

- Reservoirへtransmission direction sampleを入れる
- temporal reuse
- screen-space 3×3程度のspatial reuse
- Reservoir weightをそのままestimatorに利用可能
- targetと評価式がcancelするため、通常なら再評価に必要な追加geometry rayを省ける

Constant overheadは概ね**1 boundary ray / frame**で、1 sampleでもnoiseを大きく低減できた。

## 11. Irradiance / Radiance Estimationは既存Pipelineを再利用可能

Algorithm自体はlighting systemを固定しない。

候補:

- LTC irradiance + ratio shadow estimator
- sample-based many-light lighting
- 1 sample Monte Carlo: `sampledRadiance * cosWeight / lightSamplePdf`
- ReSTIR
- Screen-space cache
- Probe cache
- Hash Grid cache

つまりunderlying light samplerが改善されるほどSSS品質も改善する。

![Hybrid ReSTIR SSSのPerformance snapshot](./images/sss__performance_reconstructed_ja.svg)

*図: Hybrid ReSTIR SSSのPerformance snapshot — **原資料の技術内容を基に日本語で再構成***

## 12. Performance

講演例:

- 1080p
- DLAA
- RTX 5090
- 13.74M triangles
- 7M groom
- main path-tracing kernel: **2.38 ms**

SSS vertexあたり概ね:

- 4 ray casts
- うち2 shadow rays

処理にはPrimary Hit、NEE shadow、Diffusion Profile geometry sample、single-scattering内部ray、shadow sampling等が含まれる。

Reflection GIは最大8 bounceまで許容したsceneもあり、glasses越しface SSSやcornea/choroidのlayered geometryも同一path-tracing frameworkで扱える。

## 13. Limitations

### Diffusion由来のColor Mismatch

複雑なlayered materialでは、Burley profile生成時のmaterial assumptionと一致しない。

例:

- Diffuse Transmission + Specular Reflection
- incoming direction-dependent transmission weight

この場合ground truthと色がずれる。

### Medium-density Material

極端にdenseならDiffusionがよく効き、sparseならsingle scatteringが支配するが、中間密度では高次scatterをDiffusionだけで補うと一部energy/color bleedが不足する場合がある。

## 14. 実装上の補足

- `float3 σ_t`からdistance samplingする場合はchannel CDFを構築
- Single-scattering albedoをdemodulateするとdetail保持に有効
- Open-source vendor-agnostic implementationはNVIDIA RTX Character Rendering SDKで提供

## 15. 主要ポイント

- Real-time SSSの最大の難所は**geometry-aware transport**。
- Diffusion Profileは高速だがgeometry thicknessを知らない。
- Zero/Single scatterだけray tracingすることで、thin featureやtransmission detailを大きく改善できる。
- Burley Profileをそのまま併用するとsingle scatteringをdouble countするため、multiple-only profileへ変換する必要がある。
- ReSTIRはvolume内部direction samplingにも応用でき、少数rayでvarianceを削減できる。
- 完全random walkではなく「必要なorderだけ正確に解き、残りを近似する」のがreal-time向けの核心。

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
