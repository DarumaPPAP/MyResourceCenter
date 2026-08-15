# Legacy #006 — Variable Rate Shading with Visibility Buffer Rendering — Source-faithful QA

Source slides: **185**  
Accounted slides: **185**  
Speaker Notes: **185 / 185 reviewed**  
Visual review: **185 / 185**  
Primary source: Google Drive PPTX `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`

## Gates

- SRC: **CLOSED** — original 36,419,431-byte PPTX acquired from Google Drive; 185-slide structure and 185 Speaker Notes units extracted.
- MAP: **CLOSED** — 185/185 slides assigned exactly one preservation state.
- TXT: **CLOSED** — slide text, Speaker Notes, references, numeric tables, algorithms, code semantics, hardware/test conditions, caveats and authored discrepancies retained.
- VIS: **CLOSED** — all 185 slides rendered and visually inspected; quad examples, pipeline diagrams, leading-vertex progression, derivative-code image, reconstruction diagrams, performance tables and OIT pipeline explicitly accounted.
- NOTE: **CLOSED** — canonical Markdown rebuilt from the Primary Source in source teaching order.
- REP: **CLOSED** — reconstructed figures are additive; source-specific prose/numbers/tables remain in Markdown.
- QA: **CLOSED** — boundaries, progressive reveals, high-risk numeric claims, test conditions, authored discrepancies, algorithm dimensions and OIT prototype status cross-checked.
- CAT: **PENDING** — close only after AIResourceDatabase + KnowledgePortal synchronization and read-back.

## Preservation totals

- normalized: **27**
- merged-with-adjacent: **51**
- visual-preserved: **106**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **185 / 185**

## High-risk source facts checked

- Quad utilization mental model: large triangles ~**1x**, ~10-pixel triangles ~**2x**, 1-pixel triangles **4x**.
- ~10-pixel examples: 1.2x / 1.9x / 2.1x and thin-diagonal slide-body **3.1x**; Speaker Notes say **3.2x** for the worst-case example. Both are retained.
- Hardware 2×2 VRS rough rates: large **0.25x**, ~10-pixel **1x**, 1-pixel **4x** PS invocations/pixel.
- Primitive-ID measurements: NVIDIA Leading 0.883 / SV 1.367 / Non-Indexed 1.750; AMD RDNA1 baseline 2.06 / Leading 2.16 / SV 3.78 / Non-Indexed 5.45; Intel Gen12 baseline 12.63 / Leading 12.83 / SV 12.87 / Non-Indexed 20.17.
- Leading-vertex clusters: **64 tris / 64 verts**; packed local indices **6 bits**; 32-bit source **5.5 B/tri** vs 12 B, 16-bit **3.5 B/tri** vs 6 B.
- Software rasterizer caveat: **64-bit atomics** not universally available.
- Reconstruction radius **4 pixels**, **24 pixels at a time**, four directions packed into **one U32**; edge/search about **100 μs on GeForce 3070 at 1080p**.
- Synthetic big-triangle totals: Forward 2.19 / Deferred 2.41 / VBuffer 2.95 ms.
- Synthetic 1-pixel totals: Forward 10.55 / Deferred 7.01 / VBuffer 4.72 ms.
- Tiny + 2×2 VRS totals: Forward 10.55 / Deferred 7.43 / VBuffer 3.72 ms.
- March-of-the-Monkeys: GeForce 3070 / 1080p / DX12; totals Forward **2.47**, Deferred **1.94**, VBuffer 1x **1.67**, 2x **1.44**, 4x **1.35**, variable **1.47 ms**.
- 1x lighting discrepancy retained: slide 148 **0.84 ms** vs slide 153 adjusted **0.70 ms** due NSIGHT gap.
- Fully-variable TAA/light-change ghosting caveat retained; source says fixed 1x/2x/4x patterns are reliable.
- OIT is explicitly a **prototype/experiment**, not a finished product.
- OIT hash: 8-bit count / 16-bit hash / 8-bit overflow; max valid layers **255**.
- OIT source condition: **0.25× camera screen resolution**; Forward **1.91 ms** vs OIT **2.00 ms**.

## Visual / code boundary checks

- Slides 5–11: geometry-edge vs texture-detail visual progression retained.
- Slides 18–37: quad/helper-lane and Hardware-VRS triangle-size dependence retained.
- Slides 39–53: Forward → Deferred → VBuffer pass split retained.
- Slides 61–97: leading-vertex diagrams, DFS rotation and packed-cluster table retained.
- Slide 106: embedded barycentric derivative code image visually reviewed. Visible `BarycentricDeriv` structure and algorithm semantics retained; source image has a function-signature portion clipped, so missing text is not invented.
- Slides 114–137: sparse sampling, edge masks, four-region search and TAA invalid handling retained.
- Slides 140–153: all displayed performance tables and conditions transcribed.
- Slides 159–178: OIT prototype progression, fixed-budget sparsity, hash, pass sequence and performance retained.
- Slides 181–183: source reference groups retained.
- Slide 184: contact retained.
- Slide 185: only omitted unit; Q&A title only.

## Catalog closure condition

CAT may be changed to `CLOSED` only after AIResourceDatabase Resources, KnowledgePortal SourceData, and KnowledgePortal Catalog contain the same Resource ID and read-back confirms the rows.
