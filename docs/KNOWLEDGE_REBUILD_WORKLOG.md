# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **5 / 82**  
> Pending: **77 / 82**  
> Current processing point: **Legacy #006 — Variable Rate Shading with Visibility Buffer Rendering**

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

### Legacy #005 — Neural Light Grid

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- Google Drive ID: `1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`
- Source Units: **97 slides**
- Visual review: **97 / 97**
- Speaker Notes: **97 / 97 reviewed**
- Canonical Markdown: `sources/markdown/Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.md`
- Evidence: `sources/evidence/DOC-39C21B4FE243/`
- Preservation Map: `reports/source-faithful/legacy-005-neural-light-grid-preservation-map.md`
- QA: `reports/source-faithful/legacy-005-neural-light-grid-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/neural_lightgrid__pivot_reconstructed_ja.svg`
  - `sources/markdown/images/neural_lightgrid__weighting_reconstructed_ja.svg`
  - `sources/markdown/images/neural_lightgrid__performance_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-005`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal SourceData: **Synced / read-back verified**
- KnowledgePortal Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #005 preservation totals

- normalized: **30**
- merged-with-adjacent: **7**
- visual-preserved: **59**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **97 / 97**

## Legacy #005 fidelity notes

- Failed approaches are retained instead of collapsing the document into the shipping solution: radiance-MLP / virtualized volume, GQN-inspired latent representation, and Ideas 3-N.
- Key shipping formulation preserved: probe values remain explicit while spatial weighting functions are optimized/generated and compressed.
- Weight support preserved: **8192 support points / 32 neighbors / 262,144 links / 8-wide 3-level BVH / 16 rays per leaf**.
- Runtime weighting network preserved: **3→8→8→1 / LeakyReLU / 113 coefficients**.
- Generator network preserved: **PCA 512 input / 6-layer 512-wide MLP / 113 coefficient output / ~4 TB training data / ~18 h offline training**.
- Production-like resampled runtime preserved: **0.22 ms PS4 Pro / 0.08 ms PS5 / 0.06 ms RTX 3090**.
- Product Field alternative and its non-adoption are retained; the source continues with the MLP representation because the shipping resample-path saving is too small to justify migration.

## Progress

- Total documents: **82**
- Completed: **5**
- Pending: **77**
- Closed Gate Units: **40 / 656**
- Legacy: **5 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | ACTIVE | 2/3 | #006 Visibility VRS |
| L03-L10 | Legacy | 007-028 | TODO | 0 | after L02 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #006

**Variable Rate Shading with Visibility Buffer Rendering**

- Original: `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- Google Drive ID: `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`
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
