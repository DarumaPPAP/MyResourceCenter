# Neural Light Grid — ProductionでMLから実用的なLightingを引き出すまで

> Source-faithful rebuild of `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`  
> SIGGRAPH 2024 — Advances in Real-Time Rendering in Games  
> Speaker: **Michał Iwanicki** / Activision Central Tech  
> Additional credited authors: **Peter-Pike Sloan / Ari Silvennoinen / Peter Shirley**  
> Primary source coverage: **97 / 97 slides reviewed**  
> Speaker Notes: **97 / 97 reviewed**

## 0. Source fidelity policy

このKnowledge Noteは旧Markdownではなく、Google Drive上のPrimary Source PPTXを正本として再構築した。本文、Speaker Notes、数値、失敗案、比較、式、hardware条件、source自身が明示するcaveatをsourceの説明順に保持する。

本資料は完成したNeural Light Gridだけを説明する資料ではなく、**productionでMLから実用的なものを引き出すまでに何を試し、なぜ失敗し、どこまで要求を下げてshipping solutionへ着地したか**を説明する講演である。そのため、失敗したIdea 1 / Idea 2 / Ideas 3-Nも削らない。

---

## 1. Introduction — MLをprecomputed lightingへ持ち込めるか（slides 1–13）

講演タイトルは **NEURAL LIGHT GRID — or adventures in trying to get something useful out of ML in production**。Speaker Notesでは、当初より気の利いたsubtitleがあったものの、最終solutionだけでなく「試したがうまくいかなかったこと」も同程度に重要なtalkであるため、このsubtitleへ変更したと説明する。

Michał IwanickiはActivision Central Techのengineerで、CD Projekt RED、Lionhead、Naughty Dog、Activisionでの経歴を持つ。Central TechはCall of Duty franchiseのstudioを支援する組織で、speakerは「R&D but more D than R」と表現している。典型的なresearch groupというより、productionの日々の問題に強く関与しながら、通常より少し先のprojectにも取り組める立場である。

### MLへの期待

sourceは、近年MLが非常に広く使われ、研究数も急増した状況から始める。paperを見ると、難しいproblemへnetwork architectureと大量dataを与えれば成功するように見える、という少し皮肉な導入を置き、その期待はproductionではそう単純ではなかったと予告する。

Talkのplanは次の3点。

1. このworkを始めたmotivation。
2. 試したが、さまざまな理由でうまくいかなかったapproach。
3. 最終的にsettleしてshippingしたsolutionのdetail。

### The big question

中心となる問いは、**“Can we use ML to modernize precomputed lighting?”**。

Call of Dutyではprecomputed lightingを強く利用しており、主にlightmapと各種volumetric representationでdiffuse indirect illuminationを供給する。precomputationはdevelopment中に重い計算を支払い、runtimeではlookupだけにすることで、高品質なlightingを低runtime costで実現できる。

一方でreal-time GIは普及しつつあるものの、Call of Dutyは**60 Hz**で動作し、mobileからhigh-end PCまで幅広いhardwareを対象とするため、low-endまで十分にscaleしない。precomputed lighting特有のtrade-off自体は受け入れつつ、たとえば従来ならmemory量のため不可能だったresolutionへ進みたい、というのがML利用のmotivationだった。

---

## 2. Quick ML primer（slides 14–20）

sourceは失敗案へ入る前に、最低限のML primerを置く。

Machine LearningはAIの一分野で、dataから学習し、未見dataへgeneralizeするalgorithmを扱う。ここでいう“Neural Network”は、生物学的neuronそのものではなく、実装上は多数のmatrix operationを組み合わせたalgorithmとして説明される。

### Layer / training / loss

Neural networkはprocessing step、すなわち**layer**の列である。layerはvector inputを受け、vector outputを生成し、多くはparameterを持つ。sourceの基本例は次の組み合わせ。

- matrix multiply
- ReLUなどのnon-linear operation

図ではblue boxをmatrix multiply、yellow boxをnon-linearityとして表す。例では6要素inputから128-dimensional layer等を通して3要素outputを生成する。

Parameterはtrainingでdataから求める。training dataはnetwork inputとdesired outputのpair。network outputがdesired outputへ近づくようparameterを調整し、その差を**loss function**で測る。sourceは例としてL2 lossを挙げ、parameter updateにはgradient descent系algorithm、例としてAdam、gradient計算にはbackpropagationを使う。

計算量は大きい。matrix multiplyは概ね **O(n²)** で、layer widthを2倍にすると単純には計算量が4倍になる。trainingもconvergenceまでmultiple iterationを必要とするためGPUと相性がよく、PyTorchやTensorFlowなどのinfrastructureが一般的に使われる。

---

## 3. Idea 1 — radianceそのものをMLPへbakeする（slides 21–29）

最初の案は、neural networkをgeneral function approximatorとして使い、space内のradiance distributionを直接近似すること。

### 3.1 最初のMLP

想定pipelineは次の通り。

1. lightingを非常に高密度、sourceの例では**約1 inch** densityでprecomputeする。
2. positionとdirectionからそのradianceを返すnetworkをoffline trainingする。
3. runtimeではposition / normalまたはdirectionを入力し、lightingを再構成する。

最初のnetworkはmulti-layer perceptronで、sourceは概ね **input → 128 → 128 → output / ReLU** と説明する。1 networkはおよそ**4×4×4 m**のsingle voxelを担当する。Speaker Notesではinputはlocal xyz positionを`[-1,1]`へnormalizeしたものとquery direction、計6値、outputはRGB。128×128 matrixだけでも**16K multiplies**になる。

最初のtestでは、scene全体は通常lightmapで、中央のsquare領域だけをneural networkで再構成した。sourceは高解像度lightingをかなり良好に再現でき、目立つartifactも少なかったと評価する。

### 3.2 Per-pixelは不可能 → virtualized volumeへdecode

問題はcost。PS4でのper-pixel evaluationは“lots of milliseconds per frame”で、productionには使えなかった。

そこでnetworkをper-pixelに直接評価するのをやめ、intermediate storageへdecodeしてcacheする2-stage方式へ変更する。

- camera周囲にvirtualized volumeを構築。
- volumeは**4×4×4 texel page**で構成。
- shading中にpage missしたら、次frameにcompute jobをkickしてnetworkをそのpageへ評価。
- per-pixel側はtexture lookup + SH evaluationだけにする。

Intermediate volumeを作る時点ではsurface normalが分からないため、RGBを直接保存できない。そこでnetwork outputをdirectional representationにし、**Spherical Harmonics（SH）**を生成する。

### 3.3 SH reconstructionの実務上の注意

sourceはSH coefficientを直接network outputにするより、**9方向のdiffuse RGBを出力し、matrix multiplyでSHへ変換する方が良かった**と説明する。SH band間には相関とrange差があり、直接optimizationすると扱いづらい。

さらにstraight L2 lossだけだとlow-light areaのerrorが軽視されるため、SMAPEのようなrelative error metricを使う方が実用上良かった。

### 3.4 Prototypeのruntimeは成立した

複数voxelへ展開しvirtualized volumeとして動かしたprototypeでは、sourceは全体としてかなり良好だったとする。

- 1 frameで生成するbrick数をbudget可能。
- **128 bricks / frame**でpoppingを避けるのに十分。
- PS4で約**1 ms**。
- per-pixel lookupはtexture lookup数回 + SH evaluationで軽い。

ただしvoxel boundaryにdiscontinuityが出る。遠距離でbrickを生成し過ぎるためcascade volumeを導入すると、coarse voxelでgeometryを跨いだlight leakingやcascade間discontinuityも現れた。training未収束由来のnoiseもあるが、この段階では通常のengineeringで修正可能な問題と考えられていた。

### 3.5 本当の破綻点はbake / training time

最大の問題はoffline costだった。

- 1 inch級densityでtest sceneをbake: **1–2 hours**。
- bake machine: **32-core i9 / CPU bake**。
- network training: **約16 hours**。
- training GPU: **Titan RTX**。
- scene: 約**500 voxels**。
- 1 voxelあたり約**2 minutes** training。
- 同じ小sceneは通常lighting bakeならSpeaker Notes上**約20 seconds**。

sourceは、pipelineを10倍高速化できたとしても、target baking performanceからなお1桁以上遠く、総じて**2 orders of magnitude以上**離れているとしてIdea 1を断念する。

---

## 4. Idea 2 — bakingを含むend-to-end latent representation（slides 30–38）

次の案は、bake後のradianceを圧縮するだけでなく、**baking processそのものまでMLで置き換える**こと。

### 4.1 Representation learning / GQN

networkがdataをmultidimensional latent spaceへencodeできるrepresentation learningを利用し、あるspace regionのradiance distribution全体を単一latent vectorで表現できないかと考えた。

sourceはEslami et al. 2018の**Generative Query Network (GQN)**を参照する。GQNではsceneの複数observationをrepresentation networkへ通し、latent representationをaggregateして、decoder networkがnovel viewpointを生成する。Speaker Notesではaggregate representationをGaussian distributionとして扱い、mean / varianceを持たせることで、observation不足時のuncertaintyを表せる点を強調する。

この考えをlighting bakeへ適用すると、

1. 少数pointをbake。
2. encoderからlatent Gaussianを得る。
3. varianceが大きければさらにpointをbakeしてobservationを追加。
4. 十分にtightになったらmeanを保存。
5. runtimeはshared decoder + latent vectorでradianceを再構成。

となる。Idea 1の「voxelごとにnetworkを1個持つ」方式を、**voxelごとのlatent code + 全voxel共通decoder**へ置き換える狙いだった。

### 4.2 Decoder costで破綻

実装するとencoder側は概ね期待通りで、simpleなlighting distributionは少数sample、complex geometryではより多くのsampleを要求した。一方decoderはreasonableな結果を出せなかった。

原因はdecoderをruntime costのため小さくし過ぎたことだった。128-wide、時には192 / 256-wide程度ではexpression powerが足りない。decoderを大きくするとようやく形が見え始めるがcostが急増する。

sourceの具体値:

- **6 layers / 512-wide** decoder。
- single **4×4×4 brick** decodeにPS4 GPUで約**3 ms**。
- visual stabilityのため必要だった128 bricksをdecodeすると**300 ms超**。
- さらに大きい**768または1024-wide** decoderでは、single 4×4×4 brickが約**10 ms**。
- それでもsourceが求めるqualityには遠い。

### 4.3 Ideas 3-N

その後も多くのexperimentを行った。

- smaller voxel sizes
- convolutional approaches
- autoencoder / VAE
- LSTM
- transformers
- normalizing flows
- activation layerの比較
- input encodingの比較

小voxelは一部挙動を改善したがmemory増加とdistance aliasingを伴った。共通して、見込みのある結果が出る頃には**precomputation / runtime / memoryの少なくとも1つ、しばしば複数がproduction budgetよりorders of magnitude高い**。ここでこの方向をbackburnerへ置く。

---

## 5. Pivot — 「全部置換」からLight Gridの改善へ（slides 39–48）

sourceの転換点は、失敗理由を「MLが使えない」ではなく、**小さなrepresentationから複雑でdetail-richなsignalを再構成させようとして要求し過ぎた**と捉え直したことにある。

大規模generative modelはcomplex outputを作れるがevaluation costも莫大。production renderingの限られたcompute budgetではsmall modelへ制約される。ならば既存systemのうち、元からsignal frequencyが低く、small modelでも表現しやすい部分を改善する方が現実的と判断する。

### 5.1 Call of Duty側の既存lighting system

sourceは既存systemを大きく3つに分ける。

- Lightmaps: 2D / 3D、非常にefficientで置換しにくい。
- Skylight: distance用volumetric lower-LOD lighting。Silvennoinen 2021のmoving basis decomposition系。
- Light Grid: dynamic object / volumetric effect等へlightingを供給するirradiance-volume系system。

Light Gridは2017 Advancesで説明されたtetrahedral mesh接続probe方式で、年月を経て次の問題が目立っていた。

- memory usageが高い。
- unwanted probe rejection / leaking対策が扱いづらい。
- C0 continuityを壊す場合がある。
- large mapで扱いにくい。
- streamingが複雑。

一方lookupは既にasynchronousで、frameあたり**several tens of thousands**程度。実shaderはresampled 3D textureを読む。そのため1 lookupのcostはper-pixelほど厳しくなく、しかもsignalのspatial frequencyは高解像度lightmapより低い。ここがsmall neural representationの適用点になった。

![失敗案からLight GridへのPivot](images/neural_lightgrid__pivot_reconstructed_ja.svg)

### 5.2 New Plan

cross-section上へgrid nodeを置き、各nodeの小networkが周辺lightingを再構成する。hard voxel boundaryを避けるため、1 pointは周辺**4 network**から影響を受け、そのoutputをinterpolateする構成を試した。

この方式はwall境界でbright lightingが止まり、referenceへかなり近い結果を出した。以前よりgrid densityがtarget signal frequencyに近いため、networkに“hallucinate”させる量が小さくなったことが重要。

ただしそのままshipはできない。既存pipelineはlighting representationの**linearity**をruntime compositingで強く利用しており、non-linear networkをprobeそのものの代わりにすると互換性が悪い。sourceはUberBake 2020にも言及する。

そこで考え方をさらに整理し、**probe valueは従来のように持ちつつ、probe間をどうblendするか、すなわちweighting functionをMLで改善する**方向へ進む。

### 5.3 Irradiance Volumeを最適化問題として定式化

sourceが最重要slideとして強調するのがslide 47。

Domain `S` 上のradiance `L`を、probe radiance `L_p`とspatial weighting function `Φ_p(x)`で再構成する。

```math
\underset{L_p,\Phi_p}{\operatorname{argmin}}\;\int_S \mathcal{L}\left(L(x),\hat{L}(x)\right)
```

```math
\hat{L}(x)=\sum_{p\in P}\Phi_p(x)L_p
```

Traditional irradiance volumeは`Φ_p`をtrilinear interpolation等に固定する。visibilityを組み込むapproachもあるが、sourceの主張は「probe blendingをad-hocな補間として扱うのではなく、**reconstruction errorを最小化するweighting functionを求めるproblem**として扱う」こと。

最終systemはprobe hierarchy + probe lighting + **learnedまたは別形式で表現されたweighting function**からなる。

---

## 6. Weighting Functions — solveせずlocalにgenerateする（slides 49–59）

### 6.1 まず最適weightを直接solveして性質を見る

weighting functionをpoint discretizationし、gradient descentで直接solveすると、期待通りの性質が現れる。

- probe周辺に**8192 random points**を置く。
- free spaceではsmooth interpolation kernel。
- wallなどboundaryでは止まり、leakしない。
- small obstacleはほぼ無視。
- large obstacleは回り込むようにbend。
- free space内でcontinuous。

ただしこれはglobal optimizationで、overlapする全functionが相互依存する。map全体を同時solveするのはproductionには遅過ぎる。

### 6.2 Key idea: solveではなくgenerate

そこで、各weighting functionを**独立にlocal generation**する。

1. probe centerからvisibleなsupport pointへtrilinear weightを与える。
2. まだcontributionを持たないpointがvisible neighborからweightをgather。
3. hand-tuned Gaussian falloffを使う。
4. source implementationでは**2 diffusion passes**。

挙動はvolumetric scatteringに近く、occluderのedgeを回りながらweightが滑らかに広がる。directly solved functionと完全一致はしないが、sourceのvisual comparisonでは同様のboundary / wrapping behaviorを再現する。

![Weighting Function生成と圧縮](images/neural_lightgrid__weighting_reconstructed_ja.svg)

### 6.3 Visibility計算

このgenerationにはsupport point間visibilityが必要。naive計算はprobe数が多いため高価なので、sourceは次の構成を使う。

- support patternは全probe共通。
- 1 probeあたり**8192 points**。
- 各pointはclosest **32 neighbors**へのvisibilityを持つ。
- connection総数: **262,144**。
- linkを**8-wide BVH**へ格納。
- BVHは**3 levels deep**。
- leafは**16 rays**。
- scene BVHとhierarchical cullingし、geometryへ当たり得るleaf connectionだけregular ray intersection。

Speaker Notesではtypical sceneの**約200K probes**について、このvisibility計算を**under a minute**で実行できるとしている。

### 6.4 Probe lightingはpoint sampleではなくweighted integral

Probeに保存するlightingもglobal solveはしない。weighting function support内のradianceをweighted integrateする。

- 8192 support pointsのうちlightingを直接bakeするのは**256 points**。
- bake set選択に**k-means**を使う。
- bake済lightingをvisible neighborへpropagate。
- 全support pointへlightingが入ったらweighting function値を掛けてsum。

これによりcubemap等でprobe locationをpoint-sampleする方式よりspatial filteringが働き、probe位置の微小変化でradianceが大きく変化するspatial aliasingを抑える。

### 6.5 Weighting functionを3→8→8→1 MLPへ圧縮

Runtime representationは非常に小さいMLP。

```text
local xyz
  ↓
3 → 8 → 8 → 1
    LeakyReLU
  ↓
weight
```

- input: local `xyz`
- hidden: 8 / 8
- output: scalar weight
- activation: **LeakyReLU**
- total network coefficients: **113**
- loss: support point全体に対するL2

Trainingはcustom Adam + custom backpropagation。PyTorchはこの極小networkを大量に処理する用途ではoverheadが大きかった。

Speaker Notesの測定条件: **AMD 5995WX + RTX 3090**。

- CPU PyTorchはcustom CPU codeより**約100× slow**になるケース。
- GPU PyTorchでもcustom CPU codeより**約15% faster**に留まる。

### 6.6 Caveats — geometry内point / probe

Support pointがgeometry内部にある場合はtraining lossへ入れない。optimizerが意味のない領域まで合わせる必要がなくなりtrainingが改善する。validityはlighting calculationの副産物として取得する。

Probe center自体がgeometry内にある場合、center visibility起点のweighting functionは空になり得る。その場合はlighting側を利用する別processを使う。

1. support pointをlighting RGB空間でcluster。
2. largest clusterを選択。
3. 3D空間でconnected componentを求め、largest componentを選ぶ。
4. そのpointへtrilinear initial weight。
5. 通常と同じvisibility diffusion。

これによりprobeをnudgeするhackではなく、weighting function generationのframework内で処理する。

---

## 7. Adaptive hierarchy + Hypernetwork（slides 60–66）

### 7.1 Probe hierarchy

Probeはadaptive hierarchyへ整理する。

- subdivision factor: 各axis **4**。
- 1 node最大 **64 children**。
- max depth: **3 levels**。
- payload brickは3段階。
  - `2×2×2`
  - `3×3×3`
  - `5×5×5`
- neighboring node間でedge / corner probeを共有。

Traversalでは下位へ進みながらsample pointを囲む8 probesを集める。probe sizeが混在する場合もある。

### 7.2 113-coefficient MLPを毎probe直接optimizeするのも遅い

Custom optimizerでもThreadripper上で**60–80 weighting functions / sec**程度。decent-sized mapで約**1 hour**になり、sourceのproduction要求にはまだ遅い。

ここで「weighting function → optimized network coefficients」というtraining process自体をfunctionとして捉え、そのfunctionを別networkで近似する。

### 7.3 Generator Network / Hypernetwork

別のnetworkがweighting functionをinputとして受け、直接113個のrepresentation-network coefficientをoutputする。sourceはこれを**generator network**と呼び、hypernetwork / meta-learningの一種と位置付ける。

Training dataは大量のlevelからweighting functionを生成し、geometryをshiftして追加生成したもの。

- training data: 約**4 TB of weighting functions**。
- offline training: PyTorch / GPU。
- convergenceまで約**18 hours**。
- これは一度だけ行うためproduction bakeのcritical pathではない。
- bake時のinferenceはcustom CPU / SSE implementation。

Generator network自体は:

- **6-layer MLP**。
- hidden width: **512**。
- **LeakyReLU**。
- skip connections。
- input: weighting functionのPCA projection。
- PCA input: **512 coefficients**。
- output: **113 network coefficients**。

Speaker Notesではarchitectureは多少変更しても比較的resilientで、このsize付近がquality / evaluation timeのsweet spotだったとする。

Generator outputが常にperfectとは限らないため、元weighting functionへ実際にevaluationしてerrorを検査できる。leakやerrorが大きい場合は、generator outputをinitial valueとして追加Adam refinementを行う。

最終pipelineは:

```text
Generated weighting function
          ↓
   Generator network
          ↓
 first-pass 113 coeffs
          ↓
error/leak check
      ├─ OK → ship
      └─ NG → Adam refinement
```

---

## 8. Results — quality / bake time / memory / runtime（slides 67–81）

### 8.1 Visual results

Sponzaではprobe densityがかなり低い状態でも、per-pixel debug evaluationで大きなleaking artifactを出さずにreconstructionできた。Ground truthは当然高品質だが、memory量に対してsourceはacceptableと評価する。

Cornell Box比較ではDDGIのdiffuse componentと比較している。DDGIはlow-resolution octahedral depth mapからoccluded probeをrejectし、implicit weightingを作る。

#### Cornell Box — 2×2×2 probes

| Method | Memory | Source observation |
|---|---:|---|
| DDGI | ~8.5 KB | low probe densityでdiscontinuity artifact |
| NLG | ~4 KB | error magnitudeは近いが、errorがsmoothに変化 |
| Ground truth | — | reference |

#### Cornell Box — 9×9×9 probes

| Method | Memory |
|---|---:|
| DDGI | ~750 KB |
| NLG | ~183 KB |
| Ground truth | — |

高densityではNLGとDDGIの見た目はかなり近いが、NLGのmemoryが小さい。

Slides 74–78ではshipped mapの例を複数提示する。sourceはこれらをdemonstration目的でper-pixel evaluationしており、production runtimeでは通常その使い方をしない。slide 78ではprobe配置も表示し、低密度gridでの結果を示す。

### 8.2 Precomputation timings

測定machine: **64-core AMD 5995WX**。

| Scene | No. probes | Visibility | Function generation | Lighting | No. functions | Generator network | No. functions to refine |
|---|---:|---:|---:|---:|---:|---:|---:|
| Scene A | 138,645 | 22 s | 7 s | 62 s | 49,211 | 1.8 s | 3,186 |
| Scene B | 193,162 | 46 s | 10 s | 84 s | 98,721 | 3.8 s | 4,070 |
| Scene C | 386,922 | 93 s | 20 s | 152 s | 223,992 | 8.5 s | 11,002 |
| Scene D | 33,815 | 7 s | 2 s | 17 s | 19,071 | 0.5 s | 2,562 |
| Scene E | 301,138 | 86 s | 16 s | 114 s | 143,868 | 5.3 s | 8,074 |

Probe数とfunction数が異なるのは、identical weighting functionをcombineするde-duplication passがあるため。

Speaker Notesではgenerator networkのthroughputを同machineで**約60K probes / sec**、direct network optimizationを**約50–60 probes / sec**と説明する。Generator networkがなければproductionで実用的ではない。

Lighting bakeは非常に頻繁に発生し、compute farmへ全て回すのではなく、他のbaking同様**lighterのlocal machine**で成立することも重要なproduction requirementだった。

### 8.3 Memory

| Scene | No. probes | No. functions | NLG memory | Old tetrahedron memory | DDGI memory |
|---|---:|---:|---:|---:|---:|
| Scene A | 138,645 | 49,211 | 31.2 MB | 58.9 MB (188%) | 139 MB (445%) |
| Scene B | 193,162 | 98,721 | 57.0 MB | 81.3 MB (142%) | 195 MB (342%) |
| Scene C | 386,922 | 223,992 | 125 MB | 163 MB (130%) | 390 MB (312%) |
| Scene D | 33,815 | 19,071 | 10.6 MB | 15.5 MB (146%) | 34.1 MB (322%) |
| Scene E | 301,138 | 143,868 | 84.5 MB | 126 MB (149%) | 303 MB (359%) |

PercentはNLG memory基準。Speaker Notesではold systemに対し通常**約33% memory saving**と説明する。DDGIはprobeごとにunique 2-channel depth bufferを持ち、source Notesではこれがprobeあたり合計**約1 KB**になるためmemory costが高い。

### 8.4 Runtime timings — MLP representation

#### Per-pixel evaluation at 1080p

| Platform | Hierarchy traversal | Function eval | Total cost |
|---|---:|---:|---:|
| PlayStation 4 Pro | 1.75 ms | 3.35 ms | **5.10 ms** |
| PlayStation 5 | 0.58 ms | 0.98 ms | **1.56 ms** |
| RTX 3090 | 0.39 ms | 0.51 ms | **0.90 ms** |

#### Production-like resampled path

| Platform | Probe count | Total cost |
|---|---:|---:|
| PlayStation 4 Pro | 63,528 | **0.22 ms** |
| PlayStation 5 | 66,395 | **0.08 ms** |
| RTX 3090 | 65,655 | **0.06 ms** |

Speaker Notesでは通常lookup数だとtimingがnoiseへ埋もれるため、measurement時はlookup workloadを**64×**に増やしたと説明する。Per-pixel側は特にPS4 Proで高価だが、productionではauxiliary textureへresampleするため問題を避けている。

![Neural Light Gridの主要Performance](images/neural_lightgrid__performance_reconstructed_ja.svg)

---

## 9. Alternative representation — Product Field（slides 82–91）

MLPは非常に小さいとはいえ、per-pixel evaluationにはまだ高価。そこでworkの終盤に別representationを検討する。

### 9.1 ReLU Fields

sourceはKarnewar 2022の**ReLU fields**を参照する。real-valued spatial functionをtexture field + non-linearityで表し、lookupとnon-linearityだけなので非常に高速で、discontinuityも表現しやすい。

ただしsourceは、reconstructed functionのgradientがdiscontinuityへ常にperpendicularになるという制約を問題視する。典型的weighting functionのようなsmooth regionと斜めのhard boundaryを同時に扱うのに不向き。

### 9.2 Product Field

ReLU fieldへもう1つlearned fieldを追加する。追加fieldはsigmoidで`[0,1]`へ入れる。source Notesではsigmoidはstrictly necessaryではないが、2 field間のlearning rateを揃えtrainingをstableにするため使う。

Final functionは2つの積。

```text
Product Field = ReLU-like field × sigmoid field
```

ReLU側が主にhard edge、sigmoid側がsmooth areaを担当し、arbitrary discontinuityとsmooth variationの両方を表現できる。

### 9.3 Variable resolution

MLPはprobeごとに固定113 coeffsだが、Product Fieldはcomplexityに応じてresolutionを変えられる。

Source例:

- `3×3×3`
- `5×5×5`
- `7×7×7`
- `9×9×9`

Simple weighting functionはlow resolution、complex functionはhigher resolutionを割り当てる。

Generator / hypernetworkの仕組み自体は維持するが、resolutionごとに別generator networkが必要。source implementationでは**4 hypernetworks**を評価し、error curveがflattenするresolutionを選ぶ。必要ならAdam refinementし、stuckしたらresolutionを上げる。

Sourceは、このautomatic resolution selectionがdirect Adam optimizationで得られる最適resolutionと一致しない場合があり、まだ改善余地があると明示する。

### 9.4 Runtime — Product Field

| Platform | Hierarchy traversal | Function eval | Total cost |
|---|---:|---:|---:|
| PlayStation 4 Pro | 1.75 ms | 0.50 ms | **2.25 ms** |
| PlayStation 5 | 0.58 ms | 0.21 ms | **0.79 ms** |
| RTX 3090 | 0.39 ms | 0.10 ms | **0.49 ms** |

Function evaluationは大幅に軽くなり、hierarchy traversalがdominantになる。

しかしproductionで実際に使うresampled pathではMLP版のcost自体が既に非常に小さいため、sourceは**performance savingがminuscule**と判断し、移行costを払うmotivationがなく、現時点では**MLP versionを継続使用**している。

### 9.5 Drawbacks

Neural Light Gridは結局volumetric representationであり、旧方式よりsharpでもleakは完全には消えない。

Sourceのuse caseではsurface直上を直接reconstructせず、別structureへresampleするため多少sloppyでも許容でき、refinementを省けるprobeも多い。しかしper-pixel surface reconstructionへ使うなら、より高精度representationと追加optimizationが必要になる。

---

## 10. Conclusions（slides 92–97）

sourceの結論は、**novel ML-based solutionをproductionへshipできた**こと自体は成功。しかしMLはsilver bulletではなく、production constraints / hardware constraintsを考えると、何にでも適用できるわけではない。

### Costと期待値

- trainingもinferenceもcompute costが高い。
- modern MLはmassively over-parameterized modelへ強く依存する。
- high-performance runtime applicationとは相性が悪い場合がある。
- それでもsweet spotは存在する。
- limited compute budgetではnetworkへ期待し過ぎないことがspeakerの最大のlesson。
- 失敗した古いideaも、得た知見を使って再挑戦したい余地はある。
- ただしML explorationは「もう少しで解けそう」に見えて深く入り込みやすいrabbit holeでもある。

### GamesでMLをどう見るか

Speakerの見方はdomain別に異なる。

- **Production / authoring process**: 強く肯定的。将来はMLなしで多くを行うのが難しくなると見る。
- **Runtime animation / physics / gameplay**: 有望。ただしscopeはかなり小さくなる。
- **Rendering**: 非常に限定的。
  - super-resolution / antialiasing
  - 一部post effects
  - very small targeted models

Networkは本質的に大きなmatrixと大量training dataを使うため、**60 Hz runtimeで何でもon-the-fly生成するのはtoo much**。Speakerはregular renderingがAI renderingへ近い将来全面置換されるとは考えていない。

### Acknowledgements

- Danny Chan
- Adrien Dubouchet
- Natalya Tatarchuk
- Sébastien Lagarde
- Marco Salvi
- Jennifer Velazquez
- Julie Haining
- Lisa Moir
- Iki Ikram

Slide 97はQ&A titleのみで、固有technical contentはない。

---

## 11. Production-oriented takeaway

この資料の中心は「neural representationを使えばlightingを圧縮できる」という一点ではない。

Sourceが実際に辿った流れは:

```text
高周波radianceを小networkで直接再構成
        ↓
qualityは出るが bake / training costで破綻
        ↓
latent representation + shared decoder
        ↓
decoder computeで破綻
        ↓
要求を下げ、低周波Light Gridへtargetを絞る
        ↓
probe valueではなく weighting function を改善
        ↓
global solveをlocal generationへ変換
        ↓
3→8→8→1 MLPへ圧縮
        ↓
Hypernetworkで「trainingそのもの」を近似
        ↓
production bake / memory / runtime budgetへ到達
```

つまりsourceのproduction lessonは、**MLへ複雑なsignal生成を丸投げするのではなく、既存rendering formulationを整理して「small modelが得意な局所problem」へ問題を変形すること**にある。これはspeakerが明示する失敗・pivot・shipping結果をsource順に要約したものであり、source外の一般化を追加していない。
