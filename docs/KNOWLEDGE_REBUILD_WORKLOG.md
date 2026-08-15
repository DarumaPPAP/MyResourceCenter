# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **3 / 82**  
> Pending: **79 / 82**  
> Current processing point: **Legacy #004 — Caldera — Call of Duty: Warzone OpenUSD データセット**

## Reset policy

2026-08-15のclean rebuild以降にSource-faithful基準で完成した成果物だけを正本として積み上げる。Primary Source inventory、Backlog、Protocol、Catalog schema、toolingは保持する。

## Completed

### Legacy #001 — AVBOIT

- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 136 pages
- Canonical Markdown: `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`
- Evidence: `sources/evidence/DOC-6CE36A9C2BA7/`
- Gates: **8 / 8 CLOSED**

### Legacy #002 — Adaptive NanoMesh

- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 36 pages
- Canonical Markdown: `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`
- Evidence: `sources/evidence/DOC-3E892BA01B45/`
- Gates: **8 / 8 CLOSED**

### Legacy #003 — Ray Tracing the World of Assassin’s Creed Shadows

- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: **141 pages**
- Visual review: **141 / 141**
- Canonical Markdown: `sources/markdown/Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md`
- Evidence: `sources/evidence/DOC-C29B55EBE666/`
- Preservation Map: `reports/source-faithful/legacy-003-ac-shadows-preservation-map.md`
- QA: `reports/source-faithful/legacy-003-ac-shadows-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/ac_shadows__028_ja.svg`
  - `sources/markdown/images/ac_shadows__037_ja.svg`
  - `sources/markdown/images/ac_shadows__129_ja.svg`
- Catalog Resource: `RES-20260815-003`
- AIResourceDatabase: Synced
- KnowledgePortal: Synced
- Gates: **8 / 8 CLOSED**

## Legacy #003 preservation totals

- normalized: **110**
- merged-with-adjacent: **12**
- visual-preserved: **18**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **141 / 141**

## Progress

- Total documents: **82**
- Completed: **3**
- Pending: **79**
- Closed Gate Units: **24 / 656**
- Legacy: **3 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | ACTIVE | 0/3 | #004 Caldera |
| L03-L10 | Legacy | 007-028 | TODO | 0 | after L02 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #004

**Caldera — Call of Duty: Warzone OpenUSD データセット**

- Original: `Advances_2024_Caldera_Atvi_new_template.pptx`
- Google Drive ID: `1jiChGgro-bgeh398mF5V-vRUIheKanZP`
- Next gate: **SRC**

## Completion gates

`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT`

1 documentにつき8 Gate。すべて閉じるまで`DONE_SOURCE_FAITHFUL`にしない。

## Git workflow

- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.
