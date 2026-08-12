<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CBT, LOD, GPUDriven, Terrain, Tessellation, AdaptiveMesh, ParallelUpdate
level: algorithm / implementation
engine: General / research-to-production
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Concurrent Binary Trees V2 — Large-scale SurfaceをGPUでAdaptiveに更新する

## この資料で分かること

- Planet/Terrain/OceanのようにFull-resolution source mesh自体が保持不能なSurfaceへ、Prebuilt cluster hierarchyとは異なるAdaptive Triangulationを使う理由。
- Bitfield + Sum-Reduction TreeをGPU Memory Poolとして使うCBTの基本構造。
- `heapID + neighbor`を持つHalf-edge/BisectorでCrack-free Bisectionを維持する方法。
- 128K CBTをDX12 32KB groupshared制約へ収めるCompact Tree分割。
- Split前にWorst-case Memoryを予約し、Topology consistencyを壊すSplitを拒否する設計。
- Classify→Split/Merge→Propagation→Reduction→LEB EvaluationまでをParallel Passへ分解するUpdate Pipeline。

## Full-resolution Meshを前提にしない

Planet scaleでは最終解像度MeshがExabyte級になり得るため、「Full source meshを事前生成してCluster/DAG化する」前提そのものが成立しない。Near/Farを別RepresentationにするHybridもFree-flight CameraではTransition managementが難しい。

CBT-V2は**1つのAdaptive Triangulationを必要な場所だけRefine/Simplify**してScaleを跨ぐ。

## CBT = Bitfield + Sum-Reduction Tree

![CBT basic structure](./images/cbt__033_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Leaf BitfieldはActive/Free slot、Internal NodeはSubtree内Active count。Rootで使用量を知り、Tree descendでn-th active/free slotを検索できるため、Sparse GPU Memory PoolのAllocation/Iterationへ使える。

## Triangulation — Splitは隣接Topologyへ波及する

![CBT triangulation data](./images/cbt__041_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Half-edge/Bisectorを`heapID`とNeighbor pointerで管理する。Triangleを単独SplitするとT-junction/Crackが生じるため、必要なBisectionをNeighborへPropagateする。

つまりLOD Decisionは「1 Triangleを増やす」だけでなく、**Topology consistencyのために必要な追加Allocationまで予約する問題**になる。

## Compact GPU Tree — 32KBへ入る部分だけ持つ

128K CBTのFull Sum Treeを32-bitでgroupsharedへ置くと約1MBで、DX12の32KB制約へ入らない。そこで:

- 上位: Atomic-friendly 32-bit subtree
- 中位: 1 thread所有のCompact subtree
- 下位: 明示保存しないVirtual tree
- 最下位: Raw 64-bit bitfield

へ分解する。

![Compact CBT representation](./images/cbt__056_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Shared Memoryへ必要Tree levelだけをLoadし、Atomicが必要な領域だけ32bitを払う。

## Memory Booking — Splitしてから足りない、を許さない

1 SplitがNeighbor propagationを呼ぶため、Actual allocation数はLocal decisionより増える。Split前にWorst-case required memoryを評価し、Capacityを超える場合はSplit自体を拒否する。

Topologyを壊してからRollbackするより、**Consistencyを維持できるOperationだけCommitする**。

## Parallel Update Pipeline

主要PassはReset → Classify → Split → Decode → Bisect → Propagate Bisect → Prepare Simplify → Simplify → Propagate Simplify → Reduction → Evaluate LEB → Deformation。

Allocation indexとSubdivision patternをDeterministicにして、Neighbor updateを同期なしで予測しやすくする。Screen-space Triangle area、Backface、Multi-frustum等でRefine/Simplifyを決める。

## Performance Boundary

SourceのAMD 6650 XT（PS5相当目安）ではCBT Updateを約0.2ms以内へ抑える例。Demo全体ではVisibility Buffer / Material Pass / Deformation / RTAS rebuild/trace等が別Costとして存在するため、CBT updateだけをRenderer総Costと混同しない。

## 情報境界

- 原本159ページPDFをRaw取得しText Layerを全確認、ページ画像も範囲別に確認した。
- HPG Paper公開後にImplementationが再設計されたとSource自身が述べるため、本Noteは講演V2 implementationを優先する。
- 既存3図はCBT Structure / Triangulation / Compact MemoryというCritical Clusterとして継続採用した。
