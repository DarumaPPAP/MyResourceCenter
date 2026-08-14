# Neural Light Grid — ProductionでMLから実用的なLightingを引き出すまで

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full (slides 1-97; Google Drive readable extraction with speaker notes)
coverage_status: complete
language: ja
source_id: gdrive://1nMUHUxJDiHzFET5cQwUanW4652DuL9zU
source_evidence_sha256: d9ae79858c44139712a8674bec819ff0572e0956b232da4398845dfe86f4e5b5
-->

## この資料で分かること

- 高解像度RadianceをNeural Networkへ丸ごと圧縮する案が、品質ではなく**Bake・Training・Runtime・Memoryの同時制約**で失敗した経緯。
- MLの適用先を、低周波かつ非同期lookupされるLight Gridの**geometry-aware weighting function**へ絞った理由。
- Irradiance Volumeの補間をad-hocなprobe rejectionではなく、`Φp`と`Lp`によるreconstruction optimizationとして捉え直す方法。
- 8192 support points、近傍visibility、2-pass diffusionから、wallで止まりfree spaceで滑らかなweighting functionを局所生成するPipeline。
- `3 → 8 → 8 → 1`のtiny MLP、PCA 512係数、generator/hypernetwork、条件付きAdam refinementで、per-probe trainingを償却する設計。
- Adaptive Hierarchy、probe radianceのsupport積分、invalid point / probe-inside-geometry処理など、Productionで必要になった周辺設計。
- 5995WX、PlayStation 4 Pro / 5、RTX 3090で示されたPrecompute・Memory・RuntimeのSource値と、その読み方。
- Product Fieldはper-pixel評価を速くしたのに、実運用ではMLPから移行しなかったDecision Trail。

## 要点 — 成功したのはModelを大きくした時ではなく、問題を小さくした時

この講演の中心は「Neural NetworkでLightingを圧縮できた」という成功談だけではない。むしろ、複雑なRadianceを小さなModelへ押し込み、あと少し品質を上げるためにModelやDataを増やす、という一連の試行がProduction制約に負けた記録である。

最終的にShippingへ到達したNeural Light Grid（NLG）は、MLへLighting全体を生成させない。既存のprobe-based lightingが苦手だった**geometryをまたがないweighting**だけをsmall modelへ持たせる。高価な評価はper-pixelで行わず、既存Light Gridと同じく3D textureへresampleする。このScope reductionが、品質・線形性・Bake時間・Runtimeを同時に成立させた。（slides 38–48）

## 制約と設計目標

Call of DutyのDiffuse Indirect Lightingは、lightmapsと複数のvolumetric representationへ大きく依存する。Precomputed Lightingは開発時に重い計算を済ませ、Runtimeではlookupだけで高品質を得られる。一方、講演時点のreal-time GIは、60 Hzとmobileからhigh-end PCまでの広いHardware範囲へ十分scaleしない、というのが出発点だった。

したがってGoalは単純な「MLで再構成できるか」ではない。

- Runtimeは60 Hzのbudget内に入ること。
- Low-endを含む広いHardwareへscaleすること。
- 高解像度化で従来方式のMemory限界を越えること。
- Productionで繰り返せるBake / Authoring時間であること。
- 既存Lighting Pipelineが必要とするlinearityやcompositingを壊さないこと。

この5条件は後付けの評価項目ではなく、各Prototypeを却下するGateになった。（slides 10–13, 29, 35–45）

## 背景 — 小さなModelでもCostは急増する

講演はNeural Networkを、parametric layerを順に適用するAlgorithmとして説明する。Matrix Multiplyが中心ならwidthを2倍にしただけでも演算量はおおむね4倍になり、Trainingはさらに反復を必要とする。Graphicsの60 Hz Budgetから見ると、「研究分野ではsmall model」に見える128-wideや512-wideも軽くない。（slides 16–19）

このCost modelを忘れると、品質不足に対して「もっと大きなDecoder」「もっと多いData」で応答し続け、Productionから遠ざかる。

## 試行1 — RadianceそのものをVoxel MLPへ圧縮する

最初の案は、約`4 × 4 × 4 m`のVoxelごとに高解像度RadianceをBakeし、local positionとdirectionからRGBを返すMLPへ格納するものだった。Prototypeは`Input → 128 → 128 → Output`、ReLU。見た目は良く、高周波なsecondary lightingをnetwork coefficientsから復元できた。（slides 21–23）

しかしper-pixel評価はPS4で「数ms」級となり実用外だった。そこで次の二段構成へ変えた。

1. Camera周辺のvirtualized volumeへNetworkを低頻度評価する。
2. `4 × 4 × 4 texel` page missを検出し、翌frameのcompute jobでpageを埋める。
3. Surface normalがまだない段階で保存するため、RGBではなくSpherical Harmonics（SH）を出力する。
4. Final shadingはtexture lookupとSH evaluationだけにする。

SH係数を直接学習するとband間のrange差が問題になるため、9 directionsのdiffuse RGBを出力してSHへ変換する方が良かった。暗部を無視しやすいstraight L2より、SMAPEのようなrelative metricも候補として挙げられている。（slides 24–25）

Runtime側は改善した。128 bricks/frameを生成してpoppingを避ける例はPS4で約1 msだった。一方でVoxel boundaryやcascade boundaryのdiscontinuity、遠距離でVoxelが大きくなった時のlight leak、未収束training由来のnoiseが残った。（slides 26–28）

### RuntimeはCacheで救えたが、Authoringは救えない

小規模test sceneの実測が決定打だった。

- 1-inch密度のLighting Bake: **1–2 h / 32-core i9（CPU Bake）**
- 約500 voxelsのNetwork Training: **約16 h / Titan RTX**
- 1 voxelのTraining: **約2 min**
- 同じtest sceneの通常Bake: **約20 s**

1桁高速化できてもProduction目標からなお1桁以上遠い。品質が良いことでは、このAuthoring差を埋められなかった。（slide 29）

![Radiance全体から低周波のLight GridへScopeを縮めたDecision Trail](./images/neural_lightgrid__pivot_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。Prototype固有の測定条件を併記。*

## 試行2 — Latent RadianceとShared Decoder

次はBakeそのものをML化するため、GQN（Generative Query Network）的な考えをRadianceへ適用した。複数のLighting observationからGaussian latent representationを作り、varianceが大きければsampleを追加し、最終的なmeanだけをVoxelへ保存する。Runtimeは全Voxelで共有するDecoderを使う。（slides 30–32）

Encoder側は、free spaceでは少ないsampleでlow variance、complex geometryではより多くのsampleが必要という期待に近い挙動を示した。しかしDecoderがRadianceを十分復元できない。ArchitectureやDataを変えても、qualityを得るにはDecoderのexpressive powerを上げる必要があった。（slides 33–34）

Sourceが示す破綻点は明確である。

- `6 layers × 512-wide`: PS4で`4 × 4 × 4 brick` 1個のDecodeが**約3 ms**
- Visual stabilityに必要な128 bricks: **300 ms超**
- 768 / 1024-wide級: 1 brick **約10 ms**でも品質不足

Smaller voxels、Convolution、Autoencoder / VAE、LSTM、Transformer、Normalizing Flow、Input Encodingなども試したが、見込みが出る時点でPrecompute・Runtime・Memoryの少なくとも1つが桁違いに高かった。（slides 35–38）

## Pivot — Light Gridへ適用先を絞る

ここで結論を「MLは使えない」とはしなかった。**複雑で詳細なSignalを極端に圧縮した表現から復元させるScopeが大きすぎた**と捉え直した。（slides 39–40）

既存Lighting群のうちLight Gridには、small modelが成立しやすい条件があった。

- Dynamic objectsとvolumetric effects向けの低周波Signal。
- Lookupはper-pixelではなく、1 frameあたり数万回程度。
- すでに非同期評価し、Final Shaderが読む3D textureへresampleしている。
- Lightmapや遠距離Skylightより、Memory・Streaming・probe rejectionに改善余地がある。

Grid nodeごとにNetworkを置くPrototypeは、wallでRadiance discontinuityを表現し、leakを抑えた。しかしNetwork representationはnon-linearで、既存PipelineがRuntime Light Compositingに使うlinearityを壊す。これが最後のScope調整を促した。（slides 41–45）

## 核心 — Probe再構成を最適化問題として扱う

従来のIrradiance Volumeはprobe valuesをtrilinear interpolationし、wall越しのleakへvisibility rejectionやlookup positionのnormal方向nudgeを足しがちだった。講演はこの問題を「補間hack」ではなくReconstruction Optimizationとして捉える。（slides 46–48）

Speaker notesの説明を概念式へ再記述すると、domain `S`上で次の近似を考える。

\[
\hat{L}(x) = \sum_p \Phi_p(x) L_p
\]

- `L(x)`: Ground-truth radiance
- `Lp`: Probe `p`へ保存するradiance
- `Φp(x)`: Position `x`におけるprobe `p`のweighting function
- Goal: `S`全体で`L`と`L̂`のlossを最小化する

通常のIrradiance Volumeは`Φp`を固定trilinear kernelとする。NLGは、Geometryを反映する`Φp`を明示的な表現へ置き換える。Probe data `Lp`は線形にblendできるため、NetworkでRadianceそのものを表す案と違ってRuntime Compositingを保てる。

## Weighting Function — 解くのではなく局所生成する

8192 random support pointsで`Φp`を直接Optimizationすると、望ましい形が得られた。

- Free spaceではtrilinear kernelに近く滑らか。
- Wall boundaryで急に停止し、反対側へleakしない。
- 小障害物はおおむね無視する。
- 大きい障害物では回り込む。

しかし各probeのfunctionが重なって相互作用するため、これは巨大なGlobal Solveになる。正しいがProductionには遅すぎる。（slide 49）

採用案は、Global Solveに似た性質を**probeごと独立に生成**する方法だった。

1. Probe周囲に共有patternの8192 support pointsを置く。
2. Probe centerからvisibleなpointへtrilinear weightを与える。
3. まだ寄与のないpointが、visibleなnearest neighborsからweightをgatherする。
4. Hand-tuned Gaussian falloffを使うDiffusionを2 passes行う。
5. 得たDiscrete `Φp`をcompact representationへ変換する。

これによりGlobalな相互依存を切り、Bakeを局所Taskへ分解する。（slides 50–54）

![Visibility-aware Weightingを生成してTiny MLPへ変換するData Flow](./images/neural_lightgrid__weighting_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。Sourceのsupport point数、近傍数、Network構造を保持。*

## Visibility — 262,144 LinksをそのままRay Testしない

各support pointはclosest 32 neighborsへのvisibilityを持つ。8192 pointsなら1 probeあたり`8192 × 32 = 262,144` connectionsで、map全体は数十万probeになり得る。（slide 55）

Accelerationは次の組合せである。

- 全probeで同じsupport point patternを共有する。
- 近傍をclosest 32へ限定する。
- Linksを8-wide BVHへ格納する。
- BVHは3 levels、leafは16 rays。
- Link BVHとScene BVHを階層的に判定し、Geometryに当たる可能性があるleaf connectionだけ個別ray testする。

Sourceは約200k probesの典型Sceneで、全intersectionを1分未満としている。ただしScene複雑度や正確なHardware条件はslide 55では追加提示されていないため、一般保証値ではない。

## Probe Lighting — Support上でRadianceを積分する

`Φp`だけを局所生成しても、`Lp`をprobe centerのcubemapから単純point sampleすると、probe位置の微小変化で結果が大きく変わるspatial aliasingが残る。（slide 56）

NLGではprobe support上でLightingを積分する。

1. 8192 support pointsのうち256をk-meansで選ぶ。
2. 選択点だけlow-quality lightingをBakeする。
3. Mutual visibilityを使ってvisible neighborsへLightingを伝播する。
4. 各pointのLightingへ`Φp`を掛けてsumし、Probe Radiance `Lp`を作る。

高価なLighting計算を256点へ集中しつつ、support全体のfiltered signalを作るため、probe centerだけのsamplingより位置依存を抑える。

## Tiny MLP — General Frameworkより固定構造を最適化する

Discrete `Φp`のRuntime表現は極小のMLPである。（slide 57）

```text
local xyz
  → 8-wide LeakyReLU
  → 8-wide LeakyReLU
  → 1 scalar weight
```

つまり`3 → 8 → 8 → 1`。Support points上のweightへL2 lossでfitする。

この規模ではGeneral-purpose Frameworkのoverheadが支配する。Sourceの`AMD 5995WX + RTX 3090`比較では、PyTorch CPUはcustom CPU実装より約100倍遅く、PyTorch GPUもcustom CPUより15%速いだけだった。そこでAdamとbackpropagationを固定構造向けに独自実装した。

## Edge Cases — 無効領域とProbe inside Geometry

### Geometry内部のSupport Point

Support pointがGeometry内部なら、その点をlossへ入れない。Networkは利用されない領域で任意の値を取り、valid領域へcapacityを使える。ValidityはLighting calculationの副産物として得る。（slide 58）

### Probe center自体がGeometry内部

Center visibilityから開始すると空のweighting functionになるため、別initializationを使う。（slide 59）

1. 全support pointsのLightingを生成する。
2. RGB spaceでclusterする。
3. Largest clusterを選ぶ。
4. 3D spaceのconnected componentsを求め、largest componentを選ぶ。
5. そのcomponentへtrilinear initial weightを与える。
6. 通常と同じDiffusionを行う。

Brightness discontinuityとspatial connectednessの両方でseed領域を選び、probe positionのnudgeへ依存しない。

## Adaptive Hierarchy — Probe密度とPayloadを変える

Probeは各axisをfactor 4でsubdivideするTreeへ配置するため、1 nodeは最大64 childrenを持つ。Maximum depthは3 levels。（slide 60）

Node payloadのprobe brickは次の3段階。

| Payload | 構成 |
|---|---|
| `2 × 2 × 2` | corner probes |
| `3 × 3 × 3` | centerを含む追加probe |
| `5 × 5 × 5` | より高密度なprobe grid |

Neighboring nodesはedge / corner probesを共有する。RuntimeはTreeを下降し、異なるsizeを含み得る8 probesを集めてWeightを評価する。

## Generator Network — Training Process自体を近似する

Custom optimizerでもper-functionのdirect trainingはThreadripperで60–80 functions/s、decent-size mapで約1 hだった。（slide 61）

そこで`weighting function → tiny MLP coefficients`というTraining Process自体を別Networkで近似する。講演ではGenerator Networkと呼び、Hypernetworkの一種として扱う。（slides 62–66）

### Offline Training

- 複数LevelとGeometry shiftから約**4 TB**のWeighting Function dataを生成。
- PyTorch / GPUでend-to-end training。
- Convergenceまで約**18 h**だが、一度だけ実行。
- Networkは6-layer MLP、LeakyReLU、skip connections。
- InputはWeighting FunctionのPCA projection、先頭**512 coefficients**。
- Bake時はcustom CPU / SSE evaluation。

### Conditional Refinement

Generator出力をTarget Weighting Functionへ評価し、Errorが高い場合やwall leakを検出した場合だけ、そのcoefficientsを初期値としてAdamを追加実行する。

つまり「全probeをiterative optimize」から、「ほとんどはone-shot、outlierだけrefine」へ変えた。MLはRuntime表現だけでなく、Authoring計算の償却にも使われている。

## 品質結果 — Visual比較の読み方

SourceはSponzaについて、低probe densityでも結果はacceptableでleaking artifactがないと明記する（slide 68）。一方、slides 74–78はshipped mapsをper-pixel評価で示すdemonstrationだと説明するだけで、保持しているtext / speaker notesから画質やleak有無は判定できない。Cornell Boxでは次の比較を報告する。（slides 68–78）

| Probe grid | DDGI | NLG | Sourceの観察 |
|---|---:|---:|---|
| `2 × 2 × 2` | 約8.5 KB | 約4 KB | Error magnitudeは近いが、NLG側はsmoothに変化 |
| `9 × 9 × 9` | 約750 KB | 約183 KB | 見た目は近く、NLGのMemoryが小さい |

このWorkspaceではoriginal slide rasterをhash-verifiable artifactとしてmaterializeしていないため、Visual差を再描画していない。SponzaとCornell Boxに関する記述はspeaker notesが明示したSource-reported observationである。Shipped-map slidesはdemonstrationの存在だけを記録し、見た目の品質やleakについて追加主張しない。表のMemory値とはEvidenceの強さを分けて読む。

## Precompute — Generator NetworkがProductionを成立させる

次はすべて`64-core AMD 5995WX`のSource値。（slide 79）

| Scene | Probes | Visibility | Function生成 | Lighting | Functions | Generator | Refine対象 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 138,645 | 22 s | 7 s | 62 s | 49,211 | 1.8 s | 3,186 |
| B | 193,162 | 46 s | 10 s | 84 s | 98,721 | 3.8 s | 4,070 |
| C | 386,922 | 93 s | 20 s | 152 s | 223,992 | 8.5 s | 11,002 |
| D | 33,815 | 7 s | 2 s | 17 s | 19,071 | 0.5 s | 2,562 |
| E | 301,138 | 86 s | 16 s | 114 s | 143,868 | 5.3 s | 8,074 |

Probe数とFunction数が違うのは、同一Weighting Functionをdeduplicateするため。Generatorは約60k probes/s、direct optimizationは同一Machineで50–60 probes/sと説明され、Generatorがなければlocal Bake workflowへ入らない差である。

## Memory — Scene別のSource Table

PercentはすべてNLG比。（slide 80）

| Scene | NLG | 旧Tetrahedron | DDGI |
|---|---:|---:|---:|
| A | 31.2 MB | 58.9 MB（188%） | 139 MB（445%） |
| B | 57.0 MB | 81.3 MB（142%） | 195 MB（342%） |
| C | 125 MB | 163 MB（130%） | 390 MB（312%） |
| D | 10.6 MB | 15.5 MB（146%） | 34.1 MB（322%） |
| E | 84.5 MB | 126 MB（149%） | 303 MB（359%） |

Sourceは旧System比で通常約33% Memoryを節約するとまとめる。DDGIはprobeごとにuniqueな2-channel depth bufferを持ち、合計約1 KB/probeになることが差の理由として挙げられている。

## Runtime — Per-pixelではなくResampleして使う

Sourceの1080p MLP per-pixel評価。（slide 81）

| Platform | Hierarchy traversal | Function eval | Total |
|---|---:|---:|---:|
| PlayStation 4 Pro | 1.75 ms | 3.35 ms | 5.10 ms |
| PlayStation 5 | 0.58 ms | 0.98 ms | 1.56 ms |
| RTX 3090 | 0.39 ms | 0.51 ms | 0.90 ms |

実運用はper-pixel評価ではなくAuxiliary Textureへresampleする。Source tableの`Resampled (×64)`測定は次の通り。

| Platform | Probe count | Total |
|---|---:|---:|
| PlayStation 4 Pro | 63,528 | 0.22 ms |
| PlayStation 5 | 66,395 | 0.08 ms |
| RTX 3090 | 65,655 | 0.06 ms |

Speaker notesは、通常負荷では測定noiseに埋もれるためworkloadを64倍にしたと説明する。この値を単純に64で割って保証値にせず、**評価回数を削るArchitectureが支配的**というEvidenceとして読む。

![MLP・Product Field・Resampled MLPのRuntime Cost](./images/neural_lightgrid__performance_reconstructed_ja.svg)

*原資料の技術内容を基に日本語で再構成。Zero baselineとSourceの測定条件を保持。*

## Alternative — Product Field

MLP評価はper-pixelではまだ高い。そこでReLU Fieldを検討した。ReLU Fieldはtexture lookupとnon-linearityだけで速くdiscontinuityを表せる一方、reconstructed functionのgradientがdiscontinuityへ常に垂直になる制約があり、典型的な2D/3D Weighting Functionを表しにくい。（slides 82–84）

NLGのProduct Fieldは、ReLU Fieldへもう1つのlearned fieldを足す。追加Fieldをsigmoidで`[0,1]`へ寄せ、両者の積でWeighting Functionを表す。

- ReLU component: hard edgeを主に担う。
- Sigmoid component: smooth regionを主に担う。
- Resolutionは`3³ / 5³ / 7³ / 9³`などをFunction複雑度ごとに選べる。
- Resolutionごとに別Hypernetworkを持ち、全候補を評価する。
- Errorが高ければAdam refinementし、行き詰まればresolutionを上げる。

1080p per-pixel totalは次まで下がった。（slide 88）

| Platform | MLP | Product Field |
|---|---:|---:|
| PlayStation 4 Pro | 5.10 ms | 2.25 ms |
| PlayStation 5 | 1.56 ms | 0.79 ms |
| RTX 3090 | 0.90 ms | 0.49 ms |

それでもProductionはMLPを継続した。実Use Caseは既にResampleしており、Function Evaluation差がFrame全体で僅少だったうえ、Representation移行にはnon-zero production costがあるためである。（slides 89–90）

これは「最速Representationを選ぶ」のではなく、**End-to-end workloadで価値が出るか**を採用条件にするDecisionである。

## 残る制約

最終方式もVolumetric Representationであり、よりsharpでもleakし得る。Shipping use caseはSurface上で直接reconstructせずAuxiliary Structureへresampleし、wall直近の値を厳密に使わないため、Refinementを一部省ける。（slide 91）

Per-pixel reconstructionへ転用する場合は条件が変わる。

- Surface近傍でより高精度なWeightingが必要。
- Generatorのfirst passだけに頼れないprobeが増える。
- Adam refinementや高resolution representationのCostが増える。
- Hierarchy traversalもFunction Evaluationと別の支配項になる。

したがってSourceのPerformanceは、任意のProbe GI一般ではなく、このResampled Light Grid use caseに結び付けて読む必要がある。

## Decision Trail

| Problem | Attempt | Source Result | Decision |
|---|---|---|---|
| 高周波Radianceをcompactに保存したい | VoxelごとのRadiance MLP | 見た目は良いが、1–2 h Bake + 約16 h Training | Reject |
| BakeもML化したい | GQN型latent + shared Decoder | Qualityに必要なDecoderでPS4 Runtimeが破綻 | Reject |
| Small modelで実用的価値を出したい | 低周波・非同期のLight Gridへ対象変更 | Reconstructionは改善するがNetwork自体はnon-linear | Scopeをさらに縮小 |
| Irradiance Volumeのleakを統一的に扱いたい | `Φp`をGlobal Solve | 望ましいFunctionだが全Functionが相互依存 | Local generationへ変更 |
| Local `Φp`をcompactにしたい | `3→8→8→1` tiny MLP | 表現可能だが個別Trainingが約1 h/map | Generatorで償却 |
| Generatorのrare failureを処理したい | One-shotだけで完了 | 一部でError / leak | Error check + Adam fallback |
| Per-pixel evalをさらに速くしたい | Product Field | 数値上高速だがResampled use caseでは差が僅少 | MLPを継続 |

## 結論 — MLの価値はScopeの選び方で決まる

講演は、MLをProductionへ持ち込めた一方でSilver Bulletではないと結論づける。TrainingとInferenceはいずれもComputeを大量に使い、Modern MLのoverparameterized modelはHigh-performance Runtimeと自然には噛み合わない。（slides 93–95）

Sourceが示すSweet Spotは次の性質を持つ。

- Target functionが明確で、Modelをvery smallにできる。
- Evaluation frequencyをper-pixelより大幅に下げられる。
- OutputをTarget Functionへ直接評価し、Errorを検出できる。
- Expensive fallbackを全件ではなくoutlierだけへ限定できる。
- 既存SystemのlinearityやCompositing contractを残せる。
- 最速Algorithmではなく、Production移行Costを含むEnd-to-end価値で判断できる。

NLGのNoveltyはTiny MLP単体より、**問題の切り方、局所生成、amortized training、検証可能なfallback、低頻度resampling**を一つのProduction Systemへまとめた点にある。

## 情報境界

- Sourceは`Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`、全97 slidesとspeaker notes。Google Drive file IDは`1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`。
- Driveで確認したMIMEは`application/vnd.openxmlformats-officedocument.presentationml.presentation`、byte sizeは`155,098,920`、modified timeは`2026-08-07T03:27:41.000Z`。
- Hash authorityは`sources/evidence/DOC-0D8A799A6DFF/source-extract.md`。SHA-256は`d9ae79858c44139712a8674bec819ff0572e0956b232da4398845dfe86f4e5b5`。
- ConnectorはOriginal PPTXのbinary checksumを返さなかったため、Original binary hashは未確認。Source-faithful readable extractionをWorkspaceへ固定し、全Evidenceをslide rangeへ結び付けた。
- 本文の式はslide 47のspeaker notesが説明するsymbolsとweighted-sum objectiveを可読形へ再記述した概念式で、失われたtypesettingを推測復元したものではない。
- slides 68–78のScreenshot / Visual comparisonはOriginal rasterをWorkspaceへmaterializeしていない。品質記述はSource-reported observationとして区別し、画像を推測再描画していない。
- 3点のSVGはOriginal Figureではなく、Source Factから構成した再構成図。CaptionとFigure metadataで境界を明示している。
- Performance / Memory値は各slide記載のHardware・Resolution・Scene条件に限定され、他Platformや別GI systemへの一般保証ではない。
- 外部資料による補完は行っていない。一般的なBest PracticeでSource不足を埋めていない。
