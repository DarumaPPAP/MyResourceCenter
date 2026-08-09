# Concurrent Binary Trees（CBT-V2）による大規模ゲームコンポーネントのスケーラブル描画

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CBT, LOD, GPUDriven, Terrain, Tessellation, AdaptiveMesh, LEB, ParallelUpdate
level: algorithm / implementation
engine: General / research-to-production
source_format: PDF
language: ja (technical identifiers preserved in English)
source_scope: large_scale_cbt_slides_siggraph_advances_2024.pdf, 159 pages, SIGGRAPH 2024 Advances in Real-Time Rendering in Games
coverage_status: full_primary_pdf
-->

> **Knowledge Note V2**: HPG 2024「Concurrent Binary Trees for Large-Scale Game Components」のフォローアップ講演を、CBTの概念説明だけでなく、GPU Memory Layout、Parallel Update Pipeline、Split / Merge propagation、LEB evaluation、Performanceまで追える形で再構成した日本語技術資料です。

## この資料で分かること

- Terrain / Ocean / Planetのような「1 componentが大量のpixelを占める」large-scale game componentに対し、CBT-V2が何を解決するか。
- Full-resolution meshがExabyte級になるPlanet-scale surfaceで、prebuilt full-resolution geometryを必要としないadaptive triangulationを採る理由。
- `Bitfield + Sum-Reduction Tree`をGPU Memory Pool Managerとして使うConcurrent Binary Treeの基本構造。
- Half-edge meshからBisectorを構成し、`heapID + neighbor pointers`を保持してcrack-free bisectionを実現する方法。
- 128K CBTをDX12の32 KB groupshared制約へ収めるためのAtomic-friendly Sub-tree / Thread Sub-tree / Virtual Tree / Raw Bitfield分割。
- `Reset → Classify → Split → Decode → Bisect → Propagate Bisect → Prepare Simplify → Simplify → Propagate Simplify → Reduction → Evaluate LEB → Deformation`というGPU Parallel Update Pipeline。
- Split前にworst-case memoryを予約し、メモリ不足ならtopology consistencyを壊すsplitを拒否する設計。
- Split / Merge時のneighbor変更を同期なしで予測できるよう、allocation indexとsubdivision patternを決定的に配置する方法。
- Screen-space triangle area、backface、multi-frustumを使ったLOD判定。
- AMD 6650 XT（資料ではPS5相当の目安）でCBT Updateを約0.2 ms以内に抑えた実測条件。
- Visibility Buffer / Material Pass、Deformation、Hardware Ray Tracingまで含めたdemo全体のcost境界。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| pp.1-18 | HPG24との差分、large-scale component、Data Generation / Rendering分類、CBT-V2の目的 | 問題設定 / 採用理由 |
| pp.19-32 | Planet-scale mesh密度、Exabyte問題、Nanite / Hybrid representationとの比較 | Full-resolution方式を採れない理由 |
| pp.33-52 | CBT、Memory Pool、Half-edge / heapID / Neighbor、crack-free bisection | CBT Architecture / Triangulation Data Structure |
| pp.53-77 | 128K CBTの新GPU実装、groupshared制約、Tree分割、Memory booking / decode / atomic update / reduction | Compact CBT Memory Layout / Memory Manager |
| pp.78-89 | HeapID / Neighbor / Position / UpdateData、subdivision pattern、allocation規約 | Memory Pool Data Structure / Sync-free設計 |
| pp.90-129 | Parallel Update各Pass、Classify、Split、Decode、Bisect、Split/Merge propagation | Parallel Update Pipeline |
| pp.130-147 | Sum Reduction、Evaluate LEB、matrix evaluation / cache、position更新 | Reduction / LEB Evaluation |
| pp.148-151 | Earth / Moon deformation、projected areaによるLOD、Rendering接続 | Deformation / LOD Decision |
| pp.152-159 | GPU timings、Visibility Buffer、Material Pass、RTAS rebuild / trace、公開Demo | Performance / Reproduction |

## 情報境界

- **Primary Source**: Google Drive上の `large_scale_cbt_slides_siggraph_advances_2024.pdf`、159ページをraw fileとして取得し全文text layerと代表slide画像を確認。
- 講演はHPG 2024 paperのfollow-upだが、本Knowledge Noteでは**この159ページの講演に書かれている内容を正本**とする。Paper固有の証明や講演で省略された式を外部から補完していない。
- pp.4-6で「Paper公開後に実装が再設計され、Paper中の実装詳細は既に旧式に近い」と明示されるため、本Noteは講演で提示された新Parallel Update実装を優先する。
- `eval_max_memory(...)` のsmart booking計算など、講演が「詳細は公開Source Codeを参照」として省略した箇所は、推測でアルゴリズムを補わない。
- Page 159でDemo sourceとして `github.com/AnisB/large_cbt` が案内されるが、このV2化ではPDF Source Coverageを優先し、Repository実装の追加Factは混ぜていない。
- PerformanceはDemo固有。Surface deformation、Material Pass、Scene、Active Primitive数で大きく変わると原資料自身が注意している。

## 1. 問題設定 - Large-Scale Game Componentとは何か

資料が対象にするのは、一般的な1 Meshではなく、Worldの大部分を構成する専用Systemである。

例として挙げられるのは、

- `Red Dead Redemption 2` - Terrain
- `Assassin's Creed Origins` - Ocean
- `Star Citizen` - Planet

のようなもの。

これらは「one component, lots of pixels」と表現され、画面占有率が大きいため、Component単位の更新・生成・描画costがframe全体を支配しやすい。

Large-scale componentの問題は資料内で2種類へ分けられる。

1. **Data Generation** - Texture / Sprite / Instance等をどう生成するか。
2. **Triangulation / Rendering** - 生成Dataをどの解像度・Topologyでどう描画するか。

CBT-V2が扱うのは後者。Texture synthesisやStreamingそのものを解く技術ではなく、**巨大Surfaceのadaptive triangulationとそのGPU更新基盤**である。

## 2. 採用理由 - Full-Resolution Meshを前提にできない

Planet-scaleのSurfaceを最終解像度までMesh化して保存すると、資料のEarth modelではFull-resolution meshが **Exabyte級**になる。

1 Exabyteは資料中の説明では1,000,000 TB。つまり「SSDに入らない」どころではなく、**Full-resolution source mesh自体を用意する設計が成立しない**。

### Nanite型Cluster / DAGをそのまま使えない理由

資料はSIGGRAPH 2021のNaniteを例に、Geometry Cluster + DAG方式はFull-resolution meshを入力として必要とするため、このEarth modelには直接使えないと説明する。

これはNaniteの一般的優劣を論じているのではなく、**Source geometryが物理的に保持不能なprocedural / planetary domainでは入力前提が異なる**という話である。

### Hybrid Representationの制約

UE 5.3 Waterのように、

- Near representation
- Far representation

を組み合わせる方法はlarge-scale surfaceを扱える。

ただしFree-flight Cameraでは、近距離 / 遠距離representationのtransition位置を決めるのが難しくなる。Cameraが地表付近から宇宙規模まで自由に移動する場合、境界を隠す設計が大きな運用負担になる。

CBT-V2は**一つのadaptive representationでscaleを跨ぐ**ことを利点としている。

資料の冒頭DemoではFull HD、PS5-level hardwareで **250+ FPS** と説明される。ただし後半の計測ではScene / Deformation / Material Passを分離してより具体的な数字が示されるため、性能判断は後述の条件付き数値を優先する。

## 3. CBT Architecture - Bitfield + Sum-Reduction Tree

Concurrent Binary Treeはfull binary treeで、2つの主要部分を持つ。

![Concurrent Binary Tree の基本構造（page 33）](./images/cbt__033_ja.svg)

*図: Concurrent Binary Tree の基本構造（page 33） — **原資料の技術内容を基に日本語で再構成***

### Bitfield

Leaf nodeは0 / 1だけを保持する。

- `1` - 使用中 / active
- `0` - 空き / inactive

というMemory Poolのoccupancyとして利用できる。

### Sum-Reduction Tree

内部nodeは、そのsubtreeに存在する`1`の数を保持する。

Root nodeには全active bit数が入るため、

```cpp
uint32_t available_memory();
uint32_t allocated_memory();
```

のようなqueryを作れる。

さらにSum-Reduction Treeをdescendすることで、Bitfield上で物理的に離れているactive / inactive bitの**n-th elementを探せる**。この性質がSparseなGPU Memory Poolのallocation・iterationを支える。

Allocation / Deallocationは概念的には、

```cpp
uint32_t atomic_allocation();
uint32_t atomic_deallocation();
```

としてBitfieldを書き換え、その後Tree reductionを更新する。

## 4. Triangulation Data Structure - Half-edge / heapID / Neighbor

CBT-V2の入力はHalf-edge mesh。

![CBTをTriangulationへ適用するデータ表現（page 41）](./images/cbt__041_ja.svg)

*図: CBTをTriangulationへ適用するデータ表現（page 41） — **原資料の技術内容を基に日本語で再構成***

資料では各Half-edgeからTriangleを対応付け、そのTriangleの3 vertexを圧縮した整数表現を **`heapID`** としてMemory Pool slotへ格納する。

加えて各Triangle / BisectorはNeighbor pointerを保持する。

このNeighbor情報が必要なのは、Triangleを単独でbisectすると隣接Triangleとの境界に**T-junction**が発生し、Surface crackになるため。

CBT-V2は必要なBisectionをNeighborへ伝播し、隣接Topologyを合わせることでcrack-free surfaceを維持する。

ここで重要なのは、LOD decisionが「Triangleを1個増やす」だけでは終わらないこと。1箇所のsplitがTopology consistencyのためNeighbor方向へ波及する可能性がある。そのため後段のMemory Booking / Propagation設計が必要になる。

DemoのMemory Poolは **128K entries / 約7 MB**。

## 5. Compact CBT Memory Layout - 1 MBから約3 KBのgroupsharedへ

講演の大きな追加要素は、HPG paper後に再設計されたCBT implementationである。

128K Bitfieldを持つFull Binary Treeはnode数が約 `2 * 128K = 262,144`。全nodeを`uint32_t`としてgroupsharedへ置けば約 **1 MB**必要になる。

一方、資料が前提にするDX12 groupshared limitは **32 KB**。このままでは不可能。

![CBT-V2のcompact GPU memory representation（page 56）](./images/cbt__056_ja.svg)

*図: CBT-V2のcompact GPU memory representation（page 56） — **原資料の技術内容を基に日本語で再構成***

そこでTreeを性質別に分解する。

### 5.1 Atomic-friendly Sub-tree

上位Levelは複数Threadが同時に触るため、Atomic Intrinsicを使える`uint32_t`に揃える。

128K例ではLevel 0-6。

| Level | Node数 | 値Range | 最小bit | 実格納 |
|---|---:|---:|---:|---:|
| 0 | 1 | 0-131072 | 18 | 32 bit |
| 1 | 2 | 0-65536 | 17 | 32 bit |
| 2 | 4 | 0-32768 | 16 | 32 bit |
| 3 | 8 | 0-16384 | 15 | 32 bit |
| 4 | 16 | 0-8192 | 14 | 32 bit |
| 5 | 32 | 0-4096 | 13 | 32 bit |
| 6 | 64 | 0-2048 | 12 | 32 bit |

### 5.2 Thread Sub-trees

さらに下位では、1 subtreeを1 Threadだけが更新できる配置へ変える。この領域ではAtomic用32 bitを全nodeへ払う必要がなく、必要bit数をpower-of-two alignmentへ丸めて圧縮する。

- Level 7 - 16 bit
- Level 8 - 16 bit
- Level 9 - 16 bit
- Level 10 - 8 bit

### 5.3 Virtual Tree

Level 11-16は明示的に保存しない。

最後に保持しているTree levelとRaw Bitfieldから値を導出できるため、**Dataとして存在しないVirtual Level**にする。

### 5.4 Raw Bitfield

最下層は`uint64_t`のStructuredBufferとしてgroupshared外へ置く。64-bit intrinsicを利用しやすい構成。

講演の実装では概ね、

```hlsl
RWStructuredBuffer<uint32_t> _TreeBufferRW;
RWStructuredBuffer<uint64_t> _BitfieldBufferRW;
RWStructuredBuffer<uint32_t> _AllocationBufferRW;
```

を使い、Treeの必要部分だけWorkgroupごとにgroupsharedへloadする。

この分割により、128K CBTのTree部分はgroupshared上 **約3 KB**まで縮む。

## 6. GPU Memory Manager - Book / Allocate / Cancel / Decode / Atomic Set / Reduce

CBTは毎Frameのparallel allocatorとして次のcycleを回す。

```text
Book worst-case memory
        ↓
Allocate required slots
        ↓
Cancel unused reservation
        ↓
Decode allocated free bits
        ↓
Atomic set / clear bitfield
        ↓
Sum Reduction
        ↓
Next Frame
```

代表関数:

```cpp
void cbt_new_frame();
void book_memory_space(uint32_t numSlots);
void cancel_memory_booking(uint32_t numSlots);
uint32_t allocate_next_available_slot(uint32_t bisectorID);
void load_buffer_to_shared_memory(uint32_t groupIndex);
uint32_t decode_bit_complement(uint32_t index);
void set_bit_atomic(uint32_t bitID, bool state);
void reduce(...);
```

### なぜ「先に予約」するのか

SplitはNeighborへ伝播するため、途中までTopologyを書き換えてからMemory不足になると、LEB/Bisection consistencyを維持できない。

そのためSplit前に「最悪何slot必要か」を予約し、保証できなければ**Splitそのものを実行しない**。

これは単なるAllocator optimizationではなく、**Topology transactionを成立させるためのcapacity guarantee**として機能する。

## 7. Memory Pool Data Structure

CBTが「空きslot」を管理し、実際のBisector dataは別Bufferへ持つ。

主要Buffer:

```hlsl
RWStructuredBuffer<uint64_t> _HeapIDBufferRW;
RWStructuredBuffer<uint3>    _NeighborsBufferRW;
RWStructuredBuffer<float3>   _PositionRWSBufferRW;
RWStructuredBuffer<UpdateData> _UpdateDataBuffer;
```

### HeapID

LEB geometryを再構築するcompact ID。

### Neighbors

Topology consistency維持用の隣接Bisector index。

### PositionRWS

Camera-relative position。資料では1 Bisectorにつき**4 positions**を扱う。

3 vertexに加え、Parent Triangleを再構築するための4番目のpositionが必要。Parent面積を評価してMerge判定するためにも利用する。

### UpdateData

1 update loop内の一時状態。

```hlsl
struct UpdateData
{
    uint32_t subdivPattern;
    uint3 allocations;
    uint32_t flags;
    uint2 propagation;
};
```

## 8. Subdivision PatternとSync-free Neighbor Prediction

Bisectorは1 updateで、

- unchanged
- single split
- double split A
- double split B
- triple split

の5状態を取り得る。

これを3 bitのpatternとして、

- `0x0`
- `0x1`
- `0x3`
- `0x5`
- `0x7`

で表現し、Atomic Intrinsicを使えるよう`uint32_t`へ保持する。

Splitに必要な新slotは最大3つ。実装では**現在のBisector slotを必ず再利用**し、追加分だけallocationする。

資料で特に重要視されるのが「allocation indexの割り当て規約を決定的にする」こと。

Interface両側のBisectorが、

- 自分のUpdateData
- NeighborのUpdateData
- Subdivision Pattern

だけを見て、Split後のNeighbor indexを予測できるようにする。

講演ではこれを **sync-free parallel implementationのcornerstone** と説明する。

全ThreadがTopology mutationのたびにglobal synchronizationして「誰がどこに割り当てられたか」を問い合わせるのではなく、allocation orderingをcontract化して同期を消す設計である。

## 9. Parallel Update Pipeline

1 FrameのTopology updateは、1つの巨大Kernelではなく複数Compute Shader / Indirect Dispatchへ分割される。

```text
Reset
  ↓
Classify
  ↓
Split
  ↓
Decode
  ↓
Bisect
  ↓
Propagate Bisect
  ↓
Prepare Simplify
  ↓
Simplify
  ↓
Propagate Simplify
  ↓
Reduction
  ↓
Evaluate LEB
  ↓
Deformation
  ↓
Rendering
```

多くのPassは、前段で構築したBisector queueに対する**Indirect Dispatch**。

全128K slotへ毎Pass同じworkを投げるのではなく、`ACTIVE_BISECTORS`、`SPLIT_BISECTORS`、`SUBDIV_BISECTORS`など目的別subsetだけ処理する。

## 10. Reset Pass

CPU側から1 Threadだけdispatch。

```cpp
m_cmdBuffer->dispatch(1, 1, 1);
```

GPUでは、

```cpp
cbt_new_frame();
reset_queues();
```

を行う。

- FrameのMemory booking状態を初期化
- 各Indirect Dispatch用Bisector queueをreset

する軽量な開始Pass。

## 11. Classify - LOD Decision

`ACTIVE_BISECTORS`に対して1 Bisector / Threadで判定。

Resultは、

- `KEEP`
- `MERGE`
- `SPLIT`

の3状態。

Demoの判定は段階的。

### 11.1 Backface

```hlsl
if (NdotV < 0.0)
    return MERGE;
```

見えていない向きは粗くする。

### 11.2 Multi-Frustum Culling

```hlsl
if (!intersect_frustum(...))
    return MERGE;
```

1つまたは複数Camera Frustumのどれにも交差しないならMerge。

### 11.3 Projected Triangle Area

Current TriangleとParent Triangleの4 vertexを投影し、screen-space areaを求める。

```hlsl
float currentArea, parentArea;
project_bisector(...);

if (currentArea > TRIANGLE_SIZE)
    return SPLIT;

if (parentArea < TRIANGLE_SIZE)
    return MERGE;

return KEEP;
```

Currentが大きすぎれば細分化、Parentに戻しても十分小さければ簡略化、その中間なら維持。

この判定によってWorld-space固定距離LODではなく、**最終的にscreenへ投影されるTriangle sizeを一定範囲へ寄せる**。

## 12. Split - Worst-case Memory BookingとFailure防止

`SPLIT_BISECTORS`だけをIndirect Dispatchする。

最初に必要なのは、Neighbor propagationまで含めたworst-case allocation sizeの評価。

```hlsl
uint32_t maxMemory = eval_max_memory(...);
if (!book_memory(maxMemory))
    return;
```

Memoryを保証できなければSplitしない。

### 捨てた案 - `2 * depth - 1` の単純予約

資料ではnaiveなworst-caseとして、

```text
2 * depth - 1
```

を予約する方法を挙げる。

しかしHigh-speed camera movement時に**under-tessellation issue**を起こし、viableではなかったと説明する。

よりsmartな`eval_max_memory`へ変更しているが、講演では計算詳細を省略しSource Code参照としている。

### Split propagationのde-recursive化

予約成功後はrecursive propagationをwhile loopへ展開する。

```hlsl
uint32_t usedMemory = 1;
while (!done)
{
    if (currentDepth == twinDepth || already_split(twinID))
    {
        InterlockedOr(twinUpdateData.subdivPattern, 0x1);
        usedMemory += 1;
        allocate_next_available_slot();
        done = true;
    }
    else
    {
        InterlockedOr(twinUpdateData.subdivPattern,
                      rightSubdiv ? 0x3 : 0x5);
        usedMemory += 2;
        allocate_next_available_slot();
        allocate_next_available_slot();
        move_to_twin();
    }
}

cancel_memory_booking(maxMemory - usedMemory);
```

T-junctionが解消されるまでTwin方向へSubdivisionを伝播し、使わなかった予約枠を最後に返却する。

## 13. Decode - Reserved Memoryを実slotへ対応付ける

`SUBDIV_BISECTORS`に対して実行。

1. CBT Tree Bufferをgroupsharedへload。
2. `countbits(subdivPattern)`で必要allocation数を得る。
3. `decode_bit_complement(...)`で空きBitを探す。
4. 対応slotを`UpdateData.allocations[]`へ保存。

```hlsl
load_buffer_to_shared_memory(...);
uint32_t numAllocations = countbits(updateData.subdivPattern);

for (uint32_t i = 0; i < numAllocations; ++i)
    updateData.allocations[i] = decode_bit_complement(...);
```

Book段階は「容量を確保できるか」、Decode段階は「具体的にどのslotを使うか」という責務分離になっている。

## 14. Bisect / Propagate Bisect

Bisect PassはSubdivision対象Bisectorを実際にTopology更新する。

Subdivision Patternに応じ、

- Current Bisector
- Allocated Bisector
- Neighbor
- heapID
- propagation flag

を更新する。

新規allocation bitはAtomicに有効化する。

```hlsl
for (uint32_t i = 0; i < numAllocations; ++i)
    set_bit_atomic(updateData.allocations[i], true);
```

Topology interfaceにNeighbor inconsistencyが残る場合は`PROPAGATE_SPLIT_BISECTORS`へqueueし、次Passで、

```hlsl
if (was_split(neighborID))
    ...
else
    adjust_neighbors(neighborID, currentID);
```

のようにNeighbor relationをpatchする。

Split本体とNeighbor repairを別Passへ分けることで、mutation中の複雑な同期を避けている。

## 15. Prepare Simplify - Mergeを安全に開始する

SimplificationはSplitより条件が厳しい。

例では4 Bisectorを同一Topology単位としてMergeする。

Raceを避けるため、4つのうち**最小heapIDのBisectorだけがsimplificationの代表**になる。

Check:

- PairとCurrentが同じDepth
- Twin / TwinPairも同Depth
- 4 BisectorすべてがMerge requestを出している

を満たした場合のみ`SIMPLIFY_BISECTORS`へenqueueする。

この「Smallest heapID owns operation」は、Global Lockを増やす代わりに**ownershipをDataから一意に決める**並列化パターン。

## 16. Simplify / Propagate Simplify

SimplifyではCurrent / TwinをParent側へ更新し、Pair / TwinPair slotをfreeする。

```hlsl
update_bisector(currentID);
free_bisector_slot(pairID);

update_bisector(twinID);
free_bisector_slot(twinPairID);

set_bit_atomic(pairID, false);
set_bit_atomic(twinPairID, false);
```

Neighborに不整合が出る可能性があるため、`PROPAGATE_SIMPLIFY_BISECTORS`で別途patchする。

NeighborがMerge済みか、削除側か、残存側かを判定し、適切なNeighbor / NeighborPairへ接続し直す。

ここでもTopology mutationとPropagationを分離している。

## 17. Reduction - Bitfield変更後のTreeを再構築

Split / SimplifyでBitfieldだけが変更された時点では、Sum-Reduction Treeが古い。

そこでCBTを再びvalid stateへ戻すためReductionを実行する。

128K構成の資料例では、複数段階のdispatchを使う。

```cpp
m_cmdBuffer->dispatch(1024 / 4 / 64); // REDUCE_PREPASS
m_cmdBuffer->dispatch(512 / 64);      // REDUCE_FIRST_PASS
m_cmdBuffer->dispatch(1);             // REDUCE_SECOND_PASS
```

Compact Memory Layoutによって、上位のAtomic-friendly Sub-treeと下位Thread Sub-treeを異なるgranularityで処理できることがReduction効率にも効く。

## 18. Evaluate LEB - heapIDからGeometry Positionを再構築

Topology update後、Modified Bisectorのpositionを更新する。

`heapID`をbinary representationへ分解し、bit列に応じて2種類の3×3 matrixを選択しながらpositionを評価する。

資料ではnaiveには、

- 最大64回の3×3 double matrix multiplication

が必要になり得ることを示す。

その後、

- float matrix計算を使う部分
- 少数のdouble計算
- Matrix Cacheをgroupsharedへload

を組み合わせた高速化を説明している。

Source slide上では「32 3×3 float matmul ×2 + 1 3×3 double matmul」という構成例が示される。

最終的にはCamera-relative / Planet coordinate remappingを適用し、`_PositionRWSBufferRW`へ4 positionを書き出す。

## 19. Deformation - Adaptive TopologyとSurface生成を分離する

LEBが生成するのはadaptiveなbase position / topology。

最終Surface shapeは別Deformation処理へ任せる。

Demo例:

### Earth

- 複数FFTによるWave / Surface Deformation

### Moon

- NASA提供Displacement Map
- High-frequency detail用Noise Function

この分離は重要で、CBT-V2自体は「Earth renderer」ではない。

**どこを細分化するか / Topologyをどう維持するか**をCBTが担当し、**Surfaceが何に変形するか**はApplication側が担当する。

Deformed positionはRasterizationとRay Tracingの双方へ利用される。

## 20. 性能 / Performance

計測条件:

- Resolution: **1920×1080**
- CBT: **128K**
- Scene: Earth Close Up / Moon Close Up
- Update Proportion: High / Lowのケース
- GPU: Intel Arc 770 / AMD 6650 XT / NVIDIA RTX 4090

資料はAMD 6650 XTを「roughly equivalent to a PS5」と説明し、そのGPUでUpdate Passが約0.2 ms以内に収まる点を強調する。

### Update Pass全体

表から読める代表値:

| Scene | Active Primitives | Arc 770 | AMD 6650 XT | RTX 4090 |
|---|---:|---:|---:|---:|
| Earth Close Up | 約64K | 0.371 ms | **0.190 ms** | 0.125 ms |
| Moon Close Up | 約95K | 0.342 ms | **0.198 ms** | 0.122 ms |

したがって、Topology updateそのものはPS5級GPU目安で約0.2 ms。

ただしこれは**DeformationやMaterial Shadingを含まない**。

### AMD 6650 XTでのDemo全体

| Pass | Earth | Moon |
|---|---:|---:|
| Reset | 0.003 ms | 0.003 ms |
| Classify | 0.058 ms | 0.072 ms |
| Split | 0.019 ms | 0.017 ms |
| Allocate | 0.026 ms | 0.021 ms |
| Copy | 0.017 ms | 0.017 ms |
| Bisect | 0.005 ms | 0.006 ms |
| Propagate Bisect | 0.007 ms | 0.010 ms |
| Prepare Simplify | 0.008 ms | 0.008 ms |
| Simplify | 0.009 ms | 0.006 ms |
| Propagate Simplify | 0.006 ms | 0.006 ms |
| Reduce | 0.010 ms | 0.010 ms |
| Indexation | 0.014 ms | 0.014 ms |
| Evaluate LEB | 0.008 ms | 0.008 ms |
| **Update Pass** | **0.190 ms** | **0.198 ms** |
| Deformation | 0.43 ms | 1.00 ms |
| Render Visibility Buffer | 0.25 ms | 0.27 ms |
| Render Material | 3.5 ms | 3.2 ms |
| **Frame Total** | **4.18 ms** | **4.47 ms** |

ここではCBT UpdateよりMaterial Passの方が圧倒的に大きい。

つまり「CBTは0.2msだからSystem全体も0.2ms」ではない。Surface generation / Deformation / Material Complexityでtotal costは変わる。

## 21. Visibility Buffer / Material Passの位置付け

DemoはRendering PipelineとしてVisibility Bufferの後にMaterial Passを実行している。

これはCBT-V2の必須要件ではなく、資料自身が「残りのPipeline costはDeformationとRendering Pipeline structureに依存する」と説明している。

CBTが提供するのはadaptive primitive setとposition。そこから、

- Visibility Buffer
- Deferred
- Forward
- Ray Tracing

のどれへ接続するかはApplication architecture側の問題になる。

## 22. Hardware Ray Tracing Performance

資料ではCBT-V2がreal-time hardware ray tracingとも互換だと説明する。

Primitive数をadaptiveに低く維持できるため、Demoでは**TLAS / BLASを毎Frame full rebuild**しても現実的な数字を得ている。

AMD 6650 XTの表:

| RT Pass | Earth | Moon |
|---|---:|---:|
| Build RTAS | **3.5 ms** | **3.6 ms** |
| Trace RTAS | **3.6 ms** | **2.9 ms** |

これは「Full rebuildが一般に安い」という意味ではなく、このDemoではAdaptive MeshによりPrimitive数が約64K / 95K程度へ抑えられていることが前提。

## 23. Failure / 制約 / Trade-off

### Full-resolution sourceを必要とする方式との前提差

Planet-scaleではFull-resolution geometryを保存できないため、prebuilt source meshを要求するpipelineとは問題設定が異なる。

### Hybrid representation

Near / Far representationは有効だが、Free-flight Cameraではtransition管理が難しい。CBTはsingle representationに寄せる代わりに、dynamic topology updateという実装複雑度を引き受ける。

### Memory booking failure

Split propagationに必要なWorst-case memoryを保証できない場合、splitを拒否する。見た目としては一時的に希望LODへ上げられない可能性があるが、**crack-free topologyを壊すよりconsistencyを優先**する。

### Naive worst-case booking

`2 * depth - 1`方式はHigh-speed movementでunder-tessellationを起こし不採用。

### Atomic / groupshared制約

CBTを丸ごとAtomic-friendly `uint32_t` treeにするとgroupsharedへ入らない。Compact Tree Layoutは性能のためだけでなくHardware limitを満たすための要件。

### Deformation cost

Moon 1.0 ms / Earth 0.43 msのように、Surface Data生成方式がCBT Update以上のcostになり得る。

### Material cost

DemoではMaterial Pass 3.2-3.5 msで、CBT Update 0.19-0.198 msよりはるかに大きい。Adaptive triangulationを高速化しても、最終FrameがFragment / Material boundなら全体FPS改善は限定される。

## 24. 検証 / Reproduction

講演末尾でDemo Source Codeとして、

`https://github.com/AnisB/large_cbt`

が案内されている。

Sourceと同条件に近いPerformanceを再現する場合、少なくとも以下を固定する必要がある。

1. CBT capacityを128Kにする。
2. Render resolutionを1920×1080にする。
3. Active Primitive数を記録する（Earth約64K / Moon約95K）。
4. Update Proportionを記録する。
5. `Reset / Classify / Split / Allocate / Bisect / Propagation / Reduce / Evaluate LEB`を別々にGPU timestampする。
6. DeformationをCBT Updateと別計測する。
7. Visibility Buffer / Material Passを別計測する。
8. Ray Tracing時はRTAS buildとtraceを分離する。
9. Cameraを高速移動させ、Memory booking不足 / under-tessellation / crackが出ないか確認する。
10. Split / Merge境界でNeighbor topologyをdebug表示し、T-junctionが残らないか確認する。

特に「Update Pass 0.2 ms」だけを比較すると誤解しやすいため、**Active Primitive数とUpdate Proportionを必ず一緒に取る**必要がある。

## 25. 設計判断のまとめ

CBT-V2の設計をDecision Trailとして並べると次のようになる。

```text
Planet-scale full-resolution meshは保存不能
    ↓
Prebuilt full-resolution LODを前提にしない
    ↓
Single adaptive triangulation representationを使う
    ↓
CBTをSparse GPU Memory Poolとして使う
    ↓
heapID + Neighborでcrack-free Bisectionを表現
    ↓
groupshared 32KB制約に合わせCBT Treeを階層ごとに圧縮
    ↓
allocation orderingを決定化してNeighbor更新をsync-free化
    ↓
Split前にworst-case memoryをtransaction的に予約
    ↓
Topology mutationとPropagationを複数Indirect Dispatchへ分離
    ↓
Sum ReductionでCBTを再valid化
    ↓
heapIDからLEB positionを評価
    ↓
Application固有Deformationを適用
    ↓
Raster / Ray Tracingへ接続
```

CBT-V2の価値は「Binary TreeでLODする」という一言では捉えにくい。

本質は、**巨大Surfaceのactive topologyをGPU上でSparseに保持し、allocation / topology mutation / neighbor consistency / LOD evaluationをframe単位で並列更新できるSystem Architecture**にある。

## 26. Knowledge Library向け持ち帰り

- CBTは`Bitfield + Sum-Reduction Tree`によるSparse Active Set / Memory Poolとして理解すると実装意図が掴みやすい。
- Large-scale procedural surfaceでは「元Meshを全部持ってLODする」前提そのものを疑う必要がある。
- Crack-free adaptive triangulationではNeighbor propagationが必須で、その最大allocationを先に保証することが安全性に直結する。
- GPU並列Topology更新ではGlobal Syncを増やすより、allocation ordering / ownershipを決定的にして同期を構造から消す方法が強い。
- Groupsharedへ全Treeを置くのではなく、Atomicが必要なlevel、Single-threadで処理できるlevel、derive可能なlevelを分けることでData footprintを大きく減らせる。
- Update PipelineをIndirect Dispatchのsubsetへ分けることで、全Pool slotへ毎Pass workを投げる必要がない。
- CBT Updateだけ高速でも、Material / Deformationが支配すればFrame全体は速くならない。ProfileはSystem全体で行う。
- Adaptive Primitive数が十分低ければ、Ray Tracing acceleration structureのfull rebuildも設計候補になり得るが、Demo条件を外して一般化しない。

## 関連資料

- Concurrent Binary Trees for Large-Scale Game Components, HPG 2024
- Concurrent Binary Trees for Large-scale Terrain Rendering, SIGGRAPH 2021
- A Deep Dive into Nanite Virtualized Geometry, SIGGRAPH 2021
- Rendering Water in Horizon Forbidden West, SIGGRAPH 2022
- Large Scale Terrain Rendering in Call of Duty, SIGGRAPH 2023
- Demo source: `github.com/AnisB/large_cbt`

## Knowledge Notes — 検証チェック

- [ ] CBT Update costを比較するとき、CBT capacity / Active Primitive数 / Update Proportion / Resolution / GPUを一緒に記録したか。
- [ ] Split前のMemory booking失敗時にTopology mutationが部分適用されない設計になっているか。
- [ ] High-speed camera movementでunder-tessellationやcrackを検証したか。
- [ ] Neighbor propagationのraceを避けるownership / allocation orderingが決定的か。
- [ ] Bitfield更新後にSum-Reduction Treeを再valid化しているか。
- [ ] Deformation / Visibility / Material costをCBT Updateと分離してProfileしたか。
- [ ] Ray TracingではPrimitive数とBLAS/TLAS rebuild costを同時に記録したか。
- [ ] Large-scale componentのData Generation問題とTriangulation / Rendering問題を混同していないか。
