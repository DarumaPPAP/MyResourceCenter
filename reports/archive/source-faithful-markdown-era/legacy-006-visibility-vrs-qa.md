# Legacy #006 — Variable Rate Shading with Visibility Buffer Rendering — Source-faithful QA

Source slides: **185**  
Accounted slides: **185**  
Speaker Notes: **185 / 185 reviewed**  
Visual review: **185 / 185**  
Primary source: Google Drive PPTX `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`

## Gates

- SRC: **CLOSED** — original 36,419,431-byte PPTX acquired; 185 slides + 185 Speaker Notes extracted.
- MAP: **CLOSED** — 185/185 source units assigned exactly one preservation state.
- TXT: **CLOSED** — text, Notes, references, numeric tables, algorithms, code semantics, conditions, caveats and discrepancies retained.
- VIS: **CLOSED** — all 185 slides rendered and visually inspected.
- NOTE: **CLOSED** — canonical Markdown rebuilt from the Primary Source in source order.
- REP: **CLOSED** — five reconstructed diagrams are additive; source facts remain in prose/tables.
- QA: **CLOSED** — boundaries, high-risk numeric claims, test conditions, discrepancies and prototype status cross-checked.
- CAT: **CLOSED** — `RES-20260816-006` verified in AIResourceDatabase Resources, KnowledgePortal SourceData and KnowledgePortal Catalog.

## Preservation totals

- normalized: **27**
- merged-with-adjacent: **51**
- visual-preserved: **106**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **185 / 185**

## High-risk source facts checked

- Quad mental model: large ~**1x**, ~10-pixel ~**2x**, 1-pixel **4x** regular cost.
- Thin-diagonal example: slide body **3.1x**, Speaker Notes **3.2x**; both retained.
- Hardware 2×2 VRS: large **0.25x**, ~10-pixel **1x**, 1-pixel **4x**.
- Primitive-ID measurements retained for NVIDIA / AMD RDNA1 / Intel Gen12; Leading Vertex is source-selected unified baseline.
- Leading clusters **64 tris / 64 verts**; **6-bit** local indices; 32-bit source **5.5 B/tri**, 16-bit **3.5 B/tri**.
- Reconstruction: radius **4 pixels**, **24 pixels at a time**, four directions in **one U32**, about **100 μs / GeForce 3070 / 1080p**.
- Synthetic big tris totals: Forward 2.19 / Deferred 2.41 / VBuffer 2.95 ms.
- Synthetic 1-pixel totals: Forward 10.55 / Deferred 7.01 / VBuffer 4.72 ms.
- Tiny + 2×2 VRS: Forward 10.55 / Deferred 7.43 / VBuffer 3.72 ms.
- GeForce 3070 / 1080p / DX12: Forward **2.47**, Deferred **1.94**, VBuffer 1x **1.67**, 2x **1.44**, 4x **1.35**, variable **1.47 ms**.
- 1x lighting discrepancy: slide 148 **0.84 ms**, slide 153 **0.70 ms** adjusted because NSIGHT showed a gap.
- Fully-variable TAA/light-change ghosting caveat retained.
- OIT is explicitly a **prototype/experiment**; hash 8-bit count / 16-bit hash / 8-bit overflow; max valid layers **255**.
- OIT condition **0.25× camera-screen resolution**; Forward **1.91 ms**, OIT **2.00 ms**.

## Boundary / visual checks

- Slides 1–13: speaker/context, perceptual edge motivation, VBuffer/VRS references retained.
- Slides 14–37: helper-lane / Hardware-VRS progression retained.
- Slides 38–112: VBuffer, Primitive ID, Leading Vertex, Mesh Pool and analytic derivatives retained.
- Slide 106 embedded code image visually inspected; visible `BarycentricDeriv` structure/semantics retained, clipped signature text not invented.
- Slides 113–158: reconstruction, TAA caveats, all performance tables and conditional conclusion retained.
- Slides 159–178: complete Sparse OIT prototype progression retained in same document.
- Slides 179–184: acknowledgements, references and contact retained.
- Slide 185: only omitted unit; Q&A title only with no unique technical fact.

## Catalog verification

- AIResourceDatabase Resources: `RES-20260816-006` read-back verified.
- KnowledgePortal SourceData: `RES-20260816-006` read-back verified.
- KnowledgePortal Catalog: `RES-20260816-006` read-back verified at row 3478.
