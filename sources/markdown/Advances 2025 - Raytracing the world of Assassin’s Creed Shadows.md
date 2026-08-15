# Ray Tracing the World of Assassin’s Creed Shadows

> **Source-faithful rebuild** of `Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf`  
> SIGGRAPH 2025 — Advances in Real-Time Rendering in Games / Ubisoft Montréal  
> Speakers: **Luc Leblanc** (Technical Lead Rendering) / **Melino Conte** (Team Lead Rendering)  
> Engine: **Anvil / Assassin’s Creed Shadows**  
> Primary source coverage: **141 / 141 pages reviewed**

## 0. Source fidelity policy

このKnowledge Noteは旧MarkdownではなくGoogle Drive上の原PDFを正本として再構築した。原資料の順序を維持し、数値・式・platform差・source自身が明示するlimitationを優先する。section dividerは隣接sectionへ統合し、visual comparisonだけのpageは比較意図を本文で保持する。p8はvideo placeholderのみで固有技術情報がないため明示的に省略する。

---

## 1. Scalability — fully dynamic RTGIが必要になった理由（p1–9）

AC Shadowsはsystemic large-scale open worldで、lightingに対しdynamic time of day、**14 unique weather states**とtransition、**4 seasons**が同時に影響する。time of dayは11 key framesを持ち、seasonはmaterial・weather effect・TODにも影響するため、offline baked solutionの組み合わせ爆発が問題になる。

Uniform probe distributionをそのままスケールした場合の原資料比較：

| Title | Area | Probe distance | Baked key frames | Bake time | Disc size |
|---|---:|---:|---:|---:|---:|
| AC Unity | 4 km² | 0.5 m | 4 | 4 days | 15 GB |
| AC Syndicate | 6 km² | 1 m | 9 | 3 days | 9 GB |
| AC Origins* | 256 km² | 1 m | 11 | 156 days | 468 GB |
| AC Shadows* | 256 km² | 1 m | 44 | 624 days | ~1.9 TB |
| AC Shadows | 256 km² | 0.5–2 m | 33 | 5 days | 10 GB |

`*` はuniform probe distributionを使った場合のextrapolation。実際のShadows baked GIではspring/summerを同一GIにするなどの妥協もある。

GIの世代は **Open World Irradiance Volumes (Unity 2014) → Large Scale Sparse GI (Origins 2017) → Ray-traced Diffuse and Specular (Shadows 2025)** と進化した。Shadowsではfully dynamic ray-traced diffuse/specular GIを導入し、platform/modeごとにBaked Diffuse / Ray-traced Diffuse、SSR / dynamic cubemap / relightable local cubemap / Ray-traced Specularを組み合わせる。

---

## 2. Algorithm overview（p10–26）

原資料が明示するprevious workは McGuire 2019 DDGI、Achard 2019 Metro Exodus、Majercik et al. 2021 DDGI Resampling、Zhdan 2021 Reblur、Koshlo/Kuenlin 2024 Snowdrop、Lopez 2025 AC Shadows rendering。

基本systemは **per-pixel ray tracing + probe volumeをsecondary-hit GI cacheとして使用**する構成。

1. camera viewをrasterizeしG-buffer + direct lightingを生成。
2. pixelごとにBRDF依存のrandom directionを選択。diffuse/specularは別pass。
3. 最初にscreen-space ray marching。
4. hitしなければcoarse BVHへworld-space ray。
5. secondary hitでsun + local lightsのdirect lighting。
6. secondary-hit indirect diffuseをcamera周辺probe volumeから評価。
7. nearest 8 probesをinterpolate。
8. noisy resultをdenoise。

screen-spaceを先に使うのはconsoleでraymarchの方が速い場合があること、RT用BVHが速度優先のcoarse representationで全objectを含まないこと、self-intersection/raster-only detailを回収するため。

Probe側はsphereを覆う方向へrayをcastし、direct lightingとprevious-frame probe volume由来のindirect diffuseを計算してmulti-bounce化する。raw radianceをconvolveしてfiltered radiance cacheを作り、diffuse BRDF convolutionでirradiance cacheを生成する。filtered radianceはgeometry miss時fallbackにも使う。

---

## 3. Ray Tracing Scene Description（p27–34）

![RT Scene Description](images/ac_shadows__028_ja.svg)

### Geometry — speed over precision

RT sceneはraster sceneより意図的にcoarse。

- low LODを積極利用。
- vertex animationなし。
- skinningなし。characterはBVHに含めない。
- moving vegetationなし。
- small vegetation / clutterをcull。
- terrainはplayer周辺でdynamic streaming。
- BVH quality/culling distanceで負荷調整。

hit後fetchを減らすためper-triangle dataをbakeする。sourceは**1回の4×32-bit fetch**でtriangle dataを取得すると説明し、face normal 32-bitと`3×32-bit` packed UV vertices（各32-bitに16-bit U + 16-bit V）を保持する。

### Materials

RTではraster shaderごとのmaterialではなくunified representationを使用し、inline ray tracingを可能にする。

```text
instanceDataID = ray.CommittedInstanceID + ray.CommittedGeometryIndex
materialID = instanceData[instanceDataID]
```

- average material PBR constants
- complex materialはtexture atlasへbake
- tri-planar対応
- season color LUT
- bindless albedo/alpha texture
- terrain用world-space texture atlas

Opaque materialはPBR textureのaverage/last mipを使う。Alpha-test materialはalpha-weighted averageに加え、mesh triangleをalpha textureへ投影してaverage opacityを求める。このopacityはstochastic opaque hit選択、またはgeometryをscaleしてfully opaque approximationを作るために利用する。

Vegetationはseason index、season LUT、2-channel alpha textureを使う。Redはleaves fallen/winter、Greenはleaves present。sourceは**8 season values（各season start/end）**を持つと説明する。

### Runtime BVH update

毎frame、streamingに応じinstances add/remove、dynamic transform、terrain patchを更新。camera基準でfixed distance + solid-angle threshold cullingを行い、instance数が多いためtime-sliceする。full scene cullingは1秒未満。**TLASはasync queueで毎frame rebuild**。

---

## 4. Probe Volume（p35–52）

![Probe Volume Buffers](images/ac_shadows__037_ja.svg)

### Volume definition

- **5 cascades**
- cascadeごと **16×16×8**
- total **10,240 probes**
- camera追従 + forward 3D offset
- **2 m–32 m spacing**
- largest grid **512 m**
- toroidal addressing: `index = (position / probeSize) % numGridElements`

per-probe metadataはworld-space offset、sun/sky average luminance、local-light average luminance、lighting scale、indoor/disabled/half-resolution flags。

### Buffers / memory

probe dataはoctahedral encodingのtexture atlas。

| Buffer | Resolution | Source memory accounting |
|---|---:|---:|
| G-buffer | 20×20 | 14 B/pixel, **55 MB** |
| Visibility | 10×10 + border = 12×12 | 2 B/pixel, **2.8 MB** |
| Radiance cache | 10×10 + border = 12×12 | 8 B/pixel, **11 MB** |
| Irradiance | 5×5 + border = 7×7 | 8 B/pixel, **3.8 MB** |

10,240 probesで**73 MB total**。G-bufferを保持することでlight on/off時にrayを再castせずrelightingできる。

### Update types / probe selection

全probe毎frame更新はしない。

1. full update / full resolution
2. full update / quarter resolution — tracing cost **up to 40% reduction**
3. lighting + convolution only — cached G-buffer reuse

budgetはstandard **1024 probes/frame**、60fps mode/lower platformは**512 probes/frame**。

3-step selection：

1. new probes — full update, quarter resolution、通常12.5%未満だが0–50%まで変動。
2. G-buffer full update — cascade round-robin、remaining budgetの約16%。
3. lighting-only —残りをround-robin。cameraが急移動していなければ約80–84%。

各probeはlightingを約**3 times/sec**、full updateを約**2 secごと**。camera movementが大きすぎる場合cascade disable可能。

### Initialization / G-buffer / sun shadow

updated probeはindoor/outdoor classify、terrain test、terrain直下なら上へmove、深すぎればdisable。cave/basementのindoor volume内はunder-terrainでもdisableしない。

G-buffer traceはtexel centerから行いjitter/temporal accumulationなし。ray max distanceはcascade size依存。back-facing triangle countを記録し、relocation不能かつback-face過多ならdisable。

sun shadowはまずcamera周辺secondary shadow map、範囲外でfaceがsun向きならshadow ray、最後にcloud shadowsを合成。

### Lighting scale / hit-miss split

非選択probeもsun/sky変化に追随させるため、new/previous average luminanceを比較して**probe固有lighting scaleだけ**更新する。

lightingはhit/miss 2passへ分割。atlas coordinateは`x | (y << 16)`で32-bit encode。classification込みで**約20% cost reduction**。

Hit = Sun + local lights + previous-frame irradiance probe。Miss = radiance probe、volume外なら**8×8 sky approximation texture**。

### Convolution

Visibilityはaverage depth/average depth²を使うvariance shadow map。source式：

```text
depth = min(depth / (probeSpacing * sqrt(3)), 1)
```

border texelを複製しhardware bilinear filteringを可能にする。

Radiance/Irradiance convolutionではsky visibility、average local-light luminance、average luminanceも生成し、`lightingScale = 1 / avgLuminance`。source noteでは外光から洞窟までexposure extremeが概ね**-16～+16**。

compute optimization：LDSへradianceをloadし、bilinear filteringでsample readを4分の1にしてconvolutionを**4× speed-up**。10×10 radiance + 5×5 irradiance = 125 threadsを128へround。radiance lobeは：

```text
pow(saturate((cos - 0.75) / (1 - 0.75)), 4)
```

最後にinside geometry / near geometry probeをrelocateし、不可能ならdisable。

---

## 5. Per-pixel Indirect Diffuse（p53–63）

### Tracing

- **1 ray/pixel at quarter resolution**
- cosine distribution
- trace rangeはcascade probe range ×2
- cameraから遠いほどmax ray distanceを伸ばす
- screen-space raymarch → BVH fallback

source example：**13% skipped / 38% Screen RT only / 49% World RT**。

BVHへ移るのはscreen外、depth threshold超過、translucent materialでscreen geometry裏へ進む場合など。world traceはscreen raymarchのlast valid positionから開始し、self-intersection対策のminimum start distanceは**0.05 m**。hit positionは同seedからray directionを再生成できるため、packed material/normal/**hit distance**だけ保持する。

### Lighting

Hit：sun + local lights、simplified shading、CSM/secondary shadow/ray/full-shadow fallback。CSMはscreen-visible hitのみvalid扱いし、shadow map外ではfull-lightよりfull-shadowを選んでleakを避ける。Indirectは8-probe irradiance interpolation。

Miss：volume内ならfiltered radiance probe、外ならsky approximation。

### SH encoding / denoising / upscale

radianceはlast-frame exposureでscaleし、YCoCg spherical harmonicsへencode。

- order 1 for Y
- order 0 for Co/Cg
- 6×8-bit + 16-bit magnitude = **64-bit**
- hit distance **16-bit**（RTAO、reprojection、filter size用）

Denoiserはmodified **Modular Snowdrop Denoiser (MSD)**、NVIDIA NRDに類似。Spatial filtering / temporal filtering / history fix / disocclusion filtering / stabilizationを行う。

quarter→fullはbilateral upscale。SHをhigh-res normalで再評価する。p61–63のRaw Radiance → Denoised Irradiance → Denoised SH比較では、SHによりlightingのdirectionality/detailが増えることを示す。

---

## 6. Per-pixel Indirect Specular（p64–79）

元はpost-launch予定だったがlaunch delayに合わせて前倒し。total 3 months allocation、first iteration after 3 weeks。slide summaryでは2 months implementation + 1 month QA。optimization timeはほぼなく、diffuse algorithmをbaseにvisual quality優先でspecializeした。

- quarter/half/full supported
- shipped **half resolution**（half width × full height）
- GGX visible-normal-distribution-function importance sampling
- ray lengthはroughness依存：`maxDist * (1 - roughness² + 0.1)`
- waterはroughness/normal filtering
- raymarching = linear step + binary search + secant

### Ray skipping

diffuse passのSHを利用し、high roughnessやreflection directionから離れるrayをcast/lightせずSH評価へ置換。casting+lightingを**20–30% reduction**。

### Alpha/material quality

diffuse用opaque vegetation approximationはmirror reflectionで目立つため、specularではalpha textureを評価し**max 4 any-hit calls**。hit pointをscreenへreprojectし、差が小さい場合G-buffer materialを利用する。high-endでは必要に応じsun shadow ray。

### Lighting miss / far fallback

probe interpolationはlighting evaluationの約半分。nearest probe weightが高ければ1 probeだけを使い、そうでなければ8-probe interpolation。sourceはinterpolation timeを**more than half**削減しvisual differenceなしとする。

missing far geometryにはdynamic cubemapをfallbackとして使う。**128×128 / 1 face per frame**、terrain/sky/clouds/far entitiesを含む。waterではscreen-space trace rangeも調整。

### Fog / demodulation / denoising

specularはsimplified fog one-step integrationを追加しnear fogは評価しない。

NRD-style BRDF demodulation：

```text
radiance * BRDF / preIntegratedBRDF
Denoise(radianceDeMod) * preIntegratedBRDF
```

さらにhigh-intensity noise対策として：

```text
compressedRadiance = radiance * pow(maxRadiance, exp - 1.0)
exp = 0.625
```

Reinhard `x/(1+x)`はhighlightを圧縮しすぎたため不採用。specular専用denoise passではreprojection変更とfirefly removalを追加する。

---

## 7. Alpha-tested Materials（p80–89）

alpha-tested vegetationはtexture fetch + any-hit divergenceが高コスト。

| Method | Source result |
|---|---|
| Reference alpha sampling | baseline / most expensive |
| Limit any-hit n=2 | **85% cost**, occlusion bias |
| Limit any-hit n=4 | **90% cost**, specularで使用 |
| Dithering average opacity | performance gainなし |
| Dithering + n=2 | **82% cost** |
| Opaque approximation | **60% cost**, referenceに近い |

最終diffuse solutionはaverage opacityに応じtriangleをscaleしfully opaque intersectionにする。sourceはreferenceに近くalmost half costとする一方、**introduced biasは分析していない**と明示する。p87–89はReference / alpha-test n=2 / opaque approximationのvisual comparison。

---

## 8. Translucency（p90–95）

対象はpaper doors/windows、foliageなどの**thin translucency**。

Secondary hit directはfront/back両面を評価し、backface normalはinverted normal。Indirectはnearest 8 probesをfront/backへ分類し、それぞれのnormalでirradianceを評価してsum。

Primary rayではtranslucencyに応じてfront/backを確率選択：

```text
backFaceProbability = t / (1 + t)
```

backface ray時はscreen-space tracingをskipし、PDFでrebalance。SH encodingではfront-facing directionとして扱うためbackface directionをflipする。

---

## 9. Light Leaks（p96–110）

### Direct leak

原因はCSMからculledされたoccluder、limited range、thin wall/bias不足。

Secondary shadow map：

- **1k×1k**
- **128 m coverage / 64 m from camera**
- **4×4 tiles**
- **16-frame time-sliced update**
- probe lightingではgather4 min + aggressive filtering bias

両shadow map外はdiffuse/probe側でshadowed扱い。high-end specularではshadow rayを追加し、source costは**PC +0.1 ms / PS5 Pro +0.3–0.4 ms**。

### Indirect leak

secondary hitの8-probe interpolationでoutdoor probeがindoorへ混入する。probe VSM resolution、outdoor/indoor luminance差、thin wall/cornerとsingle viewpointが主因。

query positionにはview direction / sampling direction / inverse-ray direction offsetを使い、DDGI Resampling由来のinverse-ray offsetはtrace distanceのhalfまで。weightはwrap shading directional weight → variance shadow-map visibility → small-weight crush（<0.2）→ trilinear interpolation。

それでも完全には解決しないため、baked GI由来のplane listでprobe/secondary-hitをindoor/outdoor classifyしsame classificationだけを使用。cavesではGI blocker meshも使う。

Probe AOは：

```text
relativeHitDist = hitDistance / gridSpacing
irradiance *= saturate(relativeHitDist * scale + bias)
```

probe spacingより短いhitをmicro-occlusion欠落とみなし補正する。

---

## 10. Occlusion（p111–118）

source visual sequenceは **Denoised Diffuse GI → + Probe AO → + RTAO → + GTAO → complete solution**。

RTAOはdenoiserから得るper-pixel AOで、SSAOに近いartistic occlusion。GTAOはJimenez & Wu 2016を参照し、filteringやBVH missing objectsで失われたmicro-detailを補うよう調整。最終的に**Probe AO + RTAO + GTAO**を積層する。

---

## 11. Noise（p119–124）

- translucent lightのopaque surfaceへのbleed対策としてmaterial ID maskをspatial filterに利用。
- long/infinite rayはinteriorのsmall openingでnoiseが強いのでshorter ray + radiance cache fallback。precision/detailとstability/performanceのtrade-off。
- nearest probe spacingは2 mのためhigh-frequency detailは失われる。
- engineのmotion vectorsが2Dでdepthを持たずdisocclusion validationが難しい。
- character disocclusionはextra Poisson spatial filtering **8/16 samples**。
- vegetationはnormal weightを外しtemporal criteriaをrelax、reprojection searchを**4 → 16 pixels**。

---

## 12. Performance（p125–131）

![GPU Timings](images/ac_shadows__129_ja.svg)

### BVH statistics — Xbox Series X typical urban scene

- **2k+ BLAS**
- **30k+ TLAS instances**
- **300 MB BLAS data**
- **20 MB TLAS data**
- around **320 MB total**

### Probe update timings

Quality 30fps on consoles。16% of updated probes are traced。

| Stage | PS5 1024 | PS5 Pro 1024 | XSX 1024 | XSS 512 | RTX4070 512 |
|---|---:|---:|---:|---:|---:|
| G-buffer update | 0.35 | 0.20 | 0.26 | 0.32 | 0.12 |
| Sun shadows | 0.20 | 0.13 | 0.12 | 0.18 | 0.30 |
| Lighting update | 0.49 | 0.26 | 0.35 | 0.46 | 0.44 |
| Lighting convolution | 0.06 | 0.04 | 0.07 | 0.07 | 0.06 |
| Probe relocation | 0.11 | 0.09 | 0.12 | 0.09 | 0.05 |
| Total (No Async) | **1.24** | **0.66** | **0.92** | **1.12** | **0.97** |

source parentheses totalsは `(0.91)/(0.60)/(0.78)/(0.88)/(0.42)`。

### Diffuse GI — quarter resolution

PS5/PS5 Pro/XSX/RTX4070は1440p、XSSは900p。

| Stage | PS5 | PS5 Pro | XSX | XSS | RTX4070 |
|---|---:|---:|---:|---:|---:|
| SS tracing | 0.61 | 0.29 | 0.49 | 0.38 | 0.27 |
| WS tracing | 1.13 | 0.49 | 0.88 | 1.04 | 0.55* |
| Lighting | 3.34 | 1.23 | 2.03 | 2.52 | 0.97 |
| Denoising | 2.04 | 1.24 | 1.58 | 1.28 | 0.86 |
| Total (No Async) | **7.12** | **3.25** | **4.98** | **5.22** | **2.65** |

source parentheses totalsは `(4.58)/(2.48)/(3.75)/(3.19)/(1.90)`。

### Specular GI — half resolution

| Stage | PS5 Pro 1440p | RTX4070 1440p |
|---|---:|---:|
| Tracing | 0.99 | 0.70 |
| Lighting | 0.80 | 0.92 |
| Denoising | 1.98 | 1.60 |
| Total | **3.77** | **3.22** |

source configurationではSpecular RTはPS5 Pro quality 30fpsとPC。

---

## 13. Limitations（p132–133）

### Implementation

1. baked/RTの**two GI systems**をshipするproduction cost。
2. simplified RT material作成がmanual labor。
3. BVH外objectにはAOがない。
4. RT world qualityがplatform-fixedでruntime LODなし。
5. 2D motion vectorsによりdisocclusionが増える。

### Algorithm

1. uniform probe cascadesはcoverage/precisionを上げると高コスト。
2. probe interpolationはleak-proofではない。
3. raster geometryとBVH geometry差がself-intersection/occlusion disparityを生む。
4. complex caseはnoiseが残る。frame upscaler/再denoiseとの相互作用もある。

---

## 14. Future Work（p134）

1. BVH construction/material simplificationのautomation。
2. lower platformsへscaleし、将来的にbaked techniqueを減らす。
3. importance sampling、surface probes、sparse cascadesでnoise/leakを減らす。
4. better/faster denoising。sourceはcurrent denoising costがpassの**almost half**とする。

AC Shadows時点ではXbox Series S RTGIはmemory constraint上当初想定外で、次titleでは全platform supportを目標としている。

---

## 15. Results / Extra（p135–141）

p135はQuestions。p136–140はBaked GI / RTGI / RTGI with Specularのvisual comparisonで、sourceの主張はRTGIでlighting detailが増え、baked resultよりlighting value smearingが減ること。数値的優劣は追加推定しない。

p141はprobe convolution outputのboundary texel書き込み。5×5 logical dataにborderを足して7×7とし、hardware bilinear filteringを使う処理の補足code slide。

---

## 16. Source-order system summary

```text
Raster GBuffer
  -> random diffuse/specular ray
  -> screen-space trace
  -> world-space BVH fallback
  -> secondary-hit direct light
  -> probe-volume cached indirect
  -> SH/radiance output
  -> denoise
  -> upscale

Probe Volume
  -> cascaded toroidal grids
  -> partial probe selection
  -> GBuffer trace/cache
  -> direct + recursive indirect lighting
  -> radiance/irradiance convolution
  -> relocation
  -> lighting scale

Production hardening
  -> coarse BVH + simplified materials
  -> alpha-test approximation / capped any-hit
  -> thin translucency
  -> secondary shadow map
  -> probe visibility/indoor classification
  -> Probe AO + RTAO + GTAO
  -> material/disocclusion-aware denoising
```

## 17. Source fidelity notes

- 本文にないUnity/Unrealへの一般化はしていない。
- sourceの「visual differenceなし」「close to reference」等はsource claimとしてのみ保持。
- opaque alpha-test approximationのbiasはsource自身が未分析と明記している。
- timingはsourceのplatform/mode/test resolutionに限定。
- sourceのtypo/page-numberずれは意味を変えない範囲で正規化した。
