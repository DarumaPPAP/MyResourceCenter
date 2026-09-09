# Legacy #011 — Physically Based and Unified Volumetric Rendering in Frostbite — Source-faithful QA

Primary source: Google Drive PDF `1E2HT57uLj3v6Fghj2_4odWqII3uIOJWB`  
Original size: **6,934,939 bytes**  
Source pages: **57**  
Accounted pages: **57 / 57**  
Visual review: **57 / 57**  
Speaker Notes: **not separately present in source PDF**  
Document ID: `DOC-FD9778E67484`

## Gates

- SRC: **CLOSED** — raw Drive PDF acquired and inspected.
- MAP: **CLOSED** — 57/57 pages assigned exactly one Preservation state.
- TXT: **CLOSED** — equations, formats, algorithms, measurements, caveats, references and Bonus material retained.
- VIS: **CLOSED** — all 57 pages rendered and visually inspected; visual-only comparisons are explicitly represented.
- NOTE: **CLOSED** — no independent Speaker Notes stream exists in this PDF; source-order narrative retained without importing external notes.
- REP: **CLOSED** — four additive reconstructed SVGs summarize Source diagrams/tables without replacing textual facts.
- QA: **CLOSED** — high-risk numeric values and conditional claims cross-checked against rendered pages and extracted text.
- CAT: **CLOSED** — existing Resource ID `RES-20260716-009` updated and read-back verified in AIResourceDatabase row 36 / KnowledgePortal SourceData row 36 / Catalog row 3483.

## Preservation totals

- normalized: **20**
- merged-with-adjacent: **3**
- visual-preserved: **33**
- omitted-with-reason: **1**
- unreadable: **0**

## High-risk source facts checked

- Default volume configuration: **8×8 tiles / 64 depth slices**; Frostbite light tiles are **16×16**.
- V-Buffer PM properties use **RGBA16F ×2**; scattering/transmittance output is **RGBA16F**.
- Artist material parameters: absorption `σ_a`, scattering `σ_s`, phase `g`, emissive `σ_e`, extinction `σ_t=σ_s+σ_a`, albedo `ρ=σ_s/σ_t`.
- Per-froxel scattering uses **1 sample per froxel** and integrates indirect + sun + local lights.
- Temporal solution: Halton jitter, synchronized material/scattering jitter, history reprojection, **5% current blend**, EMA, out-of-frustum history skip.
- Source retains temporal trail issues for animated materials and moving lights.
- Final PM integration corrects the explicitly marked **Wrong** single transmittance sample using analytic integration over froxel depth.
- PS4 / 900p / 64 slices performance: 8×8 total **2.95 ms**, 16×16 total **0.83 ms**.
- 8×8 scattering breakdown: local **1.1 ms**, sun **+0.5 ms**, temporal **+0.4 ms**.
- Volumetric shadow: **3-level frustum-oriented clip-map**, transmittance in 3D textures.
- PS4 shadow timings: spot **0.04 ms**, point **0.14 ms** for `32^3` VSM ray march; 1k particle voxelization **0.03 / 0.25 ms** default/high quality.
- Particle intermediate extinction: **1.0f → 2048u**, `InterlockedAdd`, UINT → Float16 conversion.
- Bonus normalization is retained as extinction-conservative; moving-light flicker under high extinction remains a limitation.

## Boundary checks

- All performance values remain tied to Source hardware/resolution/scene conditions.
- Source-era production/future statements are not generalized to current Frostbite.
- External public pages were used only to corroborate title/session identity; no external Speaker Notes were imported into canonical content.
- Page 49 is the only omitted source unit: Bonus section divider only. Bonus technical pages 50–57 are retained.

## Catalog verification

- AIResourceDatabase Resources: `RES-20260716-009` — **row 36 read-back verified**.
- KnowledgePortal SourceData: `RES-20260716-009` — **row 36 read-back verified**.
- KnowledgePortal Catalog: `RES-20260716-009` — **row 3483 read-back verified**.
