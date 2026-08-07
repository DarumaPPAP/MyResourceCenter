# Speeding up Path Tracing via ORCA

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: PathTracing, ORCA, RadianceCache, GPUHashMap, VoxelHierarchy, EASeed
level: research-to-production / implementation
engine: Halcyon / F1 / EA internal
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Online Radiance Cache Accelerationで<<1 SPPへpath tracingを落とす方法
- multi-scale voxel radiance cacheとGPU hash mapの構築
- Sparse pathとReconstruction pathへpixelを分配するbudgeting
- PS5 Pro / Xbox Series Xでの実測performance

## 実装・設計へ持ち帰るポイント
- cacheを毎frame再構築することでhistory latencyを避けつつdynamic sceneへ追従できる
- 最小voxelからcoarse voxelへ探索するhierarchyで少数seed pathから高hit率を得る
- specular重要度を使ったsampling probabilityを総予算へrenormalizeするとframe costを安定化できる

## 読むときの注意点
- reconstruction ray自体が低速hardwareでは大きなcostになる
- coarse voxelはthin-wall/light leakを起こすためfirst-hit + direction hash等の制約が重要
- fireflyをcacheへ注入すると広範囲へ汚染するのでweighting/clamp戦略が必要

## 検索キーワード

`PathTracing`, `ORCA`, `RadianceCache`, `GPUHashMap`, `VoxelHierarchy`, `EASeed`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


## Online Radiance Cache Acceleration

- **原資料**: `ORCA Siggraph r3.4_ Advances.pptx`
- **講演者**: Jon Greenberg / EA SEED
- **主題**: Real-Time Path Tracingを`<< 1 SPP`へ落とすためのmulti-scale Radiance Cacheとpath reconstruction
- **状態**: 発表時点で複数internal rendererへintegration済み。F1でのORCA accelerationはWIPで、shipping保証ではない。

> 技術名・変数名・shader code・`SHARC`, `VCM`, `MLT`, `GPU HashMap`などは英語表記を維持しています。

## 1. 問題設定

Real-time Path Tracingは通常:

- 1 SPP程度でも高価
- strong denoising前提
- high-end GPU向け
- resolution/upscalerへ強く依存

となる。

ORCAの目標は、primary visibility/direct lightingはraster/G-Bufferに任せつつ、**indirect path tracingを1 SPPより大幅に少ないpath数へ落とす**こと。

発想の背景にはoffline rendererで使われるpath reuseがある。

- Vertex Connection and Merging (VCM)
- Metropolis Light Transport (MLT)
- Path Filtering

共通する考えは「すでに高価なpathを生成したなら、その情報を他pixelでも再利用する」こと。

## 2. RayMachineからの出発点

EA SEEDのRayMachineはTexture Space Shadingを利用し、8×8 texel patchをlighting/shading cacheとして使っていた。

しかしindirect rayは非常にincoherent。

- worldの離れた場所へhit
- 1 texelのためだけに8×8 patchをallocate
- worst caseで約64× overshading
- cache pressure増大

Mip biasだけでは根本解決しなかった。

そこでTexture Spaceではなくworld-spaceへ移り、voxel情報を**GPU HashMap**へ保存する方向へpivotした。

## 3. GPU HashMap

BinderらのPath Space Filteringに近い方式。

Hash key候補:

- quantized world position
- quantized direction / normal
- voxel scale / LOD

2つのhashを使う。

1. map address
2. checksum

collisionはlinear probingで解決。

概念コード:

```cpp
uint initialAddress, checksum, mapValue = UNALLOCATED;
computeHashes(inPos, inDir, inLOD, initialAddress, checksum);

for (uint entry = 0; entry < SEARCH_LENGTH; ++entry)
{
    finalAddress = (initialAddress + entry) % mapEntryCount;
    atomicCX(HashMap[finalAddress], UNALLOCATED, checksum, mapValue);

    if (mapValue == UNALLOCATED || mapValue == checksum)
        break;
}
```

### HashMapの弱点

良いhashほどmemory accessがrandomになりやすい。

- cache coherenceが悪化
- mapが大きいほどmemory cost増大
- collision対策のためover-allocationが必要

改善案としてcoarse spatial binningなども検討している。

## 4. SHARCだけでは足りない理由

SHARCのようなRadiance Cacheではvoxel sizeをcamera distance等から決める。

- 小さすぎる → voxel数が増えすぎる
- 大きすぎる → visual detailが失われる

さらにcache coverageを埋めるため多数frame/多数pathが必要になりやすく、dynamic lightingへのlatencyが出る。

ORCAはここを**multi-scale voxel hierarchy**で解決する。

![Multi-scale voxel radiance cache hierarchy](./images/orca__hierarchy_reconstructed_ja.svg)

*図: Multi-scale voxel radiance cache hierarchy — **原資料の記載内容・数値を基に再構成***

## 5. ORCAの核心: 1 hitを複数scaleへ格納

1つのfirst-hit path vertexを、異なるvoxel sizeすべてにhashする。

例:

```text
small voxel
   ↓ aggregate
medium voxel
   ↓ aggregate
large voxel
```

Queryは:

1. smallest voxelから探す
2. missなら次にcoarseなvoxel
3. hitするまで拡大

する。

Fine levelにsampleがあれば高detailを取り、sampleが疎ならcoarse aggregateへfallbackする。

これは一種のworld-space mip hierarchyとして機能する。

発表ではscaleをpower-of-8で拡大する例を使っている。

```text
8^-A ... 8^B
例: A=2, B=3
```

## 6. Voxel Downrez

Cache構築は大きく3段階。

### Phase 1: Allocate

- sparse pathのfirst hitを各scaleへhash
- voxelをallocate
- 1段coarseなchild voxelへのlinkを保持
- radianceを0初期化
- smallest voxels listを作る

### Phase 2: Inject

smallest voxelへfirst-hit radianceを保存する。

### Phase 3: Aggregate

small voxel → child voxelへradianceをatomic add。

- 16.16 fixed pointでcomponent別aggregate
- 次scaleのlistを構築
- coarse scaleまで繰り返す
- 終了後に32-bit packed colorへ戻す

Coarse levelになるほどvoxel数が減るためpassは徐々に軽くなる。

![Sparse Path / Reconstruction Path とpath budget](./images/orca__sparse_reconstruction_reconstructed_ja.svg)

*図: Sparse Path / Reconstruction Path とpath budget — **原資料の記載内容・数値を基に再構成***

## 7. Sparse PathとReconstruction Path

Pixelを2種類に分類する。

### Sparse pixel

通常のfull indirect Path Traceを実行。

- pathを最後までtrace
- first indirect hit locationを取得
- その地点以降のpath radianceをcacheへinject

### Reconstruction pixel

full pathは作らない。

1. GBufferからfirst indirect rayだけtrace
2. hit位置をmulti-scale cacheでlookup
3. closest available voxel radianceをpath tailとして利用

つまり高価なpath tailをSparse pixelからborrowする。

## 8. Temporal Historyなしで成立

ORCAの重要な特徴は、基本構成では**cacheを毎frame完全に作り直す**こと。

- persistent history cacheなし
- camera movement aging処理なし
- lighting latencyなし
- camera-relative coordinateも使いやすい

Multi-scale hierarchyにより少数seed pathでもcache hit率が非常に高い。

Cache missは通常資料上**1〜2%未満**。

miss時は:

- full path traceする
- または0 contributionとしてdenoiserに埋めさせる

という選択が可能。

## 9. First Hitだけを格納する理由

全path vertexをcacheへ入れればcoverageは増えるが、coarse voxelでunrelated surfaceがmergeされる危険が増す。

特に:

- thin wall
- occlusion boundary
- tunnel / adjacent rooms

でlight leakingしやすい。

そのためORCAは基本的に**first hitのみ**を利用。

Hashには:

- position
- incoming direction

を含める。

追加でquantized `log(hitDistance)`を入れる案もある。

## 10. Direction Quantization

FAQで説明された実装例:

- directionをoctahedral coordinatesへ変換
- 各軸4 bitへtruncate
- 合計**256 directional slots**

Voxel positionだけでなく方向も分類することで異なるlobe間の誤mixを抑える。

## 11. Sparse Pixelの選び方

最初はFAST/Blue Noiseを使いuniform stochastic sampling。

目標例:

- **1/16 path rate = 6.25%**

残り93.75%はReconstructionへ回す。

![ORCA performance snapshot](./images/orca__performance_reconstructed_ja.svg)

*図: ORCA performance snapshot — **原資料の記載内容・数値を基に再構成***

## 12. Xbox Series X: Basic Sparse Performance

対象shot:

- 1536×864
- baseline indirect PT: **14.2 ms**
- full path count: **1,327,104**
- sparse path count: 約**82,944**

ORCA Basic Sparse:

| Pass | Time |
|---|---:|
| Init | 0.023 ms |
| Scan and Allocate Paths | 0.339 ms |
| Sparse Path PT | 1.970 ms |
| Trace Reconstruction Rays | 2.080 ms |
| Identify Sparse Hit Voxels | 0.073 ms |
| Store Vertex Colors | 0.060 ms |
| Downrez Voxels ×5 | 0.144 ms |
| Cleanup Voxel Counts | 0.063 ms |
| Connect Reconstruction Hits | 0.191 ms |
| Light Reconstruction Misses | 0.085 ms |
| Light Reconstruction Hits | 0.214 ms |
| **Total** | **5.035 ms** |

14.2 ms → 約5.0 msまで減る。

ただしuniform 1/16ではsharp specular highlightが不安定になった。

## 13. Specular Heuristics

Diffuseは低path rateで問題が出にくいが、sharp specularはより多くのtrue pathが必要。

そこでBSDF selection結果からpixelごとにsparse probabilityを変える。

考慮例:

- diffuse / specular lobe
- roughness
- Fresnel
- throughput / beta

資料のheuristic概念:

```hlsl
float betaLum = saturate(max(startingBeta.r,
                         max(startingBeta.g, startingBeta.b)));
float fresnelFactor = pow(1 - betaLum, 4);

float scoreForSparsity = diffuseOnly
    ? 1.0f
    : min(minRoughness, fresnelFactor);
```

これでspecular qualityは改善するが、path数がview dependentになる。

例:

- basic: ~83k paths
- heuristic view: ~162k paths → **6.488 ms**
- shiny view: ~330k paths → **10.639 ms**

ゲーム用途ではunbounded workloadは問題。

## 14. Budget-balanced Sampling

Path countを固定budgetへ戻すため、全pixelのscoreをnormalizeする。

1. 各pixelでdesired probabilityを計算
2. 全pixelのprobability sumをGPU reduction
3. `budget / sum`でglobal scale factorを算出
4. 各pixel probabilityへ掛ける

これによりdetailが必要なpixelへpathを再配分しつつ、総path数をほぼ固定できる。

例:

- balanced path count: 約84k
- total: **約7.26 ms**

Basic Sparseよりcostは高いが、qualityが安定し、memory budgetも固定できる。

ORCAでは「resolutionを落とす」のではなく**ray/path countを直接budgetする**という考え方が重要。

## 15. Reconstruction Rayが次のbottleneck

Sparse full pathは大幅に減ったが、Reconstruction pixelはfirst-hit rayを大量にtraceする。

そのため低end GPUではこのray tracing自体が主要costになる。

改善案:

- reconstruction rayの一部もdrop
- denoiserへ補間させる
- Anno 117系の考え方を参考にする

## 16. Variance-driven Sampling

ここまでのORCAはtemporal history不要だが、optionalとしてprevious frame varianceをbudget distributionへ使える。

Reprojectした:

- luminance moment
- luminance² moment
- history length
- motion confidence

からrelative varianceを計算し、sample不足pixelへ優先的にsparse pathを配る。

概念:

```text
variance = E[x²] - E[x]²
CV² = variance / mean²
N* = CV² / targetRelativeError²
```

Historyが短い/disocclusion/high motionではconfidenceを下げ、heuristic priorへfallbackする。

これはORCA cacheそのものをtemporal化するわけではなく、**path allocationだけにtemporal feedbackを使う**案。

## 17. ORCAを複数Rendererへ統合

発表時点で4系統へintegration。

- Halcyon recursive Path Tracer
- Halcyon multi-dispatch Path Tracer
- Codemasters F1 2025 codebase
- unnamed multi-game engine

Path Tracer architectureは大きく:

- One Big RayGen
- Many Dispatches

に分類できるが、ORCAはMany Dispatchesの方がintercept pointを作りやすくintegrationしやすい。

## 18. F1 / PS5 Proの例

F1ではORCAとSHARCを同時利用。

### ORCA Off, 1080p

- Raw PT: 36.29 ms
- SHARC update/resolve: 1.97 ms
- PT total: **38.42 ms**
- total frame: **52.45 ms**

### ORCA On, 1080p

主な値:

- Scan/Allocate: 0.68 ms
- SHARC: 1.56 ms
- Sparse PT: 1.82 ms
- Reconstruction Rays: 1.86 ms
- cache build/connect/apply等を含む
- PT total: **7.42 ms**
- total frame: **21.75 ms**

### ORCA On, 864p

- PT total: **5.01 ms**
- total frame: **14.31 ms**

資料ではPS5 Proで864pなら60 Hz budget内へ入る結果を示している。

> これは発表時点のWIP integration結果で、ORCA版F1のshippingを意味しない。

## 19. SHARCとORCAの役割分担

両者は競合ではなく別問題を解く。

### SHARC

- persistent/longer-term Radiance Cache
- long path tailのmissing energy回収
- F1では10-bounce tracing
- larger cache

### ORCA

- current-frame immediate reconstruction
- 4-bounce程度
- first-hitからpath reuse
- cacheは毎frame rebuild

SHARC推奨update budgetが4%、ORCA sparse budgetが6.25%の場合:

```text
4 / 6.25 = 64%
```

ORCA sparse pathの約64%をSHARC updateにも兼用できる。

## 20. Firefly対策

Bright outlierがcoarse voxelへ入ると広範囲を汚染しうる。

対策:

1. Radiance Clamp
   - 単純だがenergy loss
2. Sample selection probabilityをweightへ反映
   - `w = p`等を使いaggregation
   - よりcorrectだがatomic aggregationが高価

## 21. Cacheが疎な場合

Temporal stateを避けるのが基本だが、必要ならold pathをcacheへ追加可能。

推奨heuristic:

- static geometry first-hitのみ
- previous pathをrelight
- history lengthに応じてdownweight

これならdynamic lightingへ追従しつつcoverageを補える。

## 22. Voxel Artifact対策

Sharp specularではdenoising後にvoxel boundaryが見える可能性がある。

Query側だけposition quantizationへditherを入れる。

```hlsl
float3 ditherOffset = get0to1Random(rayIndex, scale).xyz - 0.5f;
float3 qPos = floor(pos / scale + ditherOffset);
```

- Insert側は通常quantization
- Find側だけdither

voxel shapeをnoise化して目立ちにくくする代わりにcache missが少し増える。

## 23. ORCAの設計上のポイント

ORCAは「Radiance Cacheを長期間育てる」systemではなく、**今frameに生成した少数の高価なpathを、空間hierarchyで大量pixelへ配るsystem**と考えると理解しやすい。

主要な設計要素:

1. sparse true paths
2. first-hit path-tail cache
3. multi-scale voxel hierarchy
4. world-space GPU HashMap
5. coarse radiance aggregation
6. first-hit reconstruction ray
7. path budget redistribution
8. denoiserとの協調

## 24. まとめ

ORCAの最大の価値は、Path Tracing workloadを「1 pixel = 1 path」から切り離したことにある。

Baselineが14.2 msの例でBasic Sparseは約5 ms、F1 PS5 ProのWIP integrationでは38.4 ms級のPT partを7.4 ms級まで減らしている。

一方で:

- reconstruction ray cost
- specular sampling distribution
- GPU HashMap locality
- voxel artifact
- cache firefly

など新しい問題も生じる。

それでも、**固定path budgetを高価値pixelへ配り、残りをcurrent-frame Radiance Cacheから再構築する**という方向は、低SPP Path Tracingを実用化する非常に強いパターンになっている。

## References mentioned in the talk

- Pharr, Jakob, Humphreys — *Physically Based Rendering*
- Veach & Guibas — *Metropolis Light Transport*
- Georgiev et al. — *Vertex Connection and Merging*
- Binder et al. — *Fast Path Space Filtering by Jittered Spatial Hashing*
- Binder et al. — *Massively Parallel Path Space Filtering*
- Crassin et al. — *Voxel Cone Tracing*
- NVIDIA SHARC
- EA SEED / Halcyon / RayMachine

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
