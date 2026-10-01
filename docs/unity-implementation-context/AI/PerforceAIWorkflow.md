# Perforce & AI Workflow

> 大容量Game AssetとSourceを一元管理するP4へAIを接続する際、Role別Client、Stream、権限、Workspace、Audit、機密境界を先に設計する。

- Knowledge ID: `ai.perforce_ai_workflow`
- Evidence maturity: **High**
- Context: DevOps / large binary assets
- Primary resources: `RES-20260724-007`

---
## Source-derived facts

- Perforce P4は集中型RepositoryでSource Codeと3D Model、Texture、Sound等の大容量Binaryを一元管理する。
- P4V、Designer向けP4 One、CLIのP4、管理用P4AdminなどRole別Clientを持ち、UnityやDCC、IDE、CIとPlugin連携できる。
- Parallel sync、対応BinaryのDelta transfer、Streamの親子関係とMerge flow可視化など、大規模Team向け機能を持つ。
- AI連携はRepository内容を無条件に外へ送ることではなく、許可されたMetadata・Diff・Task・検索結果を権限内で扱う必要がある。

## P4 workflow contract

| 領域 | 設計 | AI利用 |
| --- | --- | --- |
| Workspace | Client view、Stream、Writable範囲。 | Task対象だけMaterialize。 |
| Assets | Exclusive lock、File type、Large binary。 | Binary内容を推測せずMetadata確認。 |
| Change | Changelist、Shelve、Review、Merge。 | Task-owned diffだけ作成。 |
| Identity | User、Service account、Least privilege。 | Credential値をContextへ出さない。 |
| Audit | Command、File、Result、Approval。 | AI操作を追跡可能にする。 |

## AI security boundary

- 会社Projectでは認証情報、Server address、Workspace path、User/Organization、Customer、Issue、未公開AssetをSchemaに含めない。
- External AIへP4 Full depotを渡さず、外部でPortable成果物を作成してSafe Importする。
- 社内承認AIでもAccess tokenはSecret storeから実行時注入し、Prompt・Log・Reportへ値を残さない。
- Designer向け操作はP4 One/P4Vの既存UXを維持し、AI CLI操作を必須にしない。

## Failure signatures

### 大量Fileを取得する

Client view、Search scope、Materialization、Task contractを確認。

### Binary conflict

Exclusive lock、Stream、Owner、Shelveの運用を確認。

### 機密がReportへ出る

Absolute path、Server、User、Changelist description、Issue連携を除外。

## Validation

Read-only search、Task-scoped checkout、Shelve、Rollback、権限拒否、Binary lock、Audit log、Secret scanをStaging depotでTestする。

## Primary resource

RES-20260724-007
