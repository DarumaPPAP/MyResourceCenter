# Knowledge Rebuild Master Worklog — Source-Faithful Reset

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **1 / 82**  
> Pending: **81 / 82**  
> Processing restart point: **Legacy #001 (ACTIVE)**

## Why this worklog was reset

以前の`DONE`は、Primary Sourceを全ページReviewしたうえで重要Knowledge Clusterへ再編集する`progressive synthesis / Knowledge Note`基準を含んでいた。

ユーザー確認の結果、これは本来の目的である **PPTX / PDFの情報量・説明順・具体例・Code・数値・失敗例・補助説明を可能な限り保持してMarkdownへ変換すること** から離れていた。

そのため、旧`DONE`はSource-faithful migrationの完了数として数えない。

既存Markdown / Figure / Evidence / Catalogは削除せず、移行中の比較材料として保持する。

## Approved reference implementation

CEDEC 2026 #007 `GPGPU × クロスシミュレーション` は新Skillで再作成し、ユーザー確認済みのReference Implementationとして扱う。

- Source Units: 110
- normalized: 101
- merged-with-adjacent: 8
- omitted-with-reason: 1
- unreadable: 0
- Status: `DONE_SOURCE_FAITHFUL`

ただし処理順はLegacy #001から再開する。

## Canonical registries

- Legacy source registry: `catalog/rebuild-backlog-legacy.json` — 28 documents
- CEDEC 2026 source registry: `catalog/rebuild-backlog-cedec2026.json` — 54 documents
- Migration status: `catalog/source-faithful-rebuild-status.json`
- Conversion protocol: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

Backlog内の旧`coverageStatus`はSource-faithful migration statusとして解釈しない。

## Primary Source rule

Google Driveの原本PDF / PPTXをPrimary Sourceとして使用する。

最初の再開対象 **Legacy #001 — Adaptive Voxel-Based Order Independent Transparency（AVBOIT）** はGoogle Driveで原本を取得・全136ページReview済み。

- Original: `AVBOIT_SIG2025_MDROBOT-final.pdf`
- Drive ID: `10sUfQ6bC9Xba1PAnoTZEpdRlait8lFUk`
- Size: 6,089,237 bytes
- Source Units: 136 pages
- Preservation Map: `reports/source-faithful/legacy-001-avboit-preservation-map.md`
- Current gates: `SRC=CLOSED`, `MAP=CLOSED`, `TXT=ACTIVE`, `VIS=ACTIVE`

Legacy #002 `AdavanceRealtimeRendering_NanoMesh0810.pdf` もDrive上で原本を確認済み。

## Completion gates

1 document = 8 gates.

| Gate | Requirement |
|---|---|
| SRC | Primary Source取得 / Structure・Text・Visual・Speaker Notes確認 |
| MAP | 全page / slideのPreservation Map確定 |
| TXT | Bullet / Sub-bullet / Code / Equation / Number / Example保持 |
| VIS | Visual-only factを確認し、original / reconstructed / accountedを決定 |
| NOTE | Source teaching orderを基本維持したSource-faithful Markdown完成 |
| REP | Supplemental figure / table / code presentation決定。Retention判断は禁止 |
| QA | 原資料 vs Markdown照合。欠落・誤圧縮・Source boundary確認 |
| CAT | Catalog / evidence state / migration status / worklog同期 |

Total migration effort: **82 × 8 = 656 Gate Units**.

Current source-faithful closed effort: **10 / 656 Gate Units** (Reference CEDEC #007 = 8, Legacy #001 AVBOIT SRC+MAP = 2).

## Execution window

Tracking Batchは進捗把握用で、実行量を固定しない。

- Light: 3–4 docs
- Standard: 2–3 docs
- Heavy / 100+ pages / image-heavy / notes-heavy: 1–2 docs
- Extreme / >300MB / source-access constrained: 1 doc

資料数を増やすためにRetentionを削らない。

## Reset Progress

Legend: `TODO / ACTIVE / DONE_SOURCE_FAITHFUL / REFERENCE_DONE`

| Batch | Collection | Range | Status | Done | Notes |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | ACTIVE | 0/3 | **#001 AVBOIT: SRC+MAP closed; TXT/VIS active** |
| L02 | Legacy | 004-006 | TODO | 0/3 | |
| L03 | Legacy | 007-009 | TODO | 0/3 | |
| L04 | Legacy | 010-012 | TODO | 0/3 | |
| L05 | Legacy | 013-015 | TODO | 0/3 | |
| L06 | Legacy | 016-018 | TODO | 0/3 | |
| L07 | Legacy | 019-021 | TODO | 0/3 | |
| L08 | Legacy | 022-024 | TODO | 0/3 | |
| L09 | Legacy | 025-027 | TODO | 0/3 | |
| L10 | Legacy | 028 | TODO | 0/1 | |
| C01 | CEDEC2026 | 001-003 | TODO | 0/3 | |
| C02 | CEDEC2026 | 004-006 | TODO | 0/3 | |
| C03 | CEDEC2026 | 007-009 | REFERENCE_DONE | 1/3 | #007 approved Reference; #008-009 remain |
| C04 | CEDEC2026 | 010-012 | TODO | 0/3 | |
| C05 | CEDEC2026 | 013-015 | TODO | 0/3 | |
| C06 | CEDEC2026 | 016-018 | TODO | 0/3 | |
| C07 | CEDEC2026 | 019-021 | TODO | 0/3 | |
| C08 | CEDEC2026 | 022-024 | TODO | 0/3 | |
| C09 | CEDEC2026 | 025-027 | TODO | 0/3 | |
| C10 | CEDEC2026 | 028-030 | TODO | 0/3 | |
| C11 | CEDEC2026 | 031-033 | TODO | 0/3 | |
| C12 | CEDEC2026 | 034-036 | TODO | 0/3 | |
| C13 | CEDEC2026 | 037-039 | TODO | 0/3 | |
| C14 | CEDEC2026 | 040-042 | TODO | 0/3 | |
| C15 | CEDEC2026 | 043-045 | TODO | 0/3 | |
| C16 | CEDEC2026 | 046-048 | TODO | 0/3 | |
| C17 | CEDEC2026 | 049-051 | TODO | 0/3 | |
| C18 | CEDEC2026 | 052-054 | TODO | 0/3 | |

## Legacy #001 AVBOIT — current migration state

Preservation Map summary:

- normalized: **83**
- merged-with-adjacent: **48**
- visual-preserved: **3**
- omitted-with-reason: **2**
- unreadable: **0**
- Total: **136 / 136 accounted**

`omitted-with-reason` はAVBOIT技術情報ではなく、SIGGRAPH promotional slideとunique informationを持たないclosing boilerplateのみ。

既存 `Knowledge Note V2` は主要技術内容をかなり保持しているが、新Protocolの正本へ昇格するには以下を追加・再照合する必要がある。

- pp.1-8: speaker / team / acknowledgements / production scenario context
- pp.9-20: Painter's Algorithm / weighted blending equations / MRT render & resolve setup / transmittance-integral derivation
- comparison sequence: image-only / visual-first差分を文章へ落としたfactの再照合
- pp.123-126: references / Q&A context / Bonus transition
- page-level traceability metadata

## Rules for old artifacts

- Existing published Markdown does not equal Source-faithful completion.
- Old Evidence can be reused only after Primary Source comparison.
- Existing Figure can be reused only if it does not replace missing Source information and visual facts are still correct.
- Existing Catalog entries remain during migration to avoid destructive churn; migration status is tracked separately.
- Replacement is committed only after all 8 gates close.
- If source access / extraction is insufficient, mark `BLOCKED`; never fill missing material from general knowledge.

## Git workflow

- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.

## Next action

**Legacy #001 — AVBOIT の TXT / VIS / NOTE を続行する。**

既存MarkdownをSource-faithful canonical outputへ昇格するため、まず pp.1-20 の欠落情報・数式・MRT setupを追加し、その後visual comparison群をSource画像と再照合してNOTEを完成させる。QA通過後にCATを同期し、`DONE_SOURCE_FAITHFUL`へ変更する。
