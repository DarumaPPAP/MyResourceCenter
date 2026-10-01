# GPU Driven Rendering

> Culling、LOD、Meshlet、Indirect Draw、ECS Graphics、Resource schedulingを一括して語らず、CPU管理削減・GPU可視性・頂点帯域・Draw submissionの各層へ分解する。

- Knowledge ID: `rendering.gpu_driven_rendering`
- Evidence maturity: **High**
- Context: D3D12 algorithms + Unity case studies
- Primary resources: `RES-20260715-002`, `RES-20260715-006`, `RES-20260715-007`, `RES-20260715-008`, `RES-20260723-001`, `RES-20260723-002`, `RES-20260723-003`, `RES-20260724-001`, `RES-20260724-002`

---
## Source-derived facts

- 縮小Depth/Hi-ZとAABBを比較するOcclusion Cullingは、判定・Readback・粒度次第で高速化しない場合もある。
- Mesh Shader資料はMeshlet単位でFrustum、Backface、Small primitive等をRaster前に除去し、Meshlet圧縮とGraph-based LODを扱う。
- Pure DOTS事例ではGameObjectのRenderer/Culling管理が支配的な条件でBatch数とCPU時間を大幅に削減したが、条件依存である。
- Endfield事例はSoA/Chunk ECS、C++ Renderer、Read/Write依存、Transient Resource aliasing、Culling/Sort/Batchを統合しているが、標準Unityへ直接移植できない。

## Decision layers

| 層 | 選択肢 | 主な尺度 |
| --- | --- | --- |
| CPU data | GameObject / BRG / ECS Graphics | Entity数、Archetype、Bounds更新、Authoring cost。 |
| Visibility | Frustum / Occlusion / Hi-Z / GPU Culling | 候補数、False positive、Depth pyramid cost。 |
| Geometry | LODGroup / Meshlet / Compression | 頂点帯域、ALU、Silhouette、生成Pipeline。 |
| Submission | SRP Batcher / Instancing / Indirect | DrawCall、SetPass、Buffer update、Variant。 |

## Implementation contract

- GPU Resident Drawerを前提にせず、Project方針と対象Platformを確認する。
- CPU logicのJob化とRenderer管理削減を別Benchmarkにする。
- External D3D12 algorithmはUnity APIへ直訳せず、Compute/BRG/RMIの公開経路で再設計する。
- Meshlet生成・圧縮・LODはRuntimeではなくEditor/Offline Pipelineを優先する。

## Failure signatures

### Indirectなのに遅い

Buffer更新、Culling Dispatch、Barrier、少数Draw、Overdrawを確認。

### Archetype爆発

Component組合せ、Structural Change、Chunk利用率を確認。

### LODの継ぎ目

Meshlet境界、Silhouette、Error metric、Transitionを確認。

## Validation

同一SceneでGameObject/SRP Batcher、BRG、RenderMeshIndirect、Entities Graphicsを比較し、Main Thread、Render Thread、Culling、DrawCall、GPU、Memory、Authoring工数を記録する。

## Primary resources

RES-20260715-002 / 006 / 007 / 008、RES-20260723-001 / 002 / 003、RES-20260724-001 / 002、RES-20260714-016 / 017
