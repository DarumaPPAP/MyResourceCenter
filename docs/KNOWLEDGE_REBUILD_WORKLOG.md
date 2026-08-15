# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **2 / 82**  
> Pending: **80 / 82**  
> Current processing point: **Legacy #003 — Ray Tracing the World of Assassin’s Creed Shadows**

## Reset policy

再構築を最初からやり直すため、2026-08-15の今回のSource-faithful rebuildで完成した以下2件だけを保持する。

1. Legacy #001 — Adaptive Voxel-Based Order Independent Transparency（AVBOIT）
2. Legacy #002 — モバイル向け Seamless Rendering / Adaptive NanoMesh

それ以前に生成されていたKnowledge Note / Evidence / reconstructed figureは削除し、Primary Sourceから順番に再構築する。

削除対象はderived outputのみ。Primary Source inventory、Backlog、Protocol、Catalog schema、toolingは保持する。

## Retained #001 — AVBOIT

- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 136 pages
- Canonical Markdown: `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`
- Evidence: `sources/evidence/DOC-6CE36A9C2BA7/`
- Preservation Map: `reports/source-faithful/legacy-001-avboit-preservation-map.md`
- QA: `reports/source-faithful/legacy-001-avboit-qa.md`
- Gates: **8 / 8 CLOSED**

## Retained #002 — Adaptive NanoMesh

- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 36 pages
- Canonical Markdown: `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`
- Evidence: `sources/evidence/DOC-3E892BA01B45/`
- Preservation Map: `reports/source-faithful/legacy-002-nanomesh-preservation-map.md`
- QA: `reports/source-faithful/legacy-002-nanomesh-qa.md`
- Gates: **8 / 8 CLOSED**

## Current repository state after reset

`sources/markdown/` contains only the two retained canonical Markdown files plus their supporting images.

`sources/evidence/` contains only the two retained Evidence workspaces plus `README.md`.

Old CEDEC #007 reference implementation is no longer counted as complete and its derived Markdown/Evidence was removed. CEDEC 2026 therefore returns to **0 / 54 complete**.

## Progress

- Total documents: **82**
- Completed: **2**
- Pending: **80**
- Closed Gate Units: **16 / 656**
- Legacy: **2 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | ACTIVE | 2/3 | #003 AC Shadows |
| L02-L10 | Legacy | 004-028 | TODO | 0 | after L01 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #003

**Ray Tracing the World of Assassin’s Creed Shadows**

- Original: `Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf`
- Google Drive ID: `1UvRLS-vA9eTU_EQ2n7rVMd5JfrrGZ9QL`
- Next gate: **SRC**

次回はPrimary Source取得 → 全page review → Preservation Mapから開始する。

## Completion gates

`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT`

1 documentにつき8 Gate。すべて閉じるまで`DONE_SOURCE_FAITHFUL`にしない。

## Git workflow

- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.
