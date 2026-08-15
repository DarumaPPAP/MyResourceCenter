# Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light*

> Primary Source: `AlexanderMueller_Smolder_Siggraph26.pptx`  
> Google Drive ID: `14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe`  
> Speaker: Alexander Mueller — Senior Render Programmer, IO Interactive  
> Source units: **107 slides**  
> Conversion policy: Source-faithful. Slide order, Speaker Notes, rejected approaches, production constraints, measured values, caveats and future-work boundaries are retained.

## 0. この資料の読み方

このMarkdownはSmolderを「完成したアルゴリズムだけ」に圧縮しない。講演は、Glacierでvolumetric effectsを一般的な制作要素として扱うという制作目標から始まり、既存方式の制約、Volumetric Particle案の失敗、Smolder prototype、データ形式、scene integration、production最適化、shipping結果へ進む。以下も同じ順序を守る。

Source内でspeakerが「shippingしたもの」「prototype」「hackyだがpractical」「まだmissing」と分けている境界もそのまま残す。

---

## 1. Smolderの目的 — volumetricsをGlacierのfirst-class citizenへ
**Source slides: 1–7**

Alexander MuellerはIO InteractiveのSenior Render Programmerとして、Glacierと*007 First Light*で使われたreal-time volumetric effect renderer **Smolder** を説明する。

Smolderは単なる煙専用effectではない。sourceが最初に置く目標はworkflowである。

- dynamic gameplay VFXへvolumetricsを広く使う。
- artistsが通常のsystemと同じ感覚でvolumeを配置できるようにする。
- volumetricsをGlacierのfirst-class citizenにする。
- artistがbounds、lighting制限、特定platform向けfallbackを意識しない。
- high-endからlow-endまで同じsystemをscaleさせ、duplicated content authoringを避ける。

GlacierはIO Interactiveのin-house engineで、systemic gameplayとquick iterationを重視する。講演ではrender techそのものより、artistsがtechを使って素早く試せるworkflowを重要な成功条件として繰り返し扱う。

既存のfroxel fog、volumetric clouds、game固有のsmoke systemなどには先行例があるが、今回の要件には、purpose-builtでgenericではない、transparencyなどscene integrationが限定的、lighting integrationが限定的という不足があった。目標は **generic / fully integrated / performant volumetric effects renderer** になる。

---

## 2. Raymarchingの基礎
**Source slides: 8–10**

volume renderingでは主にtransmittanceとscatteringを積分する。primary rayをstepごとに進め、densityをsampleしてoptical depthとtransmittanceを更新する。各step内でdensityがuniformという近似なので、変化が激しいvolumeを粗いstepで進むとunder-sampling errorが生じる。

scatteringにはsample pointへ到達するincoming lightも必要で、naiveには各primary sampleからlight directionへsecondary raymarchしてlight transmittanceを求める。shadowingを含めると急速にcostが増える。primary rayのtransmittanceが0に近づけば、それ以降のsampleは寄与しないためearly outできる。

![Raymarch / lighting cost reconstruction](images/smolder__raymarch_requirements_reconstructed_ja.svg)

---

## 3. Requirements 1 — Full Lighting Integration
**Source slides: 11–13**

### 3.1 Sun

*007 First Light*のsun shadowingは、3 cascadesのCSMがcamera前方 **25 m**、static shadows onlyのscrolling cascadeがcamera周囲 **200 m**、残りをglobal shadow mapが担当する。最大mapは **4 km × 4 km**、global mapはtime-sliced update、scrolling cascadeはmovement時にdirty regionsのみ更新する。

### 3.2 Local Lights

heavy viewでは **150–200 local lights**。講演時点のGlacierにはHitman 2016由来のtile-based light cullingがあり、debug exampleでは1 tileに最大 **60 lights**。point/spot/projector、static/dynamic shadow、projector map、penumbra color等がありregister pressureも高い。

### 3.3 Global Illumination

*007 First Light*のfully real-time DDGI-style GIはirradiance / radiance / depthを **8×8 octahedral textures**へ保持する。3 cascade levels、各level **64×64×16 probes**、spacingは **0.6 m / 1.2 m / 2.4 m+**。surfaceは8 probesをtrilinear interpolateできるが、volumetricsはincoming radianceをsphere上でintegrateする必要があり、non-isotropic phase functionではruntime integration costが発生する。

---

## 4. Requirements 2 — Volumetric Shadows
**Source slides: 14–16**

self-shadowingをnaiveに行うと各primary sampleからshadow rayが必要になる。ray countだけでなくdivergence、cache locality、隣接rayによるdensity sampleの重複が問題になる。environment上へvolume shadowを落とすならsurface pixelごとのshadow rayも必要で、これを全lightsへ適用するのは現実的ではない。artist workflow上、baked volumetric shadowsにも依存したくない。

---

## 5. Requirements 3–5 — Scene Integration / Placement / Scaling
**Source slides: 17–20**

opaqueはper-pixel depthまでraymarchを止めればよいがdepth discontinuity周辺にはper-pixel accuracyが必要。transparencyとvolumeがoverlapするとvolume→transparentとtransparent→volumeの相互occlusionがあり、さらにvolumetric fogも同じtransmittance chainへ入る。

overlapping volume supportも必須。各sampleをvolume object spaceへtransformしてOBB testするだけではvolume数×sample数のcostとfalse positiveが増える。empty spaceをskipし、pixelにvolume overlapがなければraymarch自体を始めないことが望ましい。

performance rangeはhigh-end **RTX 5090**からlow-end examples **Switch 2 / Steam Deck / Xbox Series S / GTX 1660 / RX 5700**。同じcontent/systemを使い、lower-end fallback用のduplicated authoringを避ける。また高速移動/near-camera effectに対してmotion vector不足のheavy temporal filteringはghostingを起こしやすい。

---

## 6. Froxel Fog / Transparency / MBOIT baseline
**Source slides: 21–25**

Glacierのvolumetric fogはfrustum-aligned froxel gridを使う。sourceの例は **8×8 / 12×12 / 16×16 pixels per froxel**、depth **64 / 96 / 128**、scattering+transmittance **R16G16B16A16**、cubic lookup。

transparencyはCPU sorting dependencyを外すためOITを使い、GlacierではMoment-Based OIT。**6 moments + 0th moment、各32-bit、224 bits/pixel**。16-bit momentsも試したがartifactが目立ちすぎて採用しなかった。generation passとresolve passへ分けるこの構造が後半のscene integrationに繋がる。

---

## 7. Attempt 1 — Volumetric Particles
**Source slides: 26–33**

最初の案はvolumetricsをtransparencyに近いものとして扱うこと。existing GPU particle systemをbaseにし、compute shaderでsoftware rasterization、**1 pixel/thread**、sphere falloffからanalytical transmittance/scattering、mipsでparticle sizeをscaleし、momentsを足してmipをflattenする。linear filterではartifactが出たためcubic filterを使う。

しかしsourceはこの案を成功例として扱わない。systemが複雑、performance scalingが疑わしい、shadow rendering costが高い、desired qualityへ届かない、artist authoringが難しい。最終的にsampling-based rendererを持たないこと自体がartistを制限すると判断しraymarchingへ戻る。

![Attempt 1 → Attempt 2 decision](images/smolder__attempts_reconstructed_ja.svg)

---

## 8. Attempt 2 — Smolder prototype
**Source slides: 34–38**

二つ目の案がSmolderのbase。3D volumeをraymarchしlighting/shadows/scene integrationをproduction rendererへ組み込む。

Early prototype measurement（shipping値ではない）:

| Hardware | Shadow texture | 1080p |
|---|---:|---:|
| RTX 3050 Ti laptop | **20–30 μs / shadow texture** | **0.7 ms** |
| RX 7900 XTX | **10 μs / shadow texture** | **90 μs** |

slide 38でsourceが強調するのは **Tech Art approved**。artist workflowへ通せる見通しが得られたことが次段階への判断材料になった。

---

## 9. Early Glacier integration
**Source slides: 39–47**

prototypeをGlacierへ入れ、dynamic shadows、projectors、spot lights、depth testing、omni lights、volumetric shadowsを統合する。

Moment Shadowsは0th + 4 power moments、**16 bits/moment**、one R16 + one R16G16B16A16、total **80 bits/texel**、resolution **64×64–1024×1024**（example 128×128）。

transparent shadow samplingはまず0th momentだけを読み、contributionなしならearly out、必要時だけ残りmomentsを読む。bilinear、PCFなし。regular shadowと併存する場合でもsourceではvolumetric側sampling costをregular shadow sampleのおよそ **30%**としている。

---

## 10. 007 smoke gadgetとproduction scope
**Source slides: 48–49**

existing smoke gadgetのvisual/integration問題がSmolder production化の契機。timelineは **March 2025 request → June 2025 reveal trailer → September 2025 State of Play → March 2026 release予定からMay 2026へ移動**。

riskと時間の都合から最初のscopeはpre-baked simulations + smoke gadgetへ限定し、real-time fluid simulationまで同時にshippingすることは避けた。これはslide 105のfuture workにも残る。

---

## 11. OpenVDB / NanoVDB評価
**Source slides: 50–52**

NanoVDBはsource上 **約半日**でintegrationでき、wide feature setやcompact formatsが魅力だった。しかしruntime register usage/performanceがtargetに合わず、custom runtime formatへ進む。

---

## 12. Custom Runtime Format
**Source slides: 53–62**

![Smolder runtime format](images/smolder__runtime_format_reconstructed_ja.svg)

Resource Header → Smolder Header → Frame Headers → Frame Data。Smolder headerはframe count / voxel size / bounding box。Frame headerはdata offset/size、brick count、frame bbox、bitmask/indirection/occlusion grids、brick metadata/data offsetsを持つ。

一段のsparse brick gridを使い、logical brick **4×4×4 voxels**、indirectionは **16-bit**、`0xFFFF`=empty、上限 **65,535 bricks/frame**。Speaker Notesではartistがこのlimitに達した例があり32-bit化がfuture候補。

occupancy bitmaskは1 bit/brick、one `uint32` = **4×4×2 bricks**。Amanatides & Woo型traversalでempty-space skippingする。GI occlusionは **1 byte / 8×8×8 bricks**、uniform random samplesからoffline生成。

brick metadataはmin/max **2 bytes**。shipping densityは **4 bits/voxel**。2 bits/voxelも試したがdetail/shadow qualityが悪化した。Slide 62のlogical 4³ brickにpositive-direction borderを追加し、Notesではstored brickは実際 **5×5×5**、in-brick trilinear filteringのためmemoryを使うと補足する。

---

## 13. Hello Smolder — artist adoption
**Source slides: 63–66**

最初の007 integrationはsmoke gadget置換に留まらず、Tech Artがset dressing/gameplay/cinematic等へ試し始める契機になった。slides 64–66のearly Tech Art testsはrendererを単機能smoke techに固定しなかったことで用途が広がるproduction progressionを示す。

---

## 14. Overlapping Volumes & Segments
**Source slides: 67–72**

wave-based処理でthreadgroup **8×8 or 8×4 pixels**、Wave64 supportに応じてpermutationを選ぶ。segment cullingは **2 segments/volume、up to 4 volumes/wave**。

wave outputは `uint32 = 8 × 4-bit segment bitmasks`、**8 float16 segment depths**、`uint32 wave volume bitmask`。occupancy bitmaskでempty-space skippingするが、volume内部のさらに細かいempty skippingはこの段階ではない。intersectionsは`WaveActiveBallot`を使うrank sort、source名 **CuteSort** で順序化する。

![Overlapping volume segments](images/smolder__segments_reconstructed_ja.svg)

---

## 15. OIT & Volumetric Fog Integration
**Source slides: 73–79**

理想はtransparent/fog/Smolderを共通transmittance frameworkのgenerate/resolveへ分離すること。しかしSmolder raymarchは高価でworkを重複できない。slides 75–76は「そのまま理想形にしたか？」へ明確に **Nope** と答える。既存pipeline rebuild risk、refraction/blur等のinteractionがあり、完全統一modelは採らなかった。

OIT transmittanceをSmolderのevery stepでresolveすると **約20% higher sample cost**。

Slide 77のshipping-oriented pipeline:

1. fog transmittance/integrationを計算しopaqueへapply。
2. blur/refraction。
3. transparent moments生成。
4. Smolder raymarchでlocal Smolder momentsを保持。
5. reasonably opaqueになったintegration depthをblue-noise jitter付きで保存。
6. そのdepthまでのpartial fogを一旦remove（scattering subtract / partial transmittance divide）。
7. Smolder transmittanceを適用しpartial fogを戻す。
8. depth位置でfog + transparent transmittanceをSmolderへ適用。
9. Smolder momentsをOITへ追加。
10. OIT resolve。

source自身がperfect solutionとはせず、hacky/pragmatic production integrationとして扱う。

![OIT / fog integration pipeline](images/smolder__integration_pipeline_reconstructed_ja.svg)

---

## 16. Global Illumination integration
**Source slide: 80**

GIはraymarch loop前にvolumeごとにprefetchしてLDSへ保持、up to **4 visible volumes/wave**。

Wave64: 4 volumes、**16 threads/volume**、8 probes、**2 threads/probe**、2 directions sampled。Wave32: 4 volumes、**8 threads/volume**、8 probes、**1 thread/probe**、2 directions（2 samples/thread）。local weighting後per-volume `WaveActiveSum`。

---

## 17. Clustered Lighting
**Source slide: 81**

旧tile-based lightingをclustered lightingへ移行。context-specific light bitmasksとneighbor depth clustersのORで候補を絞る。source exampleは **7–8 lights/cluster**。

---

## 18. Shadow Culling / Async Compute
**Source slides: 82–84**

lightsをview frustum → type/flags → visible Smolder overlapでcull。volumetric shadowはworld lightsでdefault enabled、artistが明示disableする。多くのareaで関連shadow lightsは **約10–20**。

shadow renderingはcompute-onlyでcurrent GPU frame data dependencyを持たずasync computeへ置く。consoleではgraphics stallを避けてthrottleし空きslotへ入れる。speakerの“basically free(™)”はoverlap可能な条件での表現でabsolute zero costではない。

---

## 19. TAA / Upscaler integration
**Source slides: 85–86**

per-pixel blue-noise depth jitterを使う。FSR3はreactive maskが必要でlow transmittanceほどreactiveを強める。DLSS observationsはE/F okay、J/K ghosting、L okay、M great、dedicated Smolder inputsなし。upgraded PSSRはout-of-boxで良好。これらはsource当時のspecific observationsで一般rankingにしない。

---

## 20. Performance optimization
**Source slides: 87–94**

source captureではsampling costの **80–85%がlighting**。near-cameraではperspectiveでsampling densityが上がる。

quarter-resolution spatial renderingはqualityが悪く、per-pixel TAA blue-noise patternもblock化してghosting/artifactが出たためreject。

Adaptive Sampling Groupsはdensity/depth/OIT/fog integrationをper-pixelのまま維持し、lightingだけを4×4 groupでfull/half/quarterへ下げる。Notesではhalfは **4 samples shared**、quarterは **16 pixels shared**。first versionにはartifact/TAA問題が残ったため、group samplesをLDSへ置き、per-pixel blue-noise-jittered depthに基づいてtwo shared samplesをinterpolateする。heavy smoke gadget caseで **最大~50% savings**。knobsはadaptive group starting sizeとthresholds。

![Adaptive sampling](images/smolder__adaptive_performance_reconstructed_ja.svg)

---

## 21. Custom Format Mips
**Source slides: 95–96**

individual framesをstreamできないため一部animationで総memoryが数百MBになり得る。Series S向けにpackerでhalf-res versionを生成し、animation memoryを **約80–85%削減**。Series S/Xはresourceを共有するので両mipをdiscに置きload時に選択。lowest PC presetでもhalf-resを使い **6 GB VRAM min spec**へ合わせる。これはrender resolutionではなくvolume resource representationのscaling。

---

## 22. What we shipped — visuals
**Source slides: 97–100**

shipping game内の複数Smolder examples。単一hero effectではなく、environment/action/gameplay contextへ通常componentとして使われたことを示す。

---

## 23. Performance Numbers
**Source slides: 101–103**

Source condition: **PS5 Equivalent Settings**。**Async shadow cost excluded**。

| Scene | RTX 3060 @1080p | RX 6700 XT @1080p | RTX 5060 Ti DLSS Quality @1080p (720p) | RTX 5060 Ti @1080p | RTX 5060 Ti @4K |
|---|---:|---:|---:|---:|---:|
| 1 | **1.230 ms** | **0.775 ms** | **0.367 ms** | **0.637 ms** | **2.410 ms** |
| 2 | **1.080 ms** | **0.642 ms** | **0.299 ms** | **0.630 ms** | **2.010 ms** |
| Heavy 3 | **3.462 ms** | **1.970 ms** | **1.020 ms** | **1.820 ms** | **7.160 ms** |

sourceはAMD cards/consolesが比較的強い理由としてcollaborative wave codeのWave64 benefitを挙げる。一方culling inefficiencyも少しありWave32側にはoptimization余地がある可能性を示す。5060Tiのresolution scalingはpixel sample countに概ね沿い、DRSに有利と説明される。

![Shipping performance summary](images/smolder__performance_reconstructed_ja.svg)

---

## 24. What we shipped — goals achieved
**Source slide: 104**

core goalsとしてgeneric volumetric renderer、lighting/shadows/game scene integration、Xbox Series S / Steam Deck / low-end PC **GTX 1660 / RX 5700**まで同じsystemでscale、player-placed effects、game内 **450+ volumes**、artist adoptionを挙げる。

Speaker Notes上Switch 2版はこの時点でreleasedとはされないため「Switch 2へshipping済み」としない。またfirst versionで一部scenarioはさらにperformance workが必要とする。

---

## 25. What’s missing — shipping版の境界
**Source slide: 105**

future/missingとして、more performance optimizations、near rendering、mipsの拡張、SDF empty-space skipping、FP16、individual frame streaming、better high-end quality scaling、real-time fluid simulation、**full integration with OIT and volumetric fog**、more artist tools、color/emissive、per-volume phase、volumetric materialsが残る。

したがってslides 73–79のcurrent integrationは実用的だがideal full unificationではない。この境界を超えてshipping capabilityへ昇格させない。

---

## 26. Credits
**Source slides: 106–107**

slide 106はMartin Bjarke Kragh Nielsen、Asger Meldgaardほかteamへのshoutouts。slide 107は`Thank You! / Q&A Time`のみで独立technical factがないためPreservation Mapでは`omitted-with-reason`。closing contextはここで保持する。

---

## 27. Source-faithful takeaway

```text
Artist workflow requirements
        ↓
Lighting / shadows / transparency / overlap / low-end constraints
        ↓
Attempt 1: Volumetric Particles — rejected
        ↓
Attempt 2: Smolder raymarcher
        ↓
Custom sparse runtime representation
        ↓
Wave overlap / GI / clustered lighting / async shadows
        ↓
Pragmatic OIT + Fog integration
        ↓
Adaptive lighting sampling + resource mips
        ↓
One production system from low-end to high-end
```

production lessonはquality、integration、artist freedom、memory、GPU wave behavior、low-end scalingを別問題として解かず、同じauthoring systemを維持する一つのrenderer architectureとして扱うこと。ただしreal-time fluid simulation、完全なOIT/fog unification、near rendering、high-end quality scaling等はfuture workとして残る。