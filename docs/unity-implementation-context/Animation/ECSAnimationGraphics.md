# ECS Animation & Graphics

> ECSを目的にせず、Animator更新、Transform、Culling、Renderer管理、Draw submissionのどこが支配的かを測り、Data-Oriented化する範囲を決める。

- Knowledge ID: `animation.ecs_animation_graphics`
- Evidence maturity: **High**
- Context: Unity ECS + custom engine cases
- Primary resources: `RES-20260714-006`, `RES-20260723-001`, `RES-20260723-002`, `RES-20260723-003`, `RES-20260724-001`, `RES-20260724-002`

---
## Source-derived facts

- Unity ECS SkinMesh事例は多数CharacterのAnimation CPU負荷削減を狙い、ECS上でSkinning dataを処理する。
- Entities Graphics事例はRenderMeshArray、MaterialMeshInfo、DOTS Instancing、SubScene/Bakerを利用する。
- ECS data設計ではArchetype/Chunk、連続Memory、IEnableableComponent、Structural Change、Managed境界が性能を左右する。
- 10万Renderer事例ではJob SystemだけではRenderer/Culling CPU負荷が残り、Pure DOTSで描画構造を変えた条件で大幅改善した。
- Endfield事例はSoA/Chunkと独自C++ Rendererを採用するが、標準Entitiesの性能保証ではない。

## Adoption decision

| 症状 | 候補 | 注意 |
| --- | --- | --- |
| Animator CPU | Burst/Jobs、GPU Skinning、ECS Animation。 | Animation feature互換。 |
| Renderer CPU | BRG、Entities Graphics、Indirect。 | Authoring/Baker移行。 |
| Transform更新 | LocalTransform/Job。 | Hierarchyと同期。 |
| 大量同種Mesh | DOTS Instancing。 | Material PropertyとShader対応。 |

## Data contract

- Componentは更新頻度とQuery単位で分離し、Archetype組合せを無制限に増やさない。
- Managed Object、UnityEngine.Object、GCHandle境界を短時間に限定する。
- Structural Change、Entity生成破棄、Chunk utilizationをProfilerで確認する。
- Animation品質、Root Motion、IK、Event、Timeline連携をAcceptanceへ含める。

## Failure signatures

### ECS化しても速くない

Entity数が少ない、Renderer側が未移行、Job overhead、Archetype分散を確認。

### Memoryが増える

Chunk空き、重複Buffer、Hybrid component、Baker outputを確認。

### 制作が破綻

Authoring、Preview、Animation editing、Debug tool不足を評価。

## Validation

同一Character数・Animation・CameraでAnimator/GameObject、Jobs、ECS Animation、Entities Graphicsを比較し、Main/Render/GPU、Memory、制作工数、機能欠落を記録する。

## Primary resources

RES-20260714-006、RES-20260723-001 / 002 / 003、RES-20260724-001 / 002
