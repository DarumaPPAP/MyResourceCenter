# Knowledge Rebuild Master Worklog

> Baseline: 2026-08-13  
> Scope: `sources/markdown/*.md` のHuman Knowledge Note **82件を全件再作成**する。  
> Reset state: **0 / 82 DONE**。旧Human Note本文は品質基準から除外し、Source / Original / Evidence / Skillsを正本として再構築する。

## 正本とBacklog

- Legacy 28件: `catalog/rebuild-backlog-legacy.json`
- CEDEC 2026 54件: `catalog/rebuild-backlog-cedec2026.json`
- Source Registry / Original / Evidence Workspace / Skillsは削除しない。
- Backlog JSONは**対象を忘れないためのread-only台帳**。完成したHuman Noteの公開Catalogは`catalog/documents*.json`へ再登録する。

## 運用ルール

- ユーザーがこの表を渡して「次」と言ったら、`Status != DONE` の最小Batchから再開する。
- 1回の処理上限は原則 **3資料 / 1 Batch**。巨大資料・画像主体資料は1〜2資料へ縮小してよい。
- 1資料を途中で次へ流さず、下記7 Gateを閉じてから`DONE`にする。
- 旧`evidence.jsonl` / `representation.json`は参考資料であり、再レビューなしに正しいと仮定しない。
- Figure枚数を先に決めない。`Representation Decision`の結果だけで0枚〜複数枚を決定する。
- `visualRequired: true`なのにFigureが無い場合は`DONE`禁止。
- Sourceを十分に取得できない場合は`BLOCKED`。一般論・推測で埋めて完成扱いにしない。
- `strengthen-markdown`のAnti-summary条件に抵触する短文・数個の箇条書き資料はPublishしない。
- Markdown完成後にCatalogへ再登録し、Validationまで通して1資料完了とする。
- Knowledge Rebuildでは既知のEvidence / Representation GitHub Actions失敗を完了条件にしない。CIが修復されるまでは`tools/validate_library.py`の結果をBatchの主Validation Gateとして扱う。

## 1資料あたりの7 Gate

| Gate | 内容 |
|---|---|
| SRC | 原資料のStructure / Text / Visualを必要範囲までReview |
| EVD | Critical / Important EvidenceとCoverageを確定 |
| KCL | Knowledge Clusterを構成し、Decision trailを保持 |
| REP | Prose / Table / Code / Original Figure / Diagram / Chartを判定 |
| FIG | 必要Figureを生成・Visual QA。不要なら`N/A`判定を記録 |
| NOTE | Human Knowledge Note V2を作成 |
| QA | Presentation / Source boundary / Catalog / Validator確認 |

**工数の数え方:** 1資料 = 7 Gate Unit。82資料 = **574 Gate Units**。時間見積ではなく、抜け漏れ防止用の作業単位として使う。

## Batch Progress

Legend: `TODO / ACTIVE / BLOCKED / DONE`

| Batch | Backlog | 対象 | 資料数 | 工数 | Status | 完了 | Figure数 | Notes |
|---|---|---|---:|---:|---|---:|---:|---|
| B01 | Legacy | 01-03 | 3 | 21 | DONE | 3/3 | 13 | 3 Human Knowledge Notes / Validator passed |
| B02 | Legacy | 04-06 | 3 | 21 | ACTIVE | 3/3 | 9 | Notes / Figure pairs / Catalog / Meta completed; local Validator execution pending; CI non-blocking |
| B03 | Legacy | 07-09 | 3 | 21 | TODO | 0/3 | TBD | |
| B04 | Legacy | 10-12 | 3 | 21 | TODO | 0/3 | TBD | |
| B05 | Legacy | 13-15 | 3 | 21 | TODO | 0/3 | TBD | |
| B06 | Legacy | 16-18 | 3 | 21 | TODO | 0/3 | TBD | |
| B07 | Legacy | 19-21 | 3 | 21 | TODO | 0/3 | TBD | |
| B08 | Legacy | 22-24 | 3 | 21 | TODO | 0/3 | TBD | |
| B09 | Legacy | 25-27 | 3 | 21 | TODO | 0/3 | TBD | |
| B10 | Legacy | 28 | 1 | 7 | TODO | 0/1 | TBD | |
| B11 | CEDEC2026 | 001-003 | 3 | 21 | TODO | 0/3 | TBD | |
| B12 | CEDEC2026 | 004-006 | 3 | 21 | TODO | 0/3 | TBD | |
| B13 | CEDEC2026 | 007-009 | 3 | 21 | TODO | 0/3 | TBD | |
| B14 | CEDEC2026 | 010-012 | 3 | 21 | TODO | 0/3 | TBD | 011 = NINJA GAIDEN 4 |
| B15 | CEDEC2026 | 013-015 | 3 | 21 | TODO | 0/3 | TBD | |
| B16 | CEDEC2026 | 016-018 | 3 | 21 | TODO | 0/3 | TBD | |
| B17 | CEDEC2026 | 019-021 | 3 | 21 | TODO | 0/3 | TBD | |
| B18 | CEDEC2026 | 022-024 | 3 | 21 | TODO | 0/3 | TBD | |
| B19 | CEDEC2026 | 025-027 | 3 | 21 | TODO | 0/3 | TBD | |
| B20 | CEDEC2026 | 028-030 | 3 | 21 | TODO | 0/3 | TBD | |
| B21 | CEDEC2026 | 031-033 | 3 | 21 | TODO | 0/3 | TBD | |
| B22 | CEDEC2026 | 034-036 | 3 | 21 | TODO | 0/3 | TBD | |
| B23 | CEDEC2026 | 037-039 | 3 | 21 | TODO | 0/3 | TBD | |
| B24 | CEDEC2026 | 040-042 | 3 | 21 | TODO | 0/3 | TBD | |
| B25 | CEDEC2026 | 043-045 | 3 | 21 | TODO | 0/3 | TBD | #043は巨大Source取得制約を再確認 |
| B26 | CEDEC2026 | 046-048 | 3 | 21 | TODO | 0/3 | TBD | |
| B27 | CEDEC2026 | 049-051 | 3 | 21 | TODO | 0/3 | TBD | |
| B28 | CEDEC2026 | 052-054 | 3 | 21 | TODO | 0/3 | TBD | |

## Completion definition

- Total: **28 Batch / 82資料 / 574 Gate Units**
- `DONE`条件: 7 Gate完了。FIGはRepresentation Decisionで不要と判定した場合のみ`N/A`可。
- Batch完了時にこの表の`Status / 完了 / Figure数 / Notes`を書き換えてCommitする。
- 次回開始位置: **B02 / Legacy 04-06 — QA / local Validator**
- B02 Validator完了後の対象: `AlexanderMueller_Smolder_Siggraph26.pptx` / `Apers_Advances-s2024_Shipping-Dynamic-GI.pdf` / `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`
