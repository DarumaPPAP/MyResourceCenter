# Knowledge Rebuild Master Worklog

> Baseline reset: 2026-08-13  
> Recovery reconciliation: 2026-08-14  
> Scope: `sources/markdown/*.md` のHuman Knowledge Note **82件を全件再作成**する。  
> Current verified completion: **8 / 82 DONE**。  
> Recovery-only WIP: **3件（Legacy 09-11）** が`main`に存在するが、停止したAgent実行でVerifier / QAが閉じていないため`DONE`へ昇格しない。

## 正本とBacklog

- Legacy 28件: `catalog/rebuild-backlog-legacy.json`
- CEDEC 2026 54件: `catalog/rebuild-backlog-cedec2026.json`
- Source Registry / Original / Evidence Workspace / Skillsは削除しない。
- Backlog JSONは**対象を忘れないためのread-only台帳**。完成したHuman Noteの公開Catalogは`catalog/documents*.json`へ再登録する。
- `catalog/documents.json`には、現時点で7 Gateを閉じた **8件のみ**を登録する。Recovered WIPは本文を保持してもCatalogへPublishしない。

## 2026-08-14 Recovery reconciliation

手動Recoveryで11件のMarkdown本文・関連Figureが`main`へ戻ったため、Repository stateを次のように整理した。

- **DONE 8件**: Legacy 01-08。Catalog / Metaへ再登録する。
- **Recovered WIP 3件**: Legacy 09（学園アイドルマスター）、Legacy 10（Serac）、Legacy 11（Frostbite Volumetrics）。成果物は失わないが、停止時点でVerifier / QA完了を確認できないため未Publish扱い。
- Visibility VRS / GIBS / Frostbite VolumetricsのRepresentation Decisionが旧Figure pathを指していたため、現在のMarkdownで実際に使用するArtifactへ整合させた。
- CEDEC 2026 54件は今回のRecovery対象外。`catalog/documents-cedec2026.json`は未Publishのまま維持する。
- 2026-08-14の手動`main` Pushで起動したGitHub ActionsはRunnerがStepを開始する前に終了しており、Repository Validationの合否として扱わない。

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
- **Recovered / WIP / mainに存在する**ことと**DONE / Published**を同義にしない。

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

**工数の数え方:** 1資料 = 7 Gate Unit。82資料 = **574 Gate Units**。  
現時点でDONEとして閉じた工数は **56 / 574 Gate Units**。WIPの途中Gateは完了数へ加算しない。

## Batch Progress

Legend: `TODO / ACTIVE / BLOCKED / DONE`

| Batch | Backlog | 対象 | 資料数 | 工数 | Status | 完了 | Figure数 | Notes |
|---|---|---|---:|---:|---|---:|---:|---|
| B01 | Legacy | 01-03 | 3 | 21 | DONE | 3/3 | 13 | Recovery後もDONEを維持 |
| B02 | Legacy | 04-06 | 3 | 21 | DONE | 3/3 | 13 | Caldera / Neural LightGrid / Visibility VRS。現行Figure構成へ再整合 |
| B03 | Legacy | 07-09 | 3 | 21 | ACTIVE | 2/3 | 11 | 07 Smolder / 08 GIBS = DONE。09 学園アイドルマスター = Recovered WIP、Verifier / QA再開が次 |
| B04 | Legacy | 10-12 | 3 | 21 | TODO | 0/3 | 0 | 10 Serac / 11 Frostbite VolumetricsはRecovered WIPとして本文保持。12未着手 |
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
- Current: **8 / 82 DONE**, **3 Recovered WIP**, **71未完了**
- `DONE`条件: 7 Gate完了。FIGはRepresentation Decisionで不要と判定した場合のみ`N/A`可。
- Batch完了時にこの表の`Status / 完了 / Figure数 / Notes`を書き換えてCommitする。
- Recovered WIPはVerifier / QAを再開し、Catalog登録・Validator完了後にのみ`DONE`へ移す。
- 次回開始位置: **B03 / Legacy 09（学園アイドルマスター）**
