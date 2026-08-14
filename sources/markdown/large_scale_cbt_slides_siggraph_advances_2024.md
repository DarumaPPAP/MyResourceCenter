# Concurrent Binary Trees V2 — Large-Scale Game ComponentsをGPU上で維持するAdaptive Triangulation

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review + source-derived Drive note cross-check
coverage_status: complete
language: ja
source_id: 1ra0PbNCNcUl7xj2NKkwrQwbzN4BnzRrV
document_id: DOC-D992E586A541
-->

## この資料で分かること

- 地形・Ocean・Planetのような「1 componentが膨大なpixelを占める」Large-Scale Game Componentで、**Full-resolution Meshそのものを保持しない**Adaptive Triangulationがなぜ必要になるか。
- Concurrent Binary Tree（CBT）を、単なるLOD Treeではなく **GPU Sparse Memory Pool + active element iterator** として使う設計。
- Half-edge / Bisector / Neighbor propagationを使い、Split / Mergeを並列化しながらT-junctionやcrackを避ける考え方。
- 128K CBTをGroupsharedへそのまま展開せず、Atomic / Thread / Virtual / Raw Bitfieldへ分割して約3 KBまで圧縮するCBT-V2の実装方針。
- Split後にMemory不足へ陥るのではなく、Propagationまで含めたWorst-case slot数を先に予約するMemory Booking。
- Classify → Book → Split / Merge → Propagation → Bit update → ReductionというParallel Update Pipelineを、GPUの同期境界としてどう分解するか。

## 情報境界

本資料のContributionはLarge-Scale Game Componentのうち **Triangulation / Rendering側**であり、Texture / Sprite / Instance等のData Generation全般を解くものではない。資料中の`250+ FPS`、`128K entries`、`約7 MB`、`約3 KB groupshared`等は講演デモ／実装条件に紐づくReference Caseであり、他Engine・他Surfaceでの性能保証ではない。

## 1. Problem — Full-resolution Geometryを入力にできないScale

Planet-scale surfaceでは、最終的に必要になり得るGeometryを高密度Meshとして先に保持するだけでExabyte級へ到達し得る。講演ではEarth modelのFull-resolution Meshがその例として示され、通常のSSDに収めるという発想自体が成立しない。

ここで重要なのは「LODをもっと細かく作る」ことではない。**最高LODのSource Mesh自体をMaterializeできない**ため、Full-resolution inputを前提にしたGeometry hierarchyとは問題設定が異なる。

資料はNaniteを否定しているのではなく、NaniteのようにFull-resolution geometryをinputとして受け取る方式と、Planet-scale procedural / adaptive surfaceの前提が異なることを説明している。またNear / Farを別Representationへ分離するHybrid方式も可能だが、Free-flight cameraでは遷移位置の管理が難しくなる。CBT-V2は単一RepresentationのAdaptive TriangulationでScaleを跨ぐ方向を選ぶ。

講演デモではPS5-level hardware / Full HDで`250+ FPS`が提示される。ただしこれはCBT-V2全般の固定性能ではなく、そのDemo構成での結果として読む。

## 2. CBT = Bitfield + Sum-Reduction Tree

![Concurrent Binary Treeの基本構造](./images/cbt__033_ja.svg)

*図: CBTのLeaf BitfieldとSum-Reduction Treeを日本語で再構成。*

CBTはFull Binary Treeで、概念的には次の2層に分かれる。

- **Bitfield**: Leafが`0 / 1`を保持する。
- **Sum-Reduction Tree**: 各Nodeが自分のSubtree内に存在する`1`の数を保持する。

このときRootはActive bit数を表す。さらにReduction Treeを降りることで、Bitfield上で連続していない`n-th active bit`や`n-th inactive bit`を検索できる。

そのためCBTはMesh LOD専用構造ではなく、GPU上のMemory Pool Managerとして使える。PoolのslotとBitfieldを対応付け、`1 = allocated`、`0 = free`として管理すれば、Allocation / DeallocationとActive Entry列挙を同じ構造から行える。

```cpp
uint32_t available_memory();
uint32_t allocated_memory();
uint32_t atomic_allocation();
uint32_t atomic_deallocation();
```

Adaptive Meshでは、現在必要なBisector / TriangleだけがPoolに存在し、LOD判断に応じてslotが増減する。この「Topologyの可変性」と「Sparse Pool」を1つの構造へ統合できる点がCBTの核になる。

## 3. Triangulation — Splitは隣接Topologyまで更新する

![CBTをAdaptive Triangulationへ適用するTopology](./images/cbt__041_ja.svg)

*図: Bisector、heapID、Neighbor propagationの関係を原資料に基づき再構成。*

入力TopologyはHalf-edgeベースで扱われ、各Triangle / Bisectorには圧縮された`heapID`とNeighbor情報を持たせる。単純に1 TriangleだけをBisectionすると、隣接側とのEdge分割が一致せずT-junction / crackを作る可能性がある。

したがってSplitは局所Operationでは終わらず、必要ならNeighborへPropagationする。逆にMergeもNeighbor relationshipを壊さない条件で行う必要がある。

この設計上、1つのSplit requestが最終的に何slot必要とするかは「1 triangle増える」では決められない。Crack-free topology維持のためにNeighbor側まで追加Splitが波及する可能性があるからである。

## 4. CBT-V2 Compact Tree — 128K Treeを約3 KBのGroupsharedへ

![CBT-V2のCompact GPU Memory Representation](./images/cbt__056_ja.svg)

*図: Atomic / Thread / Virtual / Raw BitfieldへTree levelを分ける構造。*

128K entry相当のTreeを各Node`uint32_t`で素直に保持すると、Groupsharedへ載せるには大きすぎる。講演実装ではTree levelごとに必要精度と更新責務を見直し、次のように分割する。

### Atomic-friendly Sub-tree

上位Levelは多くのThreadから共有されるため、Atomic operationしやすい`uint32_t`中心で保持する。Root付近はSubtree countが大きく、必要bit数も多い。

### Thread Sub-tree

下位へ行くほど各Subtreeを特定Threadへ割り当てやすくなるため、16-bit / 8-bitへ圧縮できる。ここでは「全Nodeを同じ型にする」ことより、Levelごとの最大値に必要なbit幅を使う。

### Virtual Tree

さらに下のLevelは明示的に保存せず、保持しているLevelとBitfieldから導出する。

### Raw Bitfield

最下層BitfieldはStructuredBuffer側に置き、GroupsharedへTree全体を複製しない。

資料の128K CBT実装では、この分割によりGroupshared側を約`3 KB`まで縮小している。Memory Pool全体のDemo構成は約`7 MB`とされるが、これはTreeだけの値ではない点に注意する。

## 5. Memory Booking — 「Splitした後に容量不足」を禁止する

Adaptive SplitではNeighbor propagationが追加Allocationを要求するため、Operation途中でPool capacityへ到達するとTopologyを中途半端な状態にし得る。

CBT-V2はこれを避けるため、Frame開始時にMemory Bookingを行う。

```cpp
void cbt_new_frame();
void book_memory_space(uint32_t numSlots);
void cancel_memory_booking(uint32_t numSlots);
uint32_t allocate_next_available_slot(uint32_t bisectorID);
```

基本思想は、**Split前にPropagationまで含めたWorst-case slotを予約する**こと。Reservationに失敗するOperationは実行しない。実際に必要数が少なければ、未使用予約を`cancel_memory_booking()`で戻す。

これは単なるOptimizationではなく、Parallel topology updateをMemory capacityの中で成立させるCorrectness ruleである。

## 6. Parallel Update Pipeline

![CBT-V2 Parallel Update Pipeline](./images/cbt__update_pipeline_ja.svg)

*図: 原資料のUpdate Routineを、Memory BookingとReductionの同期境界が見えるよう再構成。*

Frame updateは大きく次の役割へ分けられる。

1. **Classify** — Screen-space / LOD条件からSplit / Merge候補を決定する。
2. **Book Memory** — Propagation込みWorst-case capacityを先に確保する。
3. **Split / Merge** — 許可されたTopology operationを並列に適用する。
4. **Propagation** — Crack-free条件を満たすためNeighborへ必要Operationを波及する。
5. **Allocate / Decode Bit** — Sparse Poolのslotを割り当て、Bit位置へ変換する。
6. **Atomic Bit Update** — Raw BitfieldのActive stateを更新する。
7. **Sum Reduction** — Reduction Treeを再構築し、次のFrameでactive/inactive検索可能に戻す。

重要なのは、これらを巨大な1 Kernelへ押し込むことではない。Data dependencyとSynchronization pointを見極め、GPUが大きなActive Setを並列処理できるPassへ分けることにある。

## 7. CBT-V2で何がScaleするのか

CBT-V2がScaleさせる対象は、単なるTriangle countではない。

- Active elementのSparse enumeration
- Adaptive subdivision / merge
- GPU-side allocation / release
- Neighbor-aware crack-free topology update
- Bounded memory capacity内でのParallel operation

つまり「LOD Meshを選ぶ」のではなく、**必要な細分化要素そのものをGPU上で生成・破棄し続ける基盤**として理解した方が近い。

このためTerrain / Ocean / Planetのように、Camera scaleが極端に変化し、事前に最高密度Meshを保持したくないSurfaceで特に意味を持つ。一方、小規模な固定Mesh sceneへ導入すれば常に得をする、という資料ではない。

## 8. 実装時に見るべきTrade-off

CBT-V2を評価するときはTriangle countだけでは不十分である。Sourceが示す設計から、少なくとも次の観測点が必要になる。

| 観測対象 | 見る理由 |
|---|---|
| Pool capacity / booking failure | Worst-case propagationを許容できるか |
| Groupshared footprint | Tree search / update KernelのOccupancyに影響する |
| Split / Merge propagation回数 | Topology constraint由来の追加仕事を見る |
| Reduction cost | Bit update後にSearchable stateへ戻すコスト |
| Dispatch / synchronization | Parallel pass分割の固定費を見る |
| Visible triangle density | 品質側のAdaptive結果を見る |

## まとめ

CBT-V2の本質は「Binary TreeでLODする」ことではない。`Bitfield + Sum-Reduction Tree`をGPU Memory Poolへ使い、Bisector / Neighbor topologyをSparse slot上で動的に維持し、Memory BookingでWorst-case capacityを保証した上でSplit / Mergeを並列化する点にある。

Planet-scaleのようにFull-resolution Geometryを事前保持できない問題では、Single adaptive representationという設計そのものが価値を持つ。CBT-V2はそのRepresentationをGPU上で更新可能にするData StructureとUpdate Routineをセットで提示している。
