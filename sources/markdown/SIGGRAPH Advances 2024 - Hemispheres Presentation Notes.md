# Hemispherical Lighting Insights — Call of Duty Production Lessons

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_and_presentation_notes
coverage_status: complete
language: ja
source_id: 1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw
document_id: DOC-1A8C78435C4E
-->

## この資料で分かること

- Call of DutyのBaked Lightingが、Lightmap / Surface Light Probe / Light Gridを使い分けながら、Normal MapへDirectional Lightingを返すために何を保持しているか。
- AHD（Ambient and Highlight Direction）の**非線形Parameterをそのまま補間するとOvershootする**問題と、`IrradZ`を不変量として持つ理由。
- HHD（Hemisphere and Highlight Direction）が、Ambient termをHemisphere Lightへ置き換えることで、より自然なDirectional responseとruntime blendingを成立させる仕組み。
- Spherical HarmonicsからHHDへ近似するとき、Sphere全体ではなく**実際に使うUpper HemisphereをError Domainにする**必要性。
- Dynamic Object向けSH Probeで、Normal Map方向へそのまま評価するとLower HemisphereからLight Leakする問題と、Hemisphere / Cone Multiplyで抑える方法。
- Low-endではVertex ShaderでLuminance HHD、高品質側ではPixel ShaderでHLSHを使う、同じLighting ModelをPerformance Tierへ落とす設計。

## Sourceの位置づけ

本資料はSIGGRAPH 2024 *Advances in Real-Time Rendering in Games* の「Hemispherical Lighting Insights — From the Call of Duty Production Lessons」。Google Driveに保存されている`SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`をPrimary Sourceとする。

講演はActivision Central TechのThomas Roughtonによるもので、Technical Memo `ATVI-TR-24-01` の内容をProduction Renderingの観点から解説している。

Sourceが扱う主題は大きく4つある。

1. 既存Lightmap FormatのままEncodingを改善する。
2. Hemispherical Lighting Modelを使ってLightmap Blendingを改善する。
3. SHへHemisphere Occlusionを安価に適用する。
4. Runtime AOをVisibility ConeとしてDirectional Lightingへ反映する。

## Production Context — Baked Lightingを広いPlatform Rangeへ展開する

Call of Dutyは低性能MobileからCurrent-gen Console、高性能PCまで広いHardware Rangeを対象とする。そのためSourceはLighting Techniqueを「最高品質の1構成」ではなく、複数Performance Tierで成立するものとして説明している。

Secondary Diffuseの大部分はBaked Lightingから供給され、用途によってData Sourceを分ける。

| 対象 | Baked Lighting Source |
|---|---|
| StaticでLightmap ParameterizationしやすいSurface | Lightmap |
| Lightmap Parameterizationが難しいObject | Local Surface Light Probe |
| Dynamic Object | Probe GridからLocal VolumeをResample |

この構成で重要なのは、Baked Lightingを単なるScalar Colorとして保存するだけではNormal Mapの高周波Geometry Detailへ対応できないことである。

## Problem — Scalar IrradianceだけではNormal Mapの方向変化を表現できない

Scalar Irradiance Lightmapは、Surface Hemisphere上のRadianceをCosine-weightedに積分した1色をTexelへ保存する。

概念的には次の形になる。

```text
Ldiffuse = albedo × scalarIrradiance
```

これはRuntime Costが小さく、低周波なGIを保持するには有効である。一方、Normal MapによってPixel NormalがVertex / Geometric Normalから大きく変化しても、Scalar値だけでは「どちらの方向から明るいか」を再構成できない。

そのためDirectional Lightmapでは、Surface Hemisphere内の任意方向へIrradianceを評価できるCompact Directional Modelが必要になる。

![Directional Lightmap Modelの比較](./images/hemisphere__017_ja.svg)

*図: Scalar Irradiance → AHD → IrradZ / HHDへ進む理由。Source-backed reconstructed figure。*

## AHD — Ambient + Highlight Direction

Call of DutyではCompactなDirectional Lightmap ModelとしてAHD（Ambient and Highlight Direction）を利用してきた。

概念的には次の2項でIrradianceを近似する。

```text
I(n) = Ca + max(n · d, 0) Cd
```

- `Ca`: Ambient Color
- `Cd`: Directional / Highlight Color
- `d`: Highlight Direction
- `n`: Shading Normal

少数ParameterでDirectional variationを再現できるためRuntimeには扱いやすい。しかしSourceが強調する問題は、**AHD自体が非線形Lighting Modelである**ことにある。

### AHD Parameterを直接BlendするとOvershootする

Lightmap FilterやLightset BlendではTexel間のParameterを補間する。AHD係数を直接Linear Blendすると、再構成後のIrradianceがEndpointより明るくなるOvershootが起きることがある。

特に問題になるのが、Hemisphere / Vertex Normal方向のIrradianceである。

Sourceではこの値を`IrradZ`、つまり`Iz`として扱う。

## IrradZ — 表現Parameterではなく「守るべき値」を補間する

2018年に公開されたIrradZ Encodingでは、AHDの`Ca`と`Cd`をそのまま保存・補間しない。

代わりに次をLightmap側へ保持する。

- `Iz`: Hemisphere Normal / Local Z方向のScalar Irradiance
- `wa`: Ambient Weight（Luminance）
- `d`: Highlight Direction（Octahedral Encoding）

補間後にAHD Parameterを復元し、再構成時に`Iz`をInvariantとして保つ。

これにより、

- Filtering / BlendingでHemisphere Normal方向の値が勝手に増減しにくい
- Vertex Normal方向のIrradianceをExactに保てる
- その近傍NormalのApproximation Errorも減らせる

という利点を得る。

SourceのProduction FormatではBlock Encodingを使い、IrradZ Lightmap全体を**2.5 bytes / texel**で保持すると説明されている。この値は同講演の具体的Formatに対するものとして扱う。

## HHD — AmbientをHemisphere Lightへ置き換える

AHDの次の問題は表現力である。

Constant Ambient + Directional Lightという単純なLighting Environmentであっても、AHDでは必ずしもExactにIrradianceを表現できない。

そこでAmbient termをConstantではなくHemisphere Lightへ置き換えたのがHHD（Hemisphere and Highlight Direction）。

```text
I(n)
  = ((1 + nv · n) / 2) Ca
  + max(n · d, 0) Cd
```

- `nv`: Vertex / Hemisphere Normal
- `Ca`: Hemisphere Light Color
- `Cd`: Directional Light Color
- `d`: Highlight Direction

Sourceでは、Constant Ambient + Directional Lightの組合せをHHDなら自然に表現できることをMotivationとして示している。

![HHDのData Flow](./images/hemisphere__026_ja.svg)

*図: Hemisphere term、Highlight term、Hemispherical fittingの関係。Source-backed reconstructed figure。*

### Hemisphere Termが持つ意味

Hemisphere LightはVertex Normal側で最大となり、反対側へ向かうほど減衰する。

そのためConstant AmbientよりSurface Orientationへ自然に追従し、Steep NormalでもLighting Directionとの関係を残せる。

### Surface Self-Bounce

SourceはHemisphere LightをSurface Self-Bounceの近似にも利用する。

Visible Hemisphere側のIrradianceがHemisphere Lightで表されるなら、Negative Hemisphere側はその補集合として扱える。さらに既にLightmapから取得できる`IrradZ`とSurface Albedoを使い、Reflected Irradianceを安価に近似する。

これは高Albedo Materialで差が出やすいが、完全な追加Bounce SimulationではなくProduction Approximationとして理解する。

## SH → HHD Encoding — Errorをどこで最小化するか

Bake側では、Lighting Environmentは少数のAmbient / Directional Lightだけではなく、Spherical Harmonicsとして保持された複雑なRadianceになる。

HHDへ落とす際には主に3 Parameterを決める。

| Parameter | Sourceの解法 |
|---|---|
| `Iz` | Bakeから直接Sample、またはIrradiance SHから近似 |
| `wa` | Linear Least-Squares |
| `d` | Nonlinear Search |

### Ambient WeightはHemispherical Gram Matrixで解く

SHはSphere全体ではOrthonormalである。しかしLightmap Surfaceが実際に評価するのはUpper Hemisphereだけである。

Sphere全体のGram Matrixを使ってErrorを最小化すると、Runtimeでは見ないLower HemisphereへApproximation Capacityを使うことになる。

Sourceは**Hemispherical Gram Matrix**を用いて、評価DomainをUpper Hemisphereへ限定する。

講演内の例ではAHD Irradiance Errorが、

| Fitting Domain | RMSE |
|---|---:|
| Spherical Gram | `0.0473464` |
| Hemispherical Gram | `0.0165971` |

となるケースを示している。

この数値は講演内のReference Environmentに対する比較であり、一般的な全SceneのError保証ではない。

### Highlight DirectionはSearchする

`wa`はLinear Parameterだが、Highlight Direction `d`はNonlinear Parameterである。

SourceではIrradianceがLow FrequencyでError Functionが比較的扱いやすいことを利用し、Theta方向についてGolden Section Searchを行い、各Stepで`wa`とErrorを評価する。

過去に使われてきた「Linear SHのL1 BandからOptimal Linear Directionを取る」方法では、HHDのHemisphere termがZ成分へ混ざり、DirectionがHemisphere Normal側へ引っ張られる。

その結果、Grazing側に必要なDirectional Lightが十分傾かず、Round-trip Errorが増える。SourceではSearched Direction + Hemispherical Errorの組合せを採ることでReferenceへ近づくことを示している。

## Runtime Blending — HHDを一度Linear Domainへ戻す

ProductionではTime of DayやLightset Blendなど、Lighting Data同士をRuntimeで混ぜる必要がある。

AHD Parameterを直接Blendすると非線形性による問題が再び起きる。HHDでは、Hemispherical Lightingとして成立する性質を利用し、**Linear SHへ変換してBlendし、そこからHHDへ戻す**ことができる。

SourceではRuntime Solveについて、

1. Linear SHから`Iz`を取得する。
2. Ambient ColorをQuadratic Equationで解く。
3. Ambient分を引いてDirectional Color / Highlight Directionを復元する。

という経路を説明する。

これによりBlend Shaderを比較的軽量に保ちながら、Steep NormalでのDirectional responseを改善できる。

## Dynamic Lighting — SH ProbeをそのままNormal Mapへ評価しない

Lightmapを使えないDynamic Objectは、Probe / Light GridからSpherical Harmonics Lightingを取得する。

ここで別の問題が生まれる。

Quadratic SHはSphere全体のRadianceを表すため、Normal-mapped Normalへ単純評価すると、本来Surfaceで遮られるLower Hemisphere側のLightingが混ざり、Light Leakとして見えることがある。

解決の基本は、

```text
SH Radiance
  ↓ multiply by visible hemisphere
Hemisphere-occluded Radiance
  ↓ cosine / irradiance evaluation
Normal-mapped Irradiance
```

という順番である。

## Efficient Hemisphere Multiply — Quadratic SHを毎Pixel回転しない

Tangent SpaceでHemisphere Multiplyを行う素直な方法では、World SpaceのQuadratic SHをSurfaceごとにRotateする必要がありCostが高い。

Sourceは出力側をLinear SHへ落とすことで、Quadratic SH Rotationを避ける方法を導く。

重要なのは、入力LightingのDirectional Detailをすべて捨てるのではなく、Quadratic SHの必要ComponentからHemisphere-occluded Linear Representationへ直接Projectすることである。

## Performance Tier — Low-endとHigh-endで同じ問題を別の場所で解く

### Low-end: Vertex Shader → Luminance HHD

Low-end Platformでは、

1. Vertex ShaderでSHをSample
2. Hemisphere Multiply
3. Luminance HHDへSolve
4. Pixel ShaderへInterpolation

という経路を採る。

Per-vertex化することでLighting Costを抑えつつ、Scalar Irradianceだけに落とさずNormal Map variationを残す。

### Higher-end: Pixel Shader → HLSH

Higher-endではMultiplyをPixel Shaderで直接行う。

品質を上げるため、SourceはHLSHと呼ぶModified Linear SHを使う。

```text
HLSH(x, y, z) = [ z, 1 - z, x, y ]
```

HLSHではZ方向Weightを`IrradZ`へ拘束する。Quadratic SHのFull Hemisphere Multiplyと比較すると一部Skewは失うが、Hemisphere Normal方向は一致し、Ringingも抑えやすい近似として説明される。

## Runtime AO — Scalar DarkeningではなくVisibility Coneとして扱う

通常のAOはScalar VisibilityとしてIndirect Lightingを暗くすることが多い。

```text
indirect *= AO
```

しかしDirectional LightingへScalarだけを掛けても、どちらの方向が遮蔽されているかは変わらない。そのためNormal Map方向へLower HemisphereのLightingがLeakする問題は残る。

SourceはRuntime AOを**Visibility Cone**として扱い、SH RadianceへCone Multiplyを行う。

![SH LightingへのCone Occlusion](./images/hemisphere__061_ja.svg)

*図: Probe SHを直接評価する場合、Cone Multiplyする場合、Low / High-end Runtime Pathの比較。Source-backed reconstructed figure。*

### Cone Multiply

Hemisphere MultiplyがPolar Angle `0..π/2`の積分なら、Visibility Coneでは積分上限をCone Angle `α`へ変える。

HLSH実装上は`cos(α)`を使い、Source Codeでは`cosAlpha = 0`がHemisphere Caseに対応する。

Coneが狭くなるほどOcclusion Directionalityが強くなる。

SourceではCone CenterをSurface Normalへ合わせる。Cone CenterがHemisphere Normalから外れるとHLSH ApproximationのAccuracyは下がるため、任意方向Coneへ無条件に一般化しない。

### AO Scaleとの違い

Scalar AOは主にCorner Darkeningとして働く。一方Cone MultiplyはDirectional VisibilityをLightingへ反映するため、

- Normal MapによるBack-side Light Leak抑制
- Object接地感
- Wall / Panel間のDirectional consistency

を改善する例が示される。

## Design Decisionとして読む

この講演の価値は「HHDという新しいFormula」だけではない。Production Renderingとしては、各段階で**何をLinearに保ち、何をInvariantとして保ち、どのDomainでErrorを測るか**を明確にしている点が重要である。

| 問題 | 失敗しやすい選択 | Sourceの選択 |
|---|---|---|
| Lightmap interpolation | Nonlinear AHD parameterを直接Blend | `IrradZ`を保持して再構成 |
| Directional model | Constant Ambient + Directionだけ | Hemisphere + Highlight Direction |
| SH fitting | Sphere全体でError最小化 | Upper HemisphereでLeast-Squares |
| Highlight direction | Linear SHから単純抽出 | Nonlinear Search |
| Runtime lightset blend | HHD parameterを直接Blend | Linear SH domainを経由 |
| Probe occlusion | SHをNormalへ直接評価 | Hemisphere Multiply |
| Runtime AO | Scalar multiply | Visibility Cone Multiply |
| Platform scaling | 全Platform同じPixel Cost | Vertex HHD / Pixel HLSHを使い分け |

## Failure Modes / 注意点

### 1. `IrradZ`は万能なLighting Representationではない

`IrradZ`はVertex Normal方向のIrradianceを正確に保持するEncoding Contractであり、全方向をExactに表すものではない。

### 2. HHDもFull SHではない

HHDは非常にCompactなModelであり、複雑なHigh-frequency Lighting Environmentを完全再現するものではない。Source自身もSHからBest Fitを求めている。

### 3. Hemispherical Errorの数値を一般化しない

`0.0473464 → 0.0165971`はSourceのReference Caseである。Scene、Lighting Environment、Encoding条件が変わればErrorも変化する。

### 4. HLSHはQuadratic SH Multiplyの近似

HLSHはFull Quadratic resultのSkewを一部失う。Hemisphere NormalのIrradZをExactに保つ一方、Full SHそのものではない。

### 5. Cone Centerの仮定を守る

SourceのHLSH Cone MultiplyはNormal-centered Coneを前提に説明される。任意方向Visibility ConeへそのままAccuracyを保証していない。

## 実装へ持ち帰る最小原則

1. **補間対象をRepresentation Parameterではなく物理的に守りたい値から決める。**
2. **Runtimeで使わないDomainへError Budgetを使わない。** Surface LightingならUpper Hemisphereを評価する。
3. **Baked DataとNormal Mapを組み合わせるならDirectional Visibilityまで考える。** Scalar AOだけではLeakのDirectionは変わらない。
4. **高品質ModelをそのままLow-endへ持ち込まず、同じInvariantを保つ低Cost RepresentationへProjectする。**
5. **Approximationの前提をData Contractへ含める。** `IrradZ exact`、`normal-centered cone`などを暗黙にしない。

## 情報境界

- 本稿はGoogle Drive原本`SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`のSlide TextとPresentation NotesをPrimary Sourceとして再構成した。
- `2.5 bytes / texel`、RMSE `0.0473464 / 0.0165971`などの数値はSource内の具体的Encoding / Reference Caseへ限定する。
- Low-end / Higher-endのRuntime PathはCall of Duty Production Lessonとして記録し、他Engineや他Platformへ同Costを保証しない。
- HHD / HLSHをUnity、Unreal等へ移植する具体的API設計はこのSourceの範囲外である。
- Technical Memo本文にしか存在しない詳細を、Presentation Notesから確認できないまま補完していない。

## 検索キーワード

`HemisphericalLighting`, `DirectionalLightmap`, `IrradZ`, `AHD`, `HHD`, `HLSH`, `SphericalHarmonics`, `HemisphericalLeastSquares`, `ConeOcclusion`, `AmbientOcclusion`, `CallOfDuty`, `BakedLighting`
