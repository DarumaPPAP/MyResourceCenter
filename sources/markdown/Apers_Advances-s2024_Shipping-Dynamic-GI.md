# Shipping Dynamic GI — Frostbite GIBS（Global Illumination Based on Surfels）

> Primary Source: `Apers_Advances-s2024_Shipping-Dynamic-GI.pdf`  
> Google Drive ID: `1Tox5QnuDzWDQ1Q_PVVeZSEbTv-satADk`  
> Speaker: Diede Apers / EA Frostbite  
> Session: SIGGRAPH 2024 — Advances in Real-Time Rendering in Games  
> Source format: Slides + Speaker Notes PDF  
> Source units: **67 PDF pages / 48 logical slides**  
> Document ID: `DOC-8F36629A52C4`

このMarkdownは、PDFの講演順・Speaker Notes・図表固有情報を保持して再構築したSource-faithful版である。PDFでは長いSpeaker Notesが次ページへ継続するため、Preservation Mapは67 PDF pagesを監査単位とし、本文は48 logical slidesの講演順に正規化する。

---

## 1. Introduction / Agenda

Diede ApersはFrostbiteのRendering Engineerで、本講演は**Global Illumination Based on Surfels（GIBS）**が複数のFrostbite productionで使われるようになった後のupdateを扱う。

Agendaは次の順で進む。

1. GIBSと採用productionの短い導入
2. Probe / Surfel systemの改善
3. Compute / Ray Tracing pipelineの最適化
4. Quality resultとperformance breakdown
5. Questions

### Frostbiteに存在する複数のGI system

Frostbiteはゲームごとの要件差が大きいため、単一のGI systemだけを持たない。

- **Flux**: 高品質だがfully precomputedなdiffuse GI。
- **Enlighten**: partial dynamic update。
- **GiGrid**: Flux / Enlightenで使うirradiance volumeをprobeとしてstreamする。
- これらはproduction authoring costが高くなりやすく、large/open world、destructionを含むdynamic environment、procedural / user-generated contentで制約が出る。

GIBSはこの制約を外す選択肢として導入された。

## 2. GIBSの位置づけ — 2021から2024へ

GIBSへのinputはfully dynamicで、runtime中にmeshを動かし、materialを変え、lightを追加できる。初期動作にprecomputationや特別なauthoringは必須ではない。ただしquality / performance改善のためのauthoringは必要に応じて行える。

GIBSはEA SEEDのresearch projectとして始まり、その後Frostbiteへ統合された。2021年のAdvancesではsystem全体が説明されている。

### 2021版の基本構造

2021時点ですでに、GIBSはcurrent-generation console上でdynamicに動作していた。

- **Surfels**: ray-tracing rateとshading rateをdecoupleし、ray tracing結果をspace/time方向にcacheする。
- **Probes**: sceneの任意位置でirradianceをsampleする。Deferred lighting pipelineを通らないtransparent object等にもindirect lightingを供給できる。

一方、当時はまだshipping前で、講演内の旧contentではGIBS totalが**average 6–7 ms**だった。Frostbite titleは通常60 fpsを狙うため、このcostはproduction budgetとして大きすぎた。

### 2024版の方針

2021以降に新しい大規模systemを足したわけではない。引き続きray tracing / surfels / probesを使い、主に以下を積み上げた。

- Probe systemの改善
- Surfel systemの実運用上の問題修正
- Ray tracing infrastructure改善
- 多数のGPU optimization

多くのoptimizationはindirect-light qualityを変えない。一部はray-intersection回数を減らすためにbiasを導入する。

![GIBS 2021→2024](images/gibs__007_ja.svg)

## 3. Production 1 — College Football 25

最初のshipping productionは**College Football 25（CFB25）**。

- current-generation console専用でhardware-accelerated ray tracingを利用可能。
- **130以上のstadium**を持つ。
- 各stadiumは異なるtime of dayで動作可能。
- CFB25は**indirect diffuse lightingをGIBSに全面依存**する。

このゲームでは後述するように、30 Hz / 60 HzでGIBSの更新方針を切り替えることでbudgetへ合わせる。

## 4. Production 2 — Skate

Skateは講演時点でdevelopment中。

- mobileからconsole / PCまで広いdevice rangeを狙う。
- lower-end deviceでは**Enlighten + GiGrid**をindirect diffuse lightingに使う。
- high-endではGIBSを使い、visual qualityをscale upする。
- user-generated contentでもlighting consistencyを保つことが重要な要件。

GIBSは一律のfallbackではなく、platform capabilityに応じてFrostbiteの複数GI optionの1つとして使われる。

## 5. System Overview

毎frame、GIBSは以下のdata flowで動く。

```text
GBuffer                         TLAS
  │                               │
  ├─ Depth / Vertex Normal        ├─ Opaque meshes
  ├─ Instance ID                  ├─ Vertex normal
  │                               └─ Material ID
  │
  ├─> spawn / update Surfels ──> Ray Trace
  │
  └─> update Probes ───────────> Ray Trace
             │
             ├─> Apply surfel lighting -> Irradiance Buffer -> Deferred Tiled Lighting
             └─> Probe clipmap -> lighting path outside deferred pipeline
```

- GBufferはsurfel spawnに使用。
- TLASはindirect-light estimationのray tracingに使用。
- persistent surfelとnewly spawned surfelの両方を更新する。
- Probe systemもray tracingでirradiance estimateを更新する。
- surfel lightingはindirect-light bufferとしてDeferred Tiled Lightingへ供給。
- Deferred pipelineを通らないlighting calculationはprobe clipmap volumeをsampleする。

## 6. Probe Systemの改修

旧systemはSpherical Harmonics coefficientをhardware trilinear interpolationしていた。改修後は**octahedral representation + software interpolation**へ変更し、DDGIに近い構成になった。

Frostbiteではsurfel側にもmemory / ray budgetを割く必要があるため、probeだけへ大きなresourceを割けない。

### Variance depthによるleak抑制

CFBのcrowdがclipmap probesをsampleするケースでは、variance depth attenuationなしだとstand下のdark probeが上側へleakする。Variance depth attenuationを有効にするとこのleakを抑えられる。

### Probe memory budget

Sourceで示された最大targetは次の通り。

| 項目 | Source value |
|---|---:|
| Clip levels | up to **3 clips** |
| 1 clip resolution | **32×32×32** |
| Maximum target | **100k probes** |
| Probe storage target | **100 MB** |
| Budget per probe | **1024 bytes** |
| Depth atlas | **14×14×4 = 784 bytes** |
| Irradiance atlas | **6×6×4 = 144 bytes** |
| Misc / filter data | **96 bytes** |

14×14 depth atlasは2×2 borderを含む。Irradianceは6×6で、実データ4×4から**16 directions**を表す。Depth resolutionをirradianceより優先したのは、probe leak/attenuationに対してdepth resolutionの影響が大きかったため。

### Probe ray budget

- total ray budget: **100k rays**
- inline convolutionのため、1 probe updateに最低**16 rays**が必要。
- よって1 frameでraytraceできるprobeは約**6k probes**。

全probeを毎frame更新せず、1 clipmap levelを選び、その中でpriorityを付ける。

- player movement等でlocationが変わったprobeをhigh priority。
- nearby geometryを見ないprobeをlow priority。
- 上位約6kをupdate。

このamortizationはupdate latencyを生むため、lighting changeへのresponse改善にはsurfel側と同じ**Multi-Scale Mean Estimator**を使ってprobe hysteresisをdriveする。Probeごとの統計は1 setのみでdirectional informationは持たないが、sourceでは実用上問題ないとしている。

## 7. Surfel Systemで実際に起きた問題

### 7.1 Normal tangent basisの不一致

Surfelが表現するsurfaceとsurfel自身のnormal tangent basisが一致しないと、visual inconsistencyだけでなくrandom performance degradationも起きた。

Depth / shading normalのvariationが大きいtreeなどではcoverage heuristicがsurfelを過剰spawnし、acceleration gridにhigh-density entryが増える。

Depthからgeometric normalをreconstructする案も試したが、depth planeを忠実にreconstructできない場合にbogus normalまたはspawn rejectになるため十分ではなかった。最終的に**vertex-interpolated normalをGBuffer laydown時にexport**することで、coverageを維持しつつsurfel数とhigh-density grid entryを減らした。

### 7.2 Ray origin biasをper-surfelで持つ

Surfel originからrayを出すときは、spawn元surfaceへのself-intersectionを避けるbiasが必要。

旧offsetはconservativeすぎ、ceiling近傍のsurfelからrayがoutsideへ抜け、light leakingを起こした。

Surfel positionはview matrix + depth bufferからreconstructされ、depth bufferはworld-spaceに対してnon-linearなのでnumerical reconstruction errorはsurfelごとに異なる。そこで**error boundをper-surfelで保存**し、そのsurfelに必要な分だけray offsetを適用する。

### 7.3 Missing coverageはProbeでfallback

Camera movement直後など、new surfaceを見つけた最初の数frameではsurfel spawnがamortizedされるためcoverageが不足する。

旧方式ではsurfel grid cellのaverage fallbackを使っていたが、grid cell自体にsurfelがない場合はirradianceが欠ける。改修後は**probeをinitial estimate / coverage fallbackとして使う**。Probeはscene全体にcoverageを持つため、追加storageや追加GPU passなしで穴を埋められる。

## 8. Compute Optimization

GIBSはGPU-drivenで、毎frame**50以上のcompute shader**をdispatchする。そのうちray intersectionを発行するものは**6**。

Target consoleのRDNA architectureでcomputeを効率化するため、主に次を行った。

- Surfel iteration loopの**scalarization**。Structured data loadをscalar memory pathへ寄せてdata trafficを削減。
- 3D acceleration structureへのsurfel binningを1 frameに2回実行。
  - transformed persistent surfels
  - newly spawned surfelsを加えた再binning
- Screen tileをclassifyし、surfel lightingが必要なtexelとprobe lightingが必要なtexelを分ける。不要なshader codeを走らせない。

## 9. Ray Tracing — Acceleration Structure Quality

Ray-traversal costのheatmap、triangle cost、mesh costのdebug viewを用意し、AS品質をasset単位で診断できるようにした。

Offline mesh pipelineでは以下を実施。

- 大きいgeometryを自動split。
- 小さいgeometryをmerge。
- Meshをlocal axisへ合わせるようrotate。
- 対応platformでは**BLASをoffline precompute**。
  - static geometryでray traversalが約**15% improvement**。
- selective **rebraiding**。
  - meshごとのheuristicをoffline計算し、thresholdに応じて追加instanceをrebraid。
  - BLAS改善の上にさらに約**5% improvement**。

![Ray tracing optimization](images/gibs__029_ja.svg)

### Scene simplification

Irradiance estimate用途では、ray-tracing ASに入れるsceneも意図的に簡略化する。

- opaque / non-alpha-tested geometryのみ。
- vegetation等、一部geometryはray-tracing viewから省略。
- Primary-ray intersectionでfull material graphを評価せず、**mesh-material subsetごとにsimplified diffuse albedo 1色**を使う。

このasset preparation workflowは講演時点ではmanualだが、automation systemを開発しておりfuture useを予定している。

## 10. Ray Tracing — Shader Efficiency / Scheduling

Ray tracing callはcomputeへ移し、DXR 1.1に近い**inline tracing**を使う。

- indirect argumentsでworkloadをcompact。
- frameにgeometry stageとのoverlap余地があればasync queueでtrace可能。
- BLAS / TLAS buildはGBuffer laydownとasync overlapし、その後すぐsurfel spawn + traceへ進む。

それでもray workload全体でGPU utilizationを高く保つのは難しく、ray typeごとにiteration数を減らす。

### 10.1 Primary rays

Primary rayはsurfel / probe centerからsceneへ飛ばす。

- miss: environment lightingをsample。
- hit: closest hitからdistance / geometric normal / material IDを得る。

Sourceではprimary ray lengthを上限**1000 m**にしていたが、rayごとに必要intersection数が読めず、長いrayがwavefrontを引きずる。

そのため、

1. traversal iterationにconservative upper boundを設定。
2. ray lengthを例として**20 m**へ短縮。
3. 20 mまでhitしなければnearest clipmap probeを探し、ray directionに沿ってprobe irradianceをfallback sample。

Probeはfinite resolutionでirradianceを保持しているため、このfallbackは**biased**。一方でsourceでは、intersection数を強く制限しつつconvergence rateも改善したと説明する。特にindirect lightの多くがbuilding外から入るinteriorで効果が大きい。

### 10.2 Secondary / shadow rays

Primary rayがsurfaceへhitした後、direct-light contributionを推定するためsecondary rayを使う。

- N light candidateからreservoir samplingで1 light sampleを選ぶ。
- shadow rayをそのlightへ飛ばす。
- 選ばれたlightにshadow mapが存在する場合は**ray traceせずshadow mapをsample**する。

Primary rayでは「1 rayあたりのiterations」を減らし、secondary rayでは「発行ray数」自体を減らす方針になっている。

## 11. Visual Results — College Football 25

Sourceのstadium sequenceはlayerを段階表示している。

1. GIBSのindirect diffuse lighting。
2. Probe locations — crowd / pitch playerがprobe sampling。
3. Surfel locations — standsやstatic stadium geometryへindirect diffuseを供給。
4. Direct diffuseを追加。
5. Final image。

このsequenceは、surface typeによってProbeとSurfelの役割が異なることを視覚的に示す。

## 12. Visual Results — Skate

Skateのsequenceでは、probeは最終surface lightingに直接使われることが少なく、主に次の役割を持つ。

- surfel rayのcache / fallback
- surfel coverage不足時のfallback

その上でsurfel indirect、direct diffuse、final imageが示される。

## 13. Performance — Skate Baseline

Measurement condition:

- Platform: **Xbox Series X**
- Resolution: **1440p, no upscaling**
- Target: **60 fps / 16 ms GPU frame time**
- Ray budget: max **200k rays/frame**
- Alive surfels: 約**100k**
- Probe setup: **3 clipmaps**, height densityを減らし合計約**25k probes**（slide表記: `32×8×32 × 3`）

Baseline breakdown:

| Scope | GPU time |
|---|---:|
| Misc compute | **0.42 ms** |
| Apply | **0.56 ms** |
| Probes | **0.67 ms** |
| Surfels | **1.64 ms** |
| Total | **3.20 ms** |

Speaker Notesでは概算としてMisc 0.5 ms、Apply 0.5 ms、Probe update 0.7 ms、Surfel spawn+RT 1.64 msと説明する。Total averageは約**3.2 ms**、このrunのhighest markは**4 ms**。2021の約6 ms averageより改善しているが、2021はPS5かつ別gameなので直接比較条件は同一ではない。

## 14. Performance — Optimized

Sourceのcumulative optimization table:

| Optimization stage | Average | Incremental diff |
|---|---:|---:|
| Baseline | **3.18 ms** | — |
| + Offline BLAS | **2.93 ms** | **-0.25 ms** |
| + Rebraiding | **2.83 ms** | **-0.10 ms** |
| + 20 m cutoff | **2.62 ms** | **-0.21 ms** |
| + Shadowmap | **2.50 ms** | **-0.12 ms** |

Final scope comparison:

| Scope | Base | Optimized | Diff |
|---|---:|---:|---:|
| Misc | 0.42 | 0.42 | ~0 |
| Apply | 0.56 | 0.56 | ~0 |
| Probes | 0.67 | 0.44 | **-0.23 ms** |
| Surfels | 1.64 | 0.98 | **-0.68 ms** |
| Total | 3.20 | **2.50** | **-0.70 ms** |

Notesのまとめでは、Offline BLAS + selective rebraidingで約**0.35 ms**、ray limiting + shadowmap samplingでさらに約**0.33 ms**削減。最終runはaverage **2.5 ms**で、run全体を通じて**3 ms未満**。

- Probe tracing timeはshadowmap samplingにより約**34% reduction**。
- Surfel tracingはray shortening + probe fallbackにより約**60% reduction**。
- Surfel durationのframe間varianceも減る。

![Performance baseline → optimized](images/gibs__053_ja.svg)

## 15. College Football 25の30 Hz / 60 Hz運用

CFB25ではstadium geometryとlightingのray-tracing instance overlapが大きく、lower-detail fallback meshも一般に使えないため、ray traversal自体が高価。

- Gameplay: **60 fps**
- Outside gameplay: **30 fps**
- 30 Hz modeではGIBSをfully active / dynamicにし、preload中に大きいsurfel / ray budgetを使える。
- 60 Hz gameplayではGIBS budgetが約**2 ms**。
- Stadium geometryとlightingはlevel load時に決まるというgame-specific constraintを利用。
- 60 Hzへ移るとirradiance updateを止め、GIBSを**frozen state**にする。
- Gameplay中はsurfel / probe lightingをscreenへapplyするだけにして2 ms未満へ収める。

ここは「GIBSが常にfully dynamic at 60 Hz」という意味ではない。SkateとCFB25ではproduction strategyが異なる。

## 16. What did not work out

過去3年間で試したが最終的に採用しなかったものも保持する。

### Ray binning

2021ではray binningがray traversal performanceを改善したが、2024構成ではray数が減りredundancyも下がり、traversal自体も最適化されたため、同じ意味ではwinでなくなった。

ただしray property（例: shadow rayが必要か）による**compaction**はhardware utilizationを保つうえで引き続き重要。

### 1 ray / probe + backbuffer atlas

Probe system overhaul初期に、1 probe / frameあたり1 rayだけtraceし、中間radianceをbackbuffer atlasへaccumulateして後でfrontbufferへconvolveする方式を試した。

不採用理由:

- depth atlasのdouble buffering memory cost
- 毎frameのprobe data copy overhead

最終的には**inline convolution**を採用した。

### Stochastic surfel apply

Screenへのsurfel applyはconstant costなので、ReSTIRを使いtexelごとにfixed numberのsurfelだけ評価するstochastic approachも試した。

しかしsourceでは、**half resolution（quarter rate）+ cheap spatial upscale + scalarized surfel loads**のnaïve approachの方が速かったため不採用。

## 17. Summary / Production Conclusions

GIBSはfully dynamic diffuse GIを提供する。

### Skate

- user-generated contentとlighting consistencyに寄与。
- Optimization後、consoleで以前「30 Hz feature」と考えられていたGIBSを、Skateでは**60 Hz fully dynamic / under 4 ms**へ持っていった。

### College Football 25

- 多数のstadium × time-of-day combinationでauthoring timeを削減。
- Gameplayの2 ms budgetではupdateを止め、applyのみへ切り替える。

### Low-spec resource budget

Source summary:

- Surfel + Probe system: **under 100 MB**
- Ray budget: **100k rays/frame**をlowest-spec fully-featured targetとして維持
- **Xbox Series Sでは、全ray-tracing resourceを含むGIBS全体を500 MB以内**

これはSkate performance sectionのmax 200k rays/frameというmeasurement conditionと別の文脈である。Summaryの100k raysはlowest-spec budgetとして提示されているため、両方を統合して単一値にはしない。

## 18. Credits / Related Talk / Questions

Frostbite / SEEDのray-tracing engineers、Skate、College Football、EA Sports Rendering / Lightingへの謝辞がある。

College Football 25 productionでのGIBS利用については、SIGGRAPH 2024のCFB production talkも参照するよう案内されている。

Questions slide自体にはunique technical factはないため、Preservation Mapでは`omitted-with-reason`とするが、講演がQ&Aで終了するcontextはここに残す。

## 19. References retained from source

Source final slideには少なくとも以下の10 referencesが列挙されている。

1. Yuriy O'Donnell — *Precomputed Global Illumination in Frostbite* (GDC 2018)
2. Diede Apers et al. — *Interactive Light Map and Irradiance Volume Preview in Frostbite* (Ray Tracing Gems, 2019)
3. Sam Martin — *A Real Time Radiosity Architecture for Video Games* (SIGGRAPH Advances, 2010)
4. Kleber Garcia, Andreas Lindqvist, Andreas Brinck — *The Lighting of Need for Speed Heat in Frostbite* (2020)
5. Johan Andersson, Colin Barré-Brisebois — *Shiny pixels and beyond: Real-time raytracing at SEED* (GDC 2018)
6. Henrik Halén, Kyle Hayward — *Global Illumination Based on Surfels* (2021)
7. Zander Majercik et al. — *Dynamic Diffuse Global Illumination with Ray-Traced Irradiance Fields* (JCGT, 2019)
8. Tomasz Stachowiak — *Stochastic all the things: Raytracing in hybrid real-time rendering* (2018)
9. AMD — *AMD GPU Open RDNA Performance Guide* (2024)
10. Michal Drobot — *Improved Culling for Tiled and Clustered Rendering* (SIGGRAPH Advances, 2017)

---

## Source boundary notes

- Performance values are source-specific measurements; different game / console / scene conditions are not silently compared as equivalent.
- Probe fallback for shortened primary rays is explicitly **biased** in the source.
- CFB25 60 Hz gameplay freezes irradiance updates; this is distinct from Skate's fully dynamic 60 Hz path.
- Ray-tracing scene simplification intentionally omits alpha-tested geometry and uses simplified diffuse albedo; this is an optimization choice, not a full raster-equivalent representation.
- `What did not work out` items remain rejected / superseded experiments and are not promoted to current shipping architecture.
