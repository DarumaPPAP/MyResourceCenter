# Representation Review — NINJA GAIDEN 4 120fps

このFileはHuman Knowledge Noteではなく、Representation DecisionのReview記録。

## Result

- Critical Evidence: 19 / 19 Decision coverage
- Knowledge Cluster decisions: 13
- Visual Required: 8
- Non-visual / Mixed: 5
- Figure count was not predetermined.

## Visual Required decisions

| Decision | Topic | Representation | Artifact |
|---|---|---|---|
| REP-001 | 120fps Production Timeline | Timeline | `ng4__120fps_timeline_ja.svg` |
| REP-002 | OK / Safe / NG / Hitch | Bar chart | `ng4__acceptance_thresholds_ja.svg` |
| REP-003 | Optimization Production Loop | Swimlane | `ng4__optimization_swimlane_ja.svg` |
| REP-004 | GPU / CPU Frame Budget | Bar chart | `ng4__frame_budgets_ja.svg` |
| REP-005 | Deferred Rendering Pipeline | High-Level | `ng4__render_pipeline_ja.svg` |
| REP-006 | Dependency-driven Job System | Architecture | `ng4__job_system_architecture_ja.svg` |
| REP-007 | Hierarchy Update Queue | Flowchart | `ng4__hierarchy_update_flow_ja.svg` |
| REP-008 | Profiler Routing | Process | `ng4__profiler_routing_ja.svg` |

## Deliberately not diagrammed

- Lock / Affinity: Code + benchmark + proseの方がSource条件を保持しやすい。
- Translucency Techniques: 独立Technique群を1 Flowへ連結するとSourceにない因果を作る。
- GPU Resource / Throughput Trade-offs: FSR2 / Bindless / Async Compute / CPU Culling等は独立したTrade-off。
- Content Quality Ownership: Knob / Responsibility / ConditionはTableの方が精密。
- Failure / Trade-off: 原因・Cost・Boundaryの並列比較なのでTableが適切。

詳細なScore / Evidence bindingは `representation.json` を正本とする。
