# Speeding up Path Tracing via ORCA — Online Radiance Cache Acceleration

> **Primary Source:** `ORCA Siggraph r3.4_ Advances.pptx`  
> **Speaker:** Jon Greenberg  
> **Source context:** SIGGRAPH 2026 / Advances in Real-Time Rendering  
> **Google Drive ID:** `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx`  
> **Primary Source size:** 446,946,351 bytes  
> **Source Units:** 59 slides  
> **Speaker Notes:** 56 Notes relations / 49 substantive Notes  
> **Visual review:** 59 / 59 slides + embedded videos on slides 10 / 11 / 39 / 42 / 51  
> **Document ID:** `DOC-42A5A174297D`

この文書はPrimary Source PPTXの**スライド順・Speaker Notes・図表・動画の役割**を維持して再構築したものです。Sourceが未検証案・将来案として話しているものは、確定技術へ昇格させません。また性能値・ハードウェア価格・F1統合状況などは講演時点のSource factであり、現在の一般的な事実へ拡張しません。

## 1. Path Tracingを「もっと少ないPath」で成立させる

### 1.1 Path Tracingの前提

Path Tracing（PT）は、画面から開始したpathを複数vertexへ伸ばしながら光の伝搬をシミュレートする。写実性は高い一方、収束には多数のsampleが必要で、リアルタイムゲームではSourceが示す典型像として次の妥協を伴う。

- おおむね **1 SPP（sample per pixel）**
- 強いdenoising依存
- 高コスト
- high-end GPU中心
- spatial / temporal upscalerとの併用

Sourceはさらに、GPUが高速化しても消費者向けhardware costや供給事情が逆風になり得るという講演時点の問題意識を置き、PTを**1 SPPよりさらに下へスケール**させる必要があるとする。

ここから先でSourceが「Path Tracing」と呼ぶ対象は、primary-view direct lightingそのものではない。G-Bufferはrasterizeし、primary direct lightingは別経路で処理し、**indirect lighting側のpath tracing**を主対象とする。

### 1.2 Offline PTから借りる発想

Offline Path Tracingでは、単純にray数を増やすだけでなくsampleの質と再利用率を上げる。

- importance sampling / caching
- Vertex Connection and Merging（VCM）
- Metropolis Light Transport（MLT）
- path reuse
- path filtering

SourceがORCAへ持ち込む中心思想は、**既に得たpath vertex / radianceを別pixelのpathへ再利用する**ことにある。

![ORCA全体像](images/orca__pipeline_reconstructed_ja.svg)

---

## 2. 起点: RayMachine / Texture Space Shading

### 2.1 RayMachine

Jon GreenbergはMidway Chicago / NetherRealmでのhigh-performance rendering経験を経て、2020年5月にEA-SEEDへ参加した。SEEDではHalcyonを基盤にTexture Space Shading（TSS）を使う`Project RayMachine`を研究した。

RayMachineのSource上の特徴:

- Halcyonベース
- Pica Pica demoで用いられたframeworkの系譜
- Refraction / subsurface scattering / reflections / GIなどをTSS lookupへ寄せる
- aggressive GPU-driven rendering
- texture-space memory managementもGPU側でJIT allocate / LRU eviction
- ReSTIR / Surface Conesによるdirect lighting
- **8×8 texel patch**単位のallocation

狙いの一つは、間接rayがhitしたtexelを**lighting / shading cache = radiance cache**として使うことだった。

### 2.2 Indirect rayでTSS cacheが破綻する理由

direct lightingと比べ、indirect rayはworld内の離れた位置へ不規則に飛ぶ。そのため1本のrayが1 texelだけ必要としても8×8 patch全体をallocateしやすい。

Sourceはworst-caseとして**64:1のovershading**を挙げる。mip biasで緩和しても、scene complexityに対するscalingや方向・空間的不連続の問題は残る。

slides 10 / 11の埋め込み動画も、このRayMachine/TSSの利点とindirect rayにおけるcache-pressure問題を視覚的に示すものとして確認した。

### 2.3 SSRからの着想と限界

Screen-Space Reflection（SSR）はsoftware側で多くを制御でき、previous-frame lit colorをradiance cache的に扱ったり、粗いmipでsample aggregationを行う発想がある。

Sourceはこれを「pseudo cone tracing」のように捉える一方、depth mismatchやsurface discontinuityによりcoarse color mipを安定利用するのは難しいとする。TSS mipでも、近傍texelがincoming rayに対して方向・空間的に整合する保証がなく、単純aggregationは危険である。

そこで**texture-spaceではなくworld-space**へ移る。

---

## 3. GPU HashMapでworld-space radiance cacheを作る

### 3.1 HashMapの基本

SourceはBinderらのpath filtering系研究を参照し、world-space voxelをvolume textureではなくGPU HashMapに置く。

基本入力:

- positionをvoxel scaleへquantize
- normal / directionをquantize
- level of detailをquantize
- 1つ目のhash → base map address
- 2つ目のhash → checksum
- `address % map-size`
- collisionはchecksumを見ながらlinear probing

二重hashにすることで、異なるhitが同一base addressへ来た場合にも区別する。

### 3.2 GPU HashMapの弱点

より良いhashほどmemory accessが散らばりやすい。mapが大きくなるほどmemory coherenceが悪化し、GPUでのparallel insertionではoccupancyも正確に予測しにくいため、linear probing用のslackも必要になる。

Sourceが示すmitigationは2つ。

1. **initial hashからnormal / voxel sizeを外し、checksum側だけへ入れる**  
   近傍dataが似た領域をprobeしやすくなるが、collision増加・over-allocation増大とtrade-off。
2. **coarse spatial binning**  
   例として17 bins、`voxelSize × N`（例: `N=32`）でpositionを粗くquantizeしbinを決め、そのbin内で通常hashを行う。

Source speakerは1を常用するわけではなく、data / platform依存のYMMVとして扱う。

![GPU HashMapとVoxel hierarchy](images/orca__voxel_hierarchy_reconstructed_ja.svg)

---

## 4. SHARC型Radiance Cacheだけでは足りない

### 4.1 一般的なVoxel Radiance Cache

indirect rayをtraceし、hit locationとincoming directionをhashしてhit radianceをcacheへ保存する。後続pathは最初のindirect hitでcache lookupし、hitすればradianceを使ってpathを終了できる。

Sourceはこの考え方をNVIDIA SHARCに近いものとして扱う。

### 4.2 Goldilocks problem

camera-relativeな固定voxel sizeでは、

- 小さすぎる → voxel数が多すぎcacheが埋まらない
- 大きすぎる → 異なるsurface / radianceを混ぜてerror
- 適切なsizeでも十分なcoverageに多くのpath / frameが必要

となる。

特にSourceの目的は**dynamic sceneで即時に使えるcache**であり、長いwarm-upやstatic lightingへ寄る設計は避けたい。

---

## 5. ORCAの中核: Multi-scale Voxel Hierarchy

### 5.1 1つのhitを複数scaleへ登録する

ORCAでは各path first-hitを**複数のvoxel scale**へ同時にhashする。

Source表記はおおむね `8^-A ... 8^B` のscale rangeで、例として`A=-2, B=3`が示される。細かいvoxelから非常に大きいvoxelまで持ち、複数vertexが同じcoarse voxelへ入ればradianceをaggregateする。

lookup側は小さいvoxelから開始し、見つからなければより大きいvoxelへ進む。

これにより少数seed pathからも高いspatial coverageを得る。

### 5.2 Downrezの3段階

**Phase 1 — identify / allocate**

- pathの**first hit location**だけを使う
- 全scaleで対応voxelをidentify / allocate
- 各voxelを1段coarseなchildへ関連付ける
- radianceは0初期化
- 最小voxel listを作る

**Phase 2 — fill**

- 最小voxelへpath radianceを注入
- Source Notesではclippingを避けるためradianceを一度広い表現で扱う
- 次scaleのlistを組む

**Phase 3 — aggregate / downrez**

- 小さいscaleから順にchild voxelへradianceをaggregate
- Source Notesはatomic add用に**16.16 fixed point**を使う
- 次scale listを構築し、coarser scaleへ繰り返す
- 最後にruntime lookup向けpacked 32-bit colorへrepack

このhierarchy生成はTSS固有ではないため、Sourceはstandard screen-space indirect path tracerへ持ち込む。

---

## 6. Sparse PathとReconstruction Pathへ分割する

### 6.1 「Chicken and Egg」をhierarchyで解く

少数のfull pathだけでは全pixelを直接shadeできない。しかしhierarchical cacheにより少数pathでも広いworld-space coverageを得られる。

そこでpixelを2群へ分割する。

- **Sparse pixels**: 実際にfull indirect pathをtraceするseed
- **Reconstruction pixels**: first rayだけをtraceし、hit地点からcache内のpath tailへ接続する

SourceはVCM / MLTのpath reuseに類似した発想として説明する。

### 6.2 ORCAフロー

1. sparse pathをtrace
2. first hitとradianceを収集
3. multi-scale voxel hierarchyを構築
4. reconstruction pixelsではG-Bufferからfirst rayをtrace
5. reconstruction hitをsmall → large voxelの順にlookup
6. 見つかったvoxel radianceで残りのpathを近似

![Sparse / Reconstructionフロー](images/orca__sparse_reconstruction_reconstructed_ja.svg)

### 6.3 Defaultではtemporal state不要

Sourceが強調する特徴の一つは、**cacheを毎frameゼロから再構築できる**こと。

- history buffer必須ではない
- camera-relative coordinateも使える
- lighting / objectが大きく変わるsceneへ追従しやすい

cache missはSource上通常低く、slide textでは`<1–2%`、Notesでは「rarely >1%」という表現。miss時はfull pathをtraceするか、dead/zero扱いとしてdenoiserへ任せる選択肢がある。

### 6.4 first hitだけを使う理由

多bounce vertexを無条件にaggregateすると、thin wall越しの異なるradianceを混ぜるなどtunnelling / light leakingが起こりやすい。

ORCAでは、

- first hit中心
- hit position
- incoming direction

をhash keyへ含める。

Source FAQではdirectionをoctahedral coordinateへ変換し0..1空間で**4 bitsずつtruncateし、合計256 directional slots**とする。

追加候補としてfirst-segment lengthのquantized logをhashへ足す案もSourceに出るが、確定仕様としては扱わない。

---

## 7. Sparse pixel selection

### 7.1 Uniform stochastic

SourceはFAST noise [Donnelly2014]の16-bit UNorm randomを使い、probability thresholdと比較してsparse pixelを選ぶ。

基準例:

- full path budget: **1/16**
- probability: **6.25%**

path数を減らせばfull PT costは下がるが、reconstruction pixelsにもfirst ray traceは必要なため、ray tracing costがゼロにはならない。

### 7.2 XBox Series X baseline

Source条件:

- Xbox Series X
- **1536×864**
- Path Tracing部分のみ
- baseline: **14.2 ms**
- full path count: **1,327,104**
- sparse path count: **約82,944（1/16）**
- denoisingはこの比較時点ではsimple TAAのみ

| Pass | Basic Sparse |
|---|---:|
| Init | 0.023 ms |
| Scan and Allocate Paths | 0.339 ms |
| “Sparse Path” PT | 1.970 ms |
| Trace Reconstruction Rays | 2.080 ms |
| Identify Sparse Hit Voxels | 0.073 ms |
| Store Vertex Colors in Voxels | 0.060 ms |
| Downrez voxels (5x) | 0.144 ms |
| Cleanup voxel Counts | 0.063 ms |
| Connect Reconstruction Hits to Voxels | 0.191 ms |
| Light Reconstruction Misses | 0.085 ms |
| Light Reconstruction Hits | 0.214 ms |
| **Total** | **5.035 ms** |

PT部分は約14.2msから5.035msへ下がる一方、Source Notesではremaining costの大きな部分を**reconstruction ray tracing**が占めるとする。

uniform 1/16ではspecular detailが失われ、不安定になる問題も見える。

---

## 8. Specular Heuristics

### 8.1 Mirror / glossyほどpathを増やす

diffuseは元の1/16 thresholdを基本にしつつ、BSDF selection probabilityやroughness、path throughput相当の情報を使ってspecular側のsampling rateを高める。

slide 41のcodeは、`betaLum`、Fresnel寄りのfactor、roughness adjustmentなどからsparsity scoreを作る構造を示す。Source自身もheuristicであり、high-roughness metalなどでは過剰samplingの可能性を認める。

### 8.2 Heuristics 1

同じ864p shot:

- base: 約82,944 paths
- heuristic後: **約162,000 paths**
- view dependent
- highlightsは安定・sharpになる
- Source Notes: costは約30%増加

| Pass | Heuristics 1 |
|---|---:|
| Init | 0.023 |
| Scan and Allocate Paths | 0.339 |
| Sparse Path PT | 3.030 |
| Trace Reconstruction Rays | 1.920 |
| Identify Sparse Hit Voxels | 0.105 |
| Store Vertex Colors | 0.151 |
| Downrez | 0.305 |
| Cleanup | 0.160 |
| Connect Reconstruction Hits | 0.170 |
| Misses | 0.081 |
| Hits | 0.204 |
| **Total** | **6.488 ms** |

### 8.3 Heuristics 2 — view dependencyの悪化

より鏡面が多い別viewでは**約330,000 paths**まで増える。

| Pass | Heuristics 2 |
|---|---:|
| Init | 0.023 |
| Scan | 0.339 |
| Sparse PT | 5.850 |
| Reconstruction Rays | 2.730 |
| Identify | 0.270 |
| Store | 0.271 |
| Downrez | 0.408 |
| Cleanup | 0.245 |
| Connect | 0.211 |
| Miss | 0.070 |
| Hit | 0.222 |
| **Total** | **10.639 ms** |

Source Notesではtimeだけでなく、voxel cache / path tracking bufferもpath数に応じて肥大化する点を問題視する。

### 8.4 Fixed budgetへ戻す

そこで全pixelのdesired probabilityを一度集計し、総budgetに合うscale factorを求め、各pixel probabilityを再scaleする。

結果:

- 約**84,000 paths**
- memory usageも安定
- uniformよりspecular qualityを改善しながらbudget維持

| Pass | Balanced |
|---|---:|
| Init | 0.023 |
| Scan and Allocate Paths | 0.649 |
| Sparse PT | 2.380 |
| Trace Reconstruction Rays | 3.280 |
| Identify | 0.084 |
| Store | 0.087 |
| Downrez | 0.145 |
| Cleanup | 0.069 |
| Connect | 0.218 |
| Miss | 0.079 |
| Hit | 0.246 |
| **Total** | **7.260 ms** |

![Path budget比較](images/orca__performance_reconstructed_ja.svg)

Sourceは、dynamic resolutionを大きく振る代わりに**path countそのものをbudget化する**利点を強調する。ただしlow-end hardwareではreconstruction ray costがまだ大きい。

Anno 117側の研究を参照し、reconstruction path自体を一部落としてdenoiserへ任せる可能性も挙げるが、ORCAの確定実装ではなくmitigation候補である。

---

## 9. Optional: Temporal Varianceをsamplingへ使う

slide 46までのORCAはtemporal stateを必須にしない。

ただしoptional enhancementとして、前frameのluminance momentsからvariance / confidenceを推定し、sample不足pixelへ高いscoreを与える。

slide 47–48のcode listingの構造:

1. motion vectorでhistoryをreproject
2. current lumaと1次/2次momentを更新
3. motion / disocclusionからconfidence算出
4. coefficient of variation（CV²）を計算
5. target relative errorからideal sample count `N*`を推定
6. trusted history sample数との差をdeficitとして、数frameに分けたper-frame probabilityへ変換

Source constants:

- `kMinSamplesForVariance = 4`
- `kVariancePriorSamples = 4`
- `kMaxCv_sqr = 4`（CV <= 2）
- `kMaxHistory = 32`
- `kMeanLumaEps = 1e-4`

これはORCAの「cacheを毎frame作り直す」原則と矛盾しないoptional sampling heuristicとして置かれている。Sourceはaggressive temporal accumulationを主目的にはしていない。

---

## 10. ORCAの実装先

Sourceはこのsystemを**ORCA — Online Radiance Cache Acceleration**と命名し、4つのinternal Path Tracerへ統合したとする。

1. Halcyon original recursive path tracer
2. Halcyonのより高速なmulti-dispatch path tracer
3. Codemasters F1 2025 codebaseのpath tracer
4. unnamed multi-game engineのreference implementation

Source Notesでは、many-dispatch型の方がintercept / redirect pointを明確にしやすく、統合が容易だったとする。

---

## 11. F1 / PS5 Pro integration

### 11.1 統合方針

F1側ではPS5 Pro performanceへ焦点を当てた。

- integration findingsを反映してvoxel downsamplingを再設計
- ORCA外で最も大きなnon-PT costの一つがreconstruction ray
- SHARCとORCAを併用
- SHARC update seedをORCA sparse path budgetの一部へ組み込み、pathをdouble-dutyさせる

Sourceは**ORCAはまだWIPでshipping済みとは主張していない**。F1が将来必ずshipすると保証もしない。

### 11.2 PS5 Pro timing

| Pass | Off 1080p | ORCA On 1080p | ORCA On 864p |
|---|---:|---:|---:|
| Scan and Allocate Paths | — | 0.68 | 0.41 |
| SHARC update/resolve | 1.97 | 1.56 | 1.32 |
| Raw PT | 36.29 | 1.82 | 1.51 |
| Trace Reconstruction Rays | — | 1.86 | 1.02 |
| Identify Sparse Hit Voxels | — | 0.111 | 0.054 |
| Store Vertex Colors in Voxels | — | 0.041 | 0.020 |
| Downrez voxels + Cleanup | — | 0.111 | 0.069 |
| Identify Reconstruction Rays | — | 0.290 | 0.146 |
| Apply Reconstruction | — | 0.574 | 0.261 |
| Prep for Denoising | 0.188 | 0.327 | 0.196 |
| **Path Tracing Total** | **38.42** | **7.42** | **5.01** |
| **Total Frame Time** | **52.45 ms** | **21.75 ms** | **14.31 ms** |

Source Notesは1080pが30 Hzに必要な33msを下回り、864pでは60 Hz相当の16.67ms内にheadroomを持つと説明する。

測定時F1はまだmonolithic RayGen approachで、multi-dispatchも探索中とされる。

---

## 12. 残る問題

### 12.1 Fireflyがcacheを汚染する

Sourceの候補:

- store前radiance clamp  
  → energy lossがあるためspeakerは好意的ではない。
- selection probability `p`をradiance aggregation weightへ入れる  
  → より正しいが高コスト。fixed-point overflowを避けるため途中でのrenormalizationも慎重に扱う。

### 12.2 Cacheが薄すぎる

defaultは毎frame再構築だが、必要ならprevious-frame pathを低weightでinjectする候補もある。

Sourceの境界:

- old path / first vertexのみ
- static geometry hit中心
- `1/(1+historyLength)`のようにdownweight
- first hitをrelightしてradianceを現在化

これはoptionalであり、temporal dependenceを強くしすぎると「dynamic sceneへ強い」というORCAの狙いと競合する。

### 12.3 Voxel shapeがspecularへ露出

denoise / convergence後、sharp specularでvoxel形状が見える場合がある。

SourceはBinder2018由来のdithering lookupを採用候補として示す。

- voxel scaleに対してlookup positionをdither
- Insert側は変えない
- cache missが増える可能性
- reconstructed pixel listのray indexをrandomize

---

## 13. FAQ — Sourceの境界条件

### 13.1 Direction quantization

octahedral coordinateを0..1へ変換し、各軸を4 bitsへtruncateすることで**256 directional slots**を持つ。

voxel sizeに応じてdirection quantization rateを変える案は、Source speakerが**まだ試していないfuture speculation**。Radiance Cascadesとの類似性を示すだけで確定仕様ではない。

### 13.2 Thin wall / tunnelling

対策の中心は、

- first-hit path vertexだけを使う
- incoming ray directionをhashへ入れる

こと。

### 13.3 Reconstructed pathのthroughput

`Choose` stageでpath分類時にthroughputを保存し、cache radianceをsampleした後で掛け戻す。

### 13.4 Extreme lighting change

default cacheは毎frame再構築のため、previous lightingへ固定されない。old frameを使う場合もstatic-mesh-hit-only、downweighted、first hit relightという境界を置く。

### 13.5 Hash collision

base addressだけでなくsecond hash / checksumを持つ。Sourceは良質なhashならdouble collisionは非常に稀とする。

### 13.6 RISでvoxel candidateを選べるか

atomic aggregationとの相性が難しい。per-voxel hit array / linked listを作れば可能性はあるが、variable loop lengthとtemporary storage costが発生するため**out of scope**。

### 13.7 Offline cacheか

違う。**onlineで毎frameゼロから構築**する。主要costは引き続きray tracing。

### 13.8 Last frameをもっと使えるか

variance samplingやold hit injectionなど軽い方法は可能。ただしaggressive temporal historyはfast lighting change / moving objects / fast cameraというORCAのdynamic-scene目標と衝突する。

### 13.9 F1でSHARCとORCAを併用する理由

Source FAQでは役割を明確に分ける。

- **SHARC**: truncated path tailのmissing energy補完、10-bounce path、long-term aggregation、大きいcache
- **ORCA**: 4-bounce、instantaneous / short-term cache、current-frame reconstruction

ORCA sparse pathがbounce capで終了すると、可能ならSHARCをsampleしてtail energyを補う。

### 13.10 SHARC seedとORCA sparse pathのdouble-duty

- SHARC recommendation: pixel pathの**4%**をseed
- ORCA default sparse: **6.25%**
- `4 / 6.25 = 64%`

そのためORCA sparse pathの**64%**がSHARC updateも兼ねる。

Source speakerはSHARCを外してORCA bounce capを10へ上げる可能性にも触れるが、**未検証**。両者併用時、SHARCはORCA sparse path tracing時だけsampleし、reconstruction時にはsampleしない。SHARC contributionはすでにORCA radiance cacheへ入っているためである。

---

## 14. Sourceから読み取れるORCAの位置づけ

ORCAは「rayをゼロにするcache」ではない。

Sourceの設計は、

1. expensiveなfull pathを少数へ削減
2. first hitからmulti-scale radiance cacheを構築
3. 残りpixelは短いreconstruction rayでcacheへ接続
4. specular / varianceに応じてpath budgetをredistribute
5. 毎frame再構築してdynamic sceneへの追従を維持

というもの。

したがって最終的なbottleneckは、full pathから**reconstruction ray cost**へ移る。その点をSource自身が主要な次課題として残している。

## 15. Acknowledgements

Source slide 54に記載された謝辞:

- Colin Barré-Brisebois — SEED
- Andreas Brinck — Frostbite
- Will Donnelly — SEED
- Henrik Halen — SEED
- Tom Hammersley — F1
- Kyle Hayward — Frostbite
- Chris Lewin — SEED
- Si Lumb — F1
- Natalya Tatarchuk — Activision
- Alan Wolfe — SEED

## 16. References

Source slide 56に列挙されたreference群を保持する。

- Andersson 2018 — *Shiny Pixels and Beyond: Rendering Research at SEED*
- Baker 2016 — Decoupled / Texture Space Shading関連
- Binder 2018 — *Fast Path Space Filtering by Jittered Spatial Hashing*
- Binder 2021 — hashing / path filtering関連
- Crassin 2011 — voxel cone tracing系
- Donnelly 2014 — FAST noise
- Georgiev 2012 — Vertex Connection and Merging
- Hammersley 2026 — F1 Path Tracing
- McLaren 2015 — anisotropic voxel関連
- Pharr 2016 — *Physically Based Rendering*
- Scherzin 2026 — Anno 117 reconstruction / denoising関連
- Veach 1997 — Metropolis Light Transport

---

## Source-faithful boundary

- Primary Sourceのslide / Speaker Notes / embedded media以外から、ORCAの仕様を補完していない。
- RTX-5090価格、F1統合状況、hardware performanceなどは**Source-era statement**としてのみ保持。
- `future`, `could`, `haven't tried`, `out of scope`, `WIP`と明示されたものをshipping factへ変換していない。
- slide 55のQ&A区切りページのみ`omitted-with-reason`。FAQ slides 57–59は技術的境界を含むため保持。
