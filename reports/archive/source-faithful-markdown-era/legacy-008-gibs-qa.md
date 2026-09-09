# Legacy #008 — Shipping Dynamic GI / Frostbite GIBS — Source-faithful QA

Source pages: **67**  
Logical slides: **48**  
Accounted pages: **67 / 67**  
Speaker Notes: **reviewed across all source pages**  
Visual review: **67 / 67**  
Primary source: Google Drive PDF `1Tox5QnuDzWDQ1Q_PVVeZSEbTv-satADk`

## Gates

- SRC: **CLOSED** — original 7,302,336-byte PDF acquired; 67 pages / 48 logical slides identified.
- MAP: **CLOSED** — 67/67 pages assigned exactly one preservation state.
- TXT: **CLOSED** — narration, numeric budgets, algorithms, rejected experiments, conditions and references retained.
- VIS: **CLOSED** — all 67 pages rendered and visually reviewed; tables/graphs and comparison sequences checked.
- NOTE: **CLOSED** — canonical Markdown rebuilt in logical slide / teaching order while merging note-continuation pages.
- REP: **CLOSED** — three source-reconstructed figures are additive; source facts remain in prose/tables.
- QA: **CLOSED** — production boundaries, ray/memory budgets, performance tables and rejected approaches cross-checked.
- CAT: **CLOSED** — `RES-20260816-008` read-back verified in AIResourceDatabase Resources row 91, KnowledgePortal SourceData row 91, and KnowledgePortal Catalog row 3480.

## Preservation totals

- normalized: **10**
- merged-with-adjacent: **19**
- visual-preserved: **37**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **67 / 67**

## High-risk source facts checked

- 2021 GIBS reference point: **6–7 ms average**, shipping constraint motivated later optimization.
- College Football 25: **130+ stadiums**, GIBS for all indirect diffuse lighting.
- Probe maximum target: **100k probes / 100 MB / ~1 KB per probe**.
- Probe allocation: depth **14×14×4 = 784 B**, irradiance **6×6×4 = 144 B**, misc/filter **96 B**.
- Probe ray budget: **100k rays**, minimum **16 rays/update**, therefore about **6k probes/frame**.
- Offline BLAS improves static-geometry traversal about **15%**; selective rebraiding adds about **5%**.
- Primary rays: source contrasts **1000 m** against **20 m cutoff + Probe fallback**; fallback is explicitly biased.
- Skate baseline condition: **XBSX / 1440p / no upscaling / 200k rays / ~100k surfels / ~25k probes**.
- Baseline table: Misc 0.42 / Apply 0.56 / Probes 0.67 / Surfels 1.64 / Total **3.20 ms**.
- Cumulative optimization: 3.18 → 2.93 → 2.83 → 2.62 → **2.50 ms**.
- Final scope table: Probe 0.67→0.44, Surfel 1.64→0.98; Notes state ~34% and ~60% tracing reductions respectively.
- CFB gameplay: 30 Hz fully dynamic/preload phase vs 60 Hz **frozen irradiance updates**, apply-only path under a **2 ms** budget.
- Summary budgets remain distinct: lowest-spec **under 100 MB + 100k rays/frame**; XBSX performance run allows max **200k rays/frame**; XBSS total GIBS including RT resources **<500 MB**.

## Boundary checks

- `What did not work out` remains rejected/changed behavior: old ray binning win, 1-ray/probe double-buffer atlas, stochastic/ReSTIR surfel apply.
- Alpha-tested geometry omission and simplified diffuse albedo are ray-scene simplifications, not claims of raster equivalence.
- 2021 PS5 timing and 2024 Skate XBSX timing are not normalized into a platform-to-platform speedup claim.
- Questions page is the only omitted unit; References page is retained.

## Catalog verification

- AIResourceDatabase Resources: `RES-20260816-008` read-back verified at row **91**.
- KnowledgePortal SourceData: `RES-20260816-008` read-back verified at row **91**.
- KnowledgePortal Catalog: `RES-20260816-008` read-back verified at row **3480**.
