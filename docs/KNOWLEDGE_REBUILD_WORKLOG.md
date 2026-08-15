# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **4 / 82**  
> Pending: **78 / 82**  
> Current processing point: **Legacy #005 — Neural Light Grid — ProductionでMLから実用的なLightingを引き出すまで**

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
- Source Units: 141 pages
- Canonical Markdown: `sources/markdown/Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md`
- Evidence: `sources/evidence/DOC-C29B55EBE666/`
- Catalog Resource: `RES-20260815-003`
- Gates: **8 / 8 CLOSED**

### Legacy #004 — Caldera — Call of Duty: Warzone OpenUSD データセット

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_2024_Caldera_Atvi_new_template.pptx`
- Google Drive ID: `1jiChGgro-bgeh398mF5V-vRUIheKanZP`
- Source Units: **14 slides**
- Visual review: **14 / 14**
- Speaker Notes: **reviewed**
- Canonical Markdown: `sources/markdown/Advances_2024_Caldera_Atvi_new_template.md`
- Evidence: `sources/evidence/DOC-FC9E8FACCF59/`
- Preservation Map: `reports/source-faithful/legacy-004-caldera-preservation-map.md`
- QA: `reports/source-faithful/legacy-004-caldera-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/caldera__statistics_reconstructed_ja.svg`
  - `sources/markdown/images/caldera__conversion_reconstructed_ja.svg`
  - `sources/markdown/images/caldera__player_data_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-004`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #004 preservation totals

- normalized: **6**
- merged-with-adjacent: **3**
- visual-preserved: **4**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **14 / 14**

## Legacy #004 fidelity notes

- Dataset statistics preserved: **580 GB raw game assets / 1.3 M objects / 5 Billion triangles / 46 K images / 683 K instances / 13 K Cg Materials / 43 K Materials / 4 Km × 4 Km terrain**.
- Map composition preserved: **772,722 individual files**.
- Source-authored timing discrepancy preserved without reconciliation:
  - slide body: **2 min / streaming cell, 3 h / entire level**
  - Speaker Notes: **roughly 3 min / cell, about 6 h / all geometric data**
- Speaker Notes-only player dataset value retained: **4 million player frames**.
- Appendix USD references / payloads / variants / PointInstancer / metadata / camera context retained.

## Progress

- Total documents: **82**
- Completed: **4**
- Pending: **78**
- Closed Gate Units: **32 / 656**
- Legacy: **4 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | ACTIVE | 1/3 | #005 Neural Light Grid |
| L03-L10 | Legacy | 007-028 | TODO | 0 | after L02 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #005

**Neural Light Grid — ProductionでMLから実用的なLightingを引き出すまで**

- Original: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- Google Drive ID: `1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`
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
