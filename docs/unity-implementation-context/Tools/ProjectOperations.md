# Project Operations Tooling

> 複数の品質管理・Asset検証・設定管理機能を、巨大な万能Windowではなく共通基盤と独立Moduleへ分離して運用する。

- Knowledge ID: `tools.project_operations`
- Evidence maturity: **Medium**
- Context: Operations case study
- Primary resources: `RES-20260714-018`, `RES-20260724-014`, `RES-20260729-001`

---
## Source-derived facts

- IDOLY PRIDEの事例は安定運用に必要な複数機能を管理基盤へ集約している。
- 大規模運用の仕組みは個人・小規模Projectには過剰になり得るため、機能単位の採否が必要。
- TA資料ではAsset仕様Checker、DCC↔Engine Pipeline、Preview、Batch処理、Guide整備が手戻り削減に有効とされる。

## Recommended modules

| Module | 責務 | 出力 |
| --- | --- | --- |
| Project Health | Missing、Import、Settings、Reference。 | Issue listと修正候補。 |
| Asset Specification | Polygon、Bone、Name、Material、Texture。 | Pass/FailとLocation。 |
| Rendering Audit | Renderer、Variant、Queue、Feature。 | Evidence link付きReport。 |
| Operation Dashboard | 各Moduleの結果を集約。 | Statusのみ。修正責務は持たない。 |

## Tool contract

- Scanner、Fixer、Dashboardを分離し、Dashboardから暗黙の破壊変更をしない。
- Project全走査はCache・Incremental・対象Folder指定を持つ。
- Editor-only機能をRuntime Assemblyへ入れない。
- 会社向けSafe ImporterではProject情報Export、Screenshot、Git、Issue、組織情報を持たない。

## Failure signatures

### Editorが常に重い

Domain Reloadごとの全走査、AssetPostprocessor再帰、UI repaintを確認。

### 自動修正でAsset破損

Raw YAML編集、Undo/SerializedObject不足、Scope過大。

### Reportが読まれない

優先度、Owner、Location、Action、Evidenceが欠けている。

## Validation

大規模Projectを模したAsset数でScan時間、Incremental update、False positive、Undo、Domain Reload、CI batchmodeを確認する。

## Primary resources

RES-20260714-018、RES-20260724-014、RES-20260729-001
