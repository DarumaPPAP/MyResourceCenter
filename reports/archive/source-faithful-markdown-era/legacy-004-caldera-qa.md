# Legacy #004 — Caldera Source-faithful QA

Source slides: **14**  
Accounted slides: **14**  
Speaker Notes: reviewed  
Primary source: Google Drive PPTX `1jiChGgro-bgeh398mF5V-vRUIheKanZP`

## Gates

- SRC: **CLOSED** — Primary PPTX acquired from Google Drive and all 14 slides inspected.
- MAP: **CLOSED** — 14/14 slides assigned exactly one preservation state.
- TXT: **CLOSED** — Slide text, URLs, numbers, Notes, Appendix code semantics and authored discrepancies retained.
- VIS: **CLOSED** — all slides visually reviewed; statistics, conversion and player-data figures reconstructed; Appendix screenshot semantics retained.
- NOTE: **CLOSED** — canonical Markdown rebuilt in source presentation order from PPTX + Speaker Notes.
- REP: **CLOSED** — reconstructed figures are additive and do not replace source-specific prose/numbers.
- QA: **CLOSED** — boundary slides, statistics, Notes-only facts, URLs and timing discrepancy checked.
- CAT: **CLOSED** — AIResourceDatabase and KnowledgePortal synchronized and read back as `RES-20260816-004`.

## Preservation totals

- normalized: **6**
- merged-with-adjacent: **3**
- visual-preserved: **4**
- omitted-with-reason: **1**
- unreadable: **0**

## Verified high-risk source facts

- Raw Game Assets: **580 GB**.
- Objects: **1.3 M**.
- Triangles: **5 Billion**.
- Images: **46 K**.
- Instances: **683 K**.
- Cg Materials: **13 K**.
- Materials: **43 K**.
- Terrain Size: **4 Km × 4 Km**.
- World partition: primary grid **8 × 8 cells**.
- Map composition: **772,722 individual files**.
- Speaker Notes: one cell is about **500 MB**, roughly **15 sec** to load; loading the whole map is in the **order of one hour**.
- Slide-body conversion timing: **2 min / streaming cell**, **3 h / entire level**.
- Speaker-Notes conversion timing: **roughly 3 min / cell**, **about 6 h / all geometric data**.
- No attempt was made to reconcile the conflicting conversion timings.
- Player dataset: **4 million player frames** in Speaker Notes.
- Player fields include world position/cadence, gaze direction, death flags, danger zones, weapon use and target position.
- Caldera dataset contains geometry/colors/lights; Speaker Notes say **sound and game logic are not included**.

## Boundary / omission check

- Slide 1 title/speaker/context retained.
- Slide 14 Appendix content retained, including reference/payload/camera explanation and code screenshot semantics.
- Slide 12 is the only omitted source unit; its sole project URL is duplicated and retained on other slides.

## Catalog verification

- Resource ID: `RES-20260816-004`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal SourceData: **Synced / read-back verified**
- KnowledgePortal Catalog: **Synced**

All eight completion gates are closed. The document may be marked `DONE_SOURCE_FAITHFUL`.
