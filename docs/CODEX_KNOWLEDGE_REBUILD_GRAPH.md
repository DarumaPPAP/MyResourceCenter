# Codex Knowledge Rebuild Graph Architecture

## Goal

MyResourceCenterのLegacy 28件 + CEDEC 2026 54件、合計82 Human Knowledge Notesを、B01品質を最低基準としてCodexで一括完遂する。

ここでの「一括」は82資料を一つのContextで同時作文する意味ではない。
**一度のGoalで82資料をQueue化し、最大3 Document Pipelineを並列に走らせ、各資料を独立検証して最後に統合する**。

## Why Graph Engineering

3資料ずつ手動処理すると、Source再取得、Evidence、Figure、Catalog、Validatorの操作コストが繰り返される。一方、82資料を単純な巨大Promptへ入れるとContext混線、Source境界の崩壊、Figureノルマ化、後半品質低下が起きやすい。

Graph方式では品質の単位をDocumentに固定する。

```text
Master Goal
  ↓
82 Document Queue
  ↓
┌─────────┬─────────┬─────────┐
│ Worker A│ Worker B│ Worker C│
└─────────┴─────────┴─────────┘
  ↓           ↓           ↓
SRC→EVD→KCL→REP→FIG→NOTE→VERIFY→VALIDATE
  ↓           ↓           ↓
             DONE
               ↓
       Integration Single Writer
               ↓
          Global Validator
```

## Quality invariant

並列化してよいのは**Document ownershipが交差しない範囲だけ**。

Document WorkerはCatalogやMetaを編集しない。これにより3 Workerが同時に完了しても共有JSONの競合が起きない。

MakerとVerifierを分ける。Verifierは最終NoteをSource / Evidence / Representationへ逆照合し、Source外推測、Decision Trail欠落、条件なしPerformance値、FigureのUnsupported relationを検出する。

## B01 Golden Reference

- Branch: `knowledge/rebuild-b01-legacy-001-003`
- Commit: `855f2fc966f8654a9a6b022a67f8ef184935f0e5`
- Documents: 3
- Figures: 13 localized + 13 source
- `tools/validate_library.py`: PASS

B01の文章構成を全資料へコピーする必要はない。品質の最低条件だけを参照する。

## Source strategy

Original SourceがGoogle Drive等の外部保管にある場合、Codex実行環境からRead-only取得できるようにする。

優先順位:

1. Original PDF / PPTX
2. Source-faithful parsed / rendered evidence
3. 既存Evidence Workspace（Source hashが一致し、再検証可能な場合）
4. Public official sourceによる補完

Source 1–3がCritical Clusterを支えられない場合、一般論でCompleteにせずBLOCKED。

## State model

`tools/knowledge_rebuild_orchestrator.py`が82件Queueを生成する。

Status:

- `ready`
- `claimed`
- `done`
- `blocked`
- `failed`

B01のCatalog登録済み3件は`init`時にGolden `done`として扱い、残り79件を`ready`へ置く。

## Validation layers

### Document Gate

- Evidence Workspace整合
- Representation Decision整合
- Figure Contract / Overflow
- Library validator
- Independent Verifier

### Global Gate

- 82 Backlog unique
- 82 Catalog entries
- 全件V2
- 全件Source metadata
- Evidence complete
- Critical Evidence complete
- Figure unresolved 0
- Retrieval regression PASS

新設 `scripts/check_rebuild_contract.py` は、既存 `validate_library.py` の「unmarked NoteがV2 validationを回避できる」穴をFinal Gateで閉じる。

## CI policy

GitHub ActionsはSupplemental Evidence。

既知のEvidence / Representation CI障害やRunner問題だけで、Local Repository Validator PASSをBlockしない。ただしCIが実際のSource / Contract Failureを新たに示した場合は矛盾Evidenceとして確認する。

## Failure routing

- Source unavailable → `BLOCKED_SOURCE`
- Unsupported claim → MakerへLocal Patch
- Missing Critical Evidence → EVDへ戻す
- Wrong Representation → REPへ戻す
- Figure overflow / unsupported relation → FIGへ戻す
- Thin / unmarked Note → NOTEへ戻す
- Shared Catalog conflict → IntegrationだけをRe-run

Validatorを弱めてFailureを消すことは禁止。

## Final output

- 82 Knowledge Notes
- Evidence Workspace 82件
- Representation Decision 82件
- Decision結果に応じたFigure群
- Catalog / Meta
- Search / Evidence index
- Final Worklog
- Local Validation Evidence
- BLOCKEDがある場合は完全成功を装わない一覧
