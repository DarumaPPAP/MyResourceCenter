# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **6 / 82**  
> Pending: **76 / 82**  
> Current processing point: **Legacy #007 — Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light***

## Reset policy

2026-08-15のclean rebuild以降にSource-faithful基準で完成した成果物だけを正本として積み上げる。Primary Source inventory、Backlog、Protocol、Catalog schema、toolingは保持する。

## Completed

### Legacy #001 — AVBOIT
- `DONE_SOURCE_FAITHFUL` / 136 pages / Gates **8/8 CLOSED**
- `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`

### Legacy #002 — Adaptive NanoMesh
- `DONE_SOURCE_FAITHFUL` / 36 pages / Gates **8/8 CLOSED**
- `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`

### Legacy #003 — Ray Tracing the World of Assassin’s Creed Shadows
- `DONE_SOURCE_FAITHFUL` / 141 pages / Gates **8/8 CLOSED**
- Catalog `RES-20260815-003`

### Legacy #004 — Caldera OpenUSD Dataset
- `DONE_SOURCE_FAITHFUL` / 14 slides / Visual **14/14** / Notes reviewed / Gates **8/8 CLOSED**
- Catalog `RES-20260816-004`

### Legacy #005 — Neural Light Grid
- `DONE_SOURCE_FAITHFUL` / 97 slides / Visual **97/97** / Notes **97/97** / Gates **8/8 CLOSED**
- Catalog `RES-20260816-005`

### Legacy #006 — Variable Rate Shading with Visibility Buffer Rendering
- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- Google Drive ID: `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`
- Document ID: `DOC-5298706AD10C`
- Source Units: **185 slides**
- Visual review: **185 / 185**
- Speaker Notes: **185 / 185 reviewed**
- Canonical Markdown: `sources/markdown/Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.md`
- Evidence: `sources/evidence/DOC-5298706AD10C/`
- Preservation Map: `reports/source-faithful/legacy-006-visibility-vrs-preservation-map.md`
- QA: `reports/source-faithful/legacy-006-visibility-vrs-qa.md`
- Reconstructed visuals: pipeline / quad utilization / leading vertex / performance / sparse OIT
- Catalog Resource: `RES-20260816-006`
- AIResourceDatabase / KnowledgePortal SourceData / KnowledgePortal Catalog: **Synced + read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #006 preservation totals

- normalized: **27**
- merged-with-adjacent: **51**
- visual-preserved: **106**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **185 / 185**

## Legacy #006 fidelity notes

- Quad-utilization source mental model retained: large ~1x / ~10-pixel ~2x / 1-pixel 4x.
- Source discrepancy retained: slide 26 = 3.1x, Speaker Notes = 3.2x.
- Leading Vertex algorithm, 64-tri/64-vert clusters, 6-bit local-index packing and MeshOptimizer integration retained.
- Analytic barycentric/attribute derivative path and `SampleGrad` requirement retained; source-clipped code text is not invented.
- GeForce 3070 / 1080p / DX12 totals retained: Forward 2.47 / Deferred 1.94 / VBuffer 1x 1.67 / 2x 1.44 / 4x 1.35 / variable 1.47 ms.
- Source discrepancy retained: 1x lighting 0.84 ms vs NSIGHT-adjusted 0.70 ms.
- Fully-variable TAA ghosting caveat and fixed-pattern reliability retained.
- Slides 159–178 Sparse OIT prototype retained in the same canonical document; fixed sample budget, hash packing, pass sequence and 2.00 ms source timing are preserved.
- Source conclusion remains conditional: VBuffer is not asserted as universally faster; min-spec measurement is required.

## Progress

- Total documents: **82**
- Completed: **6**
- Pending: **76**
- Closed Gate Units: **48 / 656**
- Legacy: **6 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | DONE | 3/3 | — |
| L03 | Legacy | 007-009 | ACTIVE | 0/3 | #007 Smolder |
| L04-L10 | Legacy | 010-028 | TODO | 0 | after L03 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #007

**Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light***

- Original: `AlexanderMueller_Smolder_Siggraph26.pptx`
- Google Drive ID: `14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe`
- Next gate: **SRC**

## Completion gates

`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT`

## Git workflow

- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.
