# Hemispherical Lighting Insights — Call of Duty Production Lessons

> **Source-faithful rebuild**  
> Primary Source: `SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`  
> Google Drive ID: `1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw`  
> Source format: PDF exported from Keynote  
> Source units: **66 PDF pages**  
> Source size: **49,258,808 bytes**  
> Visual review: **66 / 66 pages**  
> Presenter notes: **notes are baked into each PDF page layout; no separate notes stream**  
> Speaker: **Thomas Roughton / Activision Central Tech**  
> Related technical memo shown in source: **Hemispherical Lighting Insights, ATVI-TR-24-01** — Thomas Roughton, Peter-Pike Sloan, Ari Silvennoinen, Peter Shirley.

## Source boundary

この文書は、上記Primary Source PDFの内容だけを講演順に再構築したもの。2024年講演時点のCall of Duty production context、数式、比較結果、実装判断、制約を保持し、現在のCall of Duty engineや他engineへ一般化・更新していない。PDFは「Presentation Notes」形式で、各ページの上段にslide、下段に話者説明が埋め込まれているため、その説明もSource本文として統合した。

## 1. 講演の目的とProduction Context — pp.1–6

講演の中心は、Call of Dutyのsecondary lighting pipelineで得られた4つの知見である。

1. 既存runtime lightmap formatを変えずに、**encoding / solveを改善してlightmap品質を上げる**。
2. lightmap blendingのための新しいhemispherical lighting model、**HHD (Hemisphere and Highlight Direction)**。
3. quadratic SHへ高速に**hemispherical occlusion**を適用する方法。
4. runtime AOが持つvisibility coneをSHへ直接適用する**cone occlusion**。

Call of Dutyは、low-end mobileからcurrent-generation console、高frame-rate PCまで幅広いhardwareを対象とし、dense indoor sceneからWarzone級の大規模sceneまで扱う。このため講演では、単一の最高品質手法ではなく、**同じlighting systemをplatform range全体へscaleさせる**ことが前提になっている。

Baked lightingは、primary diffuseとsecondary diffuseを分離して扱う。secondary diffuse側の主要sourceとして、sourceは次を示す。

- **Lightmaps** — static surface向け。
- **Light Grid** — dynamic object向けvolumetric lighting。
- **Surface Light Probes** — lightmap parameterizationが難しいsurface向け。

## 2. Spherical HarmonicsとLeast-Squares — pp.7–13

### 2.1 線形基底として考える

SourceはSHをいきなり公式として導入せず、まず一般のlinear basis approximationとして説明する。signal `f(ω)` をbasis vector `A(ω)` とcoefficient `a` で

\[
f(\omega) \approx a^T A(\omega)
\]

と近似し、squared errorを最小化する。derivativeを0にすると、basis同士のinner productからなる**Gram matrix**が現れ、

\[
a = G^{-1}\int_\Omega A(\omega) f(\omega)\,d\omega
\]

というleast-squares solveになる。

### 2.2 SHの性質

Spherical Harmonicsはsphere上でorthonormalなので、sphere全体に対するGram matrixはidentityになり、係数取得が単純になる。Sourceはrenderingでよく使うband構造を次のように整理する。

- `L0` — constant / DC。
- `L1`まで — **linear SH / SH2**、4 coefficients。
- `L2`まで — **quadratic SH / SH3**、9 coefficients。

SHはlinear basisなのでblendingしやすく、rotationally invariantで、zonal harmonicとのclosed-form convolutionを持つ。一方でcoefficient数が増えることはmemory costになるため、lightmap runtime formatではより小さいdirectional modelが有用になる。

## 3. LightmapsとDirectional Lighting Model — pp.14–21

### 3.1 Scalar lightmapだけではnormal mapへ対応できない

Lightmapは低周波のirradianceをtextureへ保存できるが、scalar irradianceだけではsurface normalが変化してもlighting responseが変化しない。normal mapを含む高周波geometric detailへ対応するには、hemisphere内の任意normal方向でirradianceを評価できる**directional lightmap**が必要になる。

SourceはAmbient Cube、Spherical Harmonics、H-Basis、AHDなど複数のdirectional lighting modelを例示し、Call of Dutyで重視する条件を「compact」「simple」「efficient」としている。

### 3.2 AHD — Ambient and Highlight Direction

AHDはambient term `C_a` とdirectional term `C_d` / direction `d` を使う。

\[
I(n)=C_a+\max(n\cdot d,0)C_d
\]

SourceはAHDがQuake III: Arena、The Last of Us、Activision titlesなどで長く使われた理由を、simple / efficient / good qualityと説明する。

しかしAHDは**nonlinear lighting model**であり、係数をlightmapへ直接保存してtexel間でblendするとfiltering artifactやovershootが起きる。Sourceの例では、hemisphere normal方向のirradiance — **IrradZ** — が両endpointより明るくなる。

### 3.3 IrradZ encoding

2018年のIrradZ encodingでは、AHDの`C_a`,`C_d`を直接保存せず、次を保存・interpolateする。

- scalar irradiance **`I_z`**
- ambient weight **`w_a`**（luminance）
- highlight direction **`d`**（octahedral encoding）

AHD parameterはruntimeで再構築し、`I_z`をinvariantに保つ。これによりinterpolation artifactを抑え、hemisphere / vertex normalでの値をexactに維持する。Sourceはblock encoding込みで**2.5 bytes per texel**と述べる。

## 4. Hemispherical OcclusionからHHDへ — pp.22–28

### 4.1 Constant ambient radianceはconstant irradianceではない

AHDにconstant ambient lightingをencodeするとき、単純に`C_a=ambient`, `C_d=0`とするのは正しくない。surface normalがhemisphere normalから傾くほど、lower hemisphereがsurfaceに遮られ、irradianceはedgeへ向かって減少する。Sourceはこれを**hemispherical occlusion**として示す。

constant ambient radianceに対するoptimal AHDは、

- `C_a = 1/2`
- `C_d = 1/2`
- `d = n_v`（vertex / hemisphere normal）

となり、結果は

\[
I(n)=\frac{1+n\cdot n_v}{2}
\]

という**hemisphere light**そのものになる。

一方、ambient + 横向きdirectional lightのような環境ではAHDにexact solutionがない。Sourceの例では、constant ambient=1、+X directionalを加えたケースのIrradZ-constrained solveで `C_a=0.1191`、`d=[0.3346,0,0.9424]` となるが、Source自身が **No exact solution!** としている。

### 4.2 HHD — Hemisphere and Highlight Direction

この不整合を解くため、ambient termをhemisphere lightへ置き換える。

\[
I(n)=\frac{1+n_v\cdot n}{2}C_a+\max(n\cdot d,0)C_d
\]

これが**HHD (Hemisphere and Highlight Direction)**。既存IrradZの`I_z`,`w_a`,`d`をそのまま利用でき、constant ambient + directional lightのようなケースを自然に表現できる。

![HHD model](images/hemisphere__hhd_model_reconstructed_ja.svg)

### 4.3 IrradZ self-bounce

Sourceはhemisphere lightをsurface self-bounceのcheap approximationにも使う。visible hemisphereのirradianceがhemisphere lightなら、反対側で遮られる量は

\[
1-\frac{1+n_v\cdot n}{2}
\]

であり、material albedo `α` とIrradZを使って

\[
\alpha I_z\left(\frac{1-n_v\cdot n}{2}\right)
\]

をreflected self-bounceとして加える。高albedo materialで見た目に差が出るcheap adjustmentで、SourceはEnlightenのradiosityでも同様のtrickが使われたと説明する。

## 5. IrradZ / HHDをQuadratic SHから最適化する — pp.29–39

### 5.1 3 parameterを別々に解く

Bakeではradianceがquadratic SHで保持される。HHD reconstructionには3種類のunknownがある。

- `I_z` — hemisphere normal irradiance
- `w_a` — hemisphere lightとdirectional lightのlinear blend weight
- `d` — highlight direction

Sourceは各parameterを別の方法で求める。

- `I_z`: bakeで直接sampleするか、irradiance SHからreconstruct。
- `w_a`: **linear least-squares**。
- `d`: nonlinearなので**search**。

`d`はoptimal linear directionを初期値にし、irradianceがlow-frequencyでerror functionもwell-behavedなため、theta方向にgolden-section searchを行う。必要ならphiをouter loopでsearchし、各phiでminimum thetaを求める。

### 5.2 SphereではなくHemisphere上でerrorを最小化する

重要な修正はGram matrix。評価対象はsurface hemisphereなのにsphere全体のGram matrixを使うと、lower hemisphere — runtimeで見ない領域 — のerrorまで減らそうとしてqualityを浪費する。

したがって

\[
G_{\Omega+}=\int_{\Omega+}Y(\omega)Y^T(\omega)d\omega
\]

という**hemispherical Gram matrix**でleast-squaresを行う。

Source exampleではAHD irradiance reconstruction errorが

- spherical Gram: **RMSE 0.0473464**
- hemispherical Gram: **RMSE 0.0165971**

まで改善する。

### 5.3 Optimal linear directionもそのままでは使えない

HHDをlinear SHへprojectすると、linear bandのZ componentにhemisphere lightのenergyが混ざる。このため、SH linear bandから得る「optimal linear direction」はhemisphere normal側へ引かれ、directional lightが十分grazingにならない。Sourceはこれを**highlight direction is polluted by the hemisphere light**と説明する。

そのためhighlight directionをsearchし、hemispherical errorで評価する。SourceのRGB RMSE comparison:

| Encoding strategy | R | G | B |
|---|---:|---:|---:|
| Optimal linear direction + spherical error | 3.795 | 4.874 | 5.159 |
| Searched direction + hemispherical error | **1.514** | **1.805** | **1.597** |

このexampleではreconstruction errorを半分以下にしている。

![Hemispherical least-squares](images/hemisphere__least_squares_reconstructed_ja.svg)

### 5.4 HHDは常にAHDよりaccurateではない

Sourceはここを明確に限定している。5 environment probeの比較では、AHD / HHDのRMSEはmixedであり、どちらか一方が常に勝つわけではない。

| Probe | AHD RMSE | HHD RMSE |
|---|---:|---:|
| Vienna Garage | 0.0865 | **0.0567** |
| Hallstatt | **0.0866** | 0.1003 |
| Linz | **0.0102** | 0.0136 |
| Schoenbrunn | 0.0241 | **0.0205** |
| Wells | **0.0857** | 0.0933 |

HHDへswitchする最大のproduction reasonはstatic solve accuracyではなく、次の**blending**にある。

## 6. Dynamic LightsetsとHHD Blending — pp.40–44

Call of Dutyはlight on/off、door open/closedなど複数のlighting stateを持ち、複数lightmapをruntime lighting sampleの前段でblendして**1枚のlightmap**へまとめるdynamic lightset systemを持つ。

HHD自体もnonlinearなので、`C_a`,`C_d`,`d`を直接blendするのは良くない。Sourceの解は:

1. HHDを**linear SH**へprojectする。
2. linear SH coefficientをblendする。
3. blended linear SHからHHDへ戻す。

HHDとlinear SHは同じnumber of free parametersで、hemispherical dataならlinear SHからHHDをcheapにsolveできる。`I_z`をlinear bandから取得し、ambient colourをquadratic equationで解き、残差からdirectional colour / highlight directionを求める。

steep normalでは特に差が大きく、diverging directional lightのenergyをhemisphere lightへ移すことでhighlight directionをgrazingのまま保ちやすい。

## 7. SHへHemispherical Occlusionを掛ける — pp.45–54

### 7.1 なぜ必要か

Volumetric light gridやsurface probeはSHを使う。normal directionにSH irradianceを再構築するだけでは、normal mapがsurface hemisphereの裏側を向いたときにlower hemisphereのlightが漏れ、surfaceがglowして見える。

必要なのは、irradianceへconvertする前にradianceからlower hemisphereを切り落とす**hemisphere multiply**。

### 7.2 Quadratic SHのfull rotationは高価

hemisphere multiplyはtangent spaceのhemispherical Gram matrixを掛けることと等価だが、source lightingはworld-space。quadratic SHをsurface frameへrotateするのは重く、Sourceはfull quadratic SH rotationを**57 multiplications/FMAs [Hable14]**と記載する。

そこでquadratic SH inputから必要な**linear SH outputだけを直接world-spaceで抽出**する。constant term、linear bandのzonal / tangent components、quadratic bandのprojected componentsをoriented frameで計算することで、full rotationを避ける。

![SH hemisphere occlusion](images/hemisphere__sh_occlusion_reconstructed_ja.svg)

### 7.3 Low-end path: Vertex Shader → HHD

low-end platformでは:

1. vertex shaderでSH gridをsample。
2. quadratic SH → linear SH hemisphere multiply。
3. linear SH → luminance HHD solve。
4. `I_z`とworld-space `C_d d`をpixel shaderへ送る。
5. pixel shaderでHHDをnormal mapに対してevaluate。

これによりnormal map variationを残しながらlighting costを抑える。

### 7.4 High-end path: HLSH

higher-endではpixel shader内で直接multiplyする。Sourceはlinear SHのscaled variantとして**HLSH**を導入する。

\[
I(n)=I_z n_z + C_a(1-n_z)+c_xn_x+c_yn_y
\]

basisは

\[
HLSH(x,y,z)=[z,1-z,x,y]
\]

で、`z` basisのweightをIrradZに固定する。quadratic SHからHLSHへのprojectionは先のoptimized hemisphere multiplyと同じquadratic componentsを使えるため、world-spaceで処理できる。

HLSHはfull quadratic hemisphere multiplyのskewを一部失うが、IrradZ constraintによりhemisphere normalはexactで、Sourceはvisualにかなり近く、ringingも弱いとする。実装codeはSourceが示すShaderToyにも公開されている。

## 8. Runtime AOをVisibility ConeとしてSHへ掛ける — pp.55–63

### 8.1 AO scalarではなくconeを使う

Runtime AOはscalar occlusionだけでなく、average unoccluded directionを持つ。Sourceはこれを**visibility cone**として扱う。

sphere light / coneからのcosine-weighted visibility関係を使い、cone angle `α`を

\[
\cos(\alpha)=\frac{1-visibility}{\cos(\theta)}
\]

として求める。過去のbent normalだけを使う方法より、spherical lighting自体へvisibility coneをmultiplyした方がdirectional informationを保てる。

### 8.2 Hemisphere Gram matrixをCone Gram matrixへ一般化

hemisphere multiplyはthetaを`0..π/2`でintegrateする。これを`0..α`へ変更するとcone integralのGram matrix `G_α`が得られる。matrix componentはhemisphere multiplyと同じ構造で、coefficientだけが`cos(α)`のpolynomialになる。

つまり、先のoptimized hemisphere multiply / HLSH projectionを、`cosAlpha` parameter付きで**cone multiply**へ一般化できる。

![AO visibility-cone multiply](images/hemisphere__ao_cone_reconstructed_ja.svg)

### 8.3 Sourceのvisual conclusion

Source comparisonは段階的に示される。

- **No Occlusion**: normal map越しに強いlight leakage。
- **Hemisphere Occlusion**: 大半のleakを除去するが、局所的なunrealistic glowが残る。
- **AO Scale**: irradianceへAO scalarを掛けるだけではleakが戻る/単なるcorner darkeningに見える。
- **AO Cone Occlusion**: lighting directionを保ったまま遮蔽し、lightmapped wallとの統合、monitor/crate背後のgrounding shadow、back panelの馴染みが改善。

Sourceはcone centreをmultiply normalとして使う。cone centreがhemisphere normalから外れるほどapproximation accuracyは落ちるが、HLSHはwell behavedでvisual objectionは小さい、と限定している。

## 9. Conclusions — pp.64–66

Sourceのtakeawaysは次の通り。

- **Hemispherical occlusion is important.** Normal mapをglowさせない。
- linear basisとleast-squaresはlighting representation設計に有効。
- functionがhemisphere上にあるなら、**errorもhemisphere上で計算する**。
- 可能なら**linear spaceでblendする**。
- SHを使うなら、HLSHのcone / hemisphere multiplyはvisual qualityを低costで改善できる。

p.65はQ&A区切りで新しいtechnical factはない。p.66のReferencesはSourceの引用関係を保持するためPreservation Map上でaccountし、この再構築では本文で使われた`[SS18]`, `[Sloan and Silvennoinen 2020]`, `[JWPJ20]`, `[Snyder96]`, `[Hable14]`等のSource-side reference markersを変更していない。

## Production boundaries retained

- HHDは**AHDより常にsolve errorが低い手法ではない**。production上の主な利点はblending behavior。
- hemispherical Gram matrixの改善値、RGB RMSE、AHD/HHD probe tableはsource-specific testであり一般benchmarkではない。
- low-end vertex shader pathとhigh-end pixel shader/HLSH pathはCall of Duty production strategyとして記録し、他engineの最適解とはしていない。
- AO cone approximationはcone centreがhemisphere normalから外れるほど誤差が増える。
- Sourceは2024年時点のCall of Duty secondary lighting pipelineを説明している。
