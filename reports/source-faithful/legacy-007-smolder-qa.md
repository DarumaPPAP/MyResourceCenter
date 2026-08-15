# Legacy #007 — Smolder — Source-faithful QA

Source slides: **107**  
Accounted slides: **107**  
Speaker Notes: **107 / 107 reviewed**  
Visual review: **107 / 107**  
Primary source: Google Drive PPTX `14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe`  
Original size: **271,391,736 bytes**  
Document ID: `DOC-B169DDB37E0D`

## Gates

- SRC: **CLOSED** — original 271,391,736-byte Drive PPTX materialized without conversion; 107 slides + 107 Speaker Notes extracted.
- MAP: **CLOSED** — 107/107 source units assigned exactly one preservation state.
- TXT: **CLOSED** — body text, Notes, references, requirements, rejected approaches, formats, algorithms, timings, platform constraints and future-work boundaries retained.
- VIS: **CLOSED** — all 107 primary-source slides rendered and visually inspected.
- NOTE: **CLOSED** — canonical Markdown rebuilt in source teaching/production order.
- REP: **CLOSED** — seven reconstructed diagrams summarize source visuals additively; corresponding facts remain in prose/tables.
- QA: **CLOSED** — high-risk numeric values, format limits, platform conditions, implementation-vs-future boundaries and performance-table conditions cross-checked.
- CAT: **CLOSED** — `RES-20260816-007` read-back verified in AIResourceDatabase Resources, KnowledgePortal SourceData and KnowledgePortal Catalog.

## Preservation totals

- normalized: **28**
- merged-with-adjacent: **6**
- visual-preserved: **72**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **107 / 107**

## High-risk source facts checked

- Sun: 3 CSM cascades / 25 m, scrolling static cascade / 200 m, global shadow map up to 4 km × 4 km.
- Heavy local-light condition: **150–200** lights; source debug example up to **60 lights/tile**.
- DDGI: 3 cascades, **64×64×16 probes**, **8×8** octahedral textures, **0.6 / 1.2 / 2.4 m+** spacing.
- MBOIT: 6 moments + 0th moment, **32-bit each / 224 bits per pixel**; rejected 16-bit representation remains rejected.
- Attempt 1 Volumetric Particles remains a failed path; software rasterization, mip flattening and its problems are retained.
- Early prototype: 3050 Ti laptop **20–30 μs/shadow texture, 0.7 ms @1080p**; 7900 XTX **10 μs/shadow texture, 90 μs @1080p**.
- Moment shadows: **80 bits/texel**, 0th + 4 power moments, 16 bits/moment, 64×64–1024×1024.
- NanoVDB integration (~half a day) and rejection due runtime register/performance cost retained.
- Custom format: logical **4×4×4** bricks, 16-bit indirection, `0xFFFF` empty, **65,535 bricks/frame**; Notes warn artists reached the limit.
- Density: **4 bits/voxel shipping**, 2-bit experiment rejected; stored border is **5×5×5** for filtering.
- Overlap: 8×8 / 8×4 groups, up to 4 volumes/wave, 2 segments/volume, packed masks/depths and wave sorting.
- OIT/fog: resolving OIT transmittance every Smolder step caused about **20% higher sample cost**.
- GI Wave64/Wave32 cooperative layouts retained without generalizing hardware conclusions.
- Typical relevant volumetric shadow lights after culling: about **10–20**.
- Sampling cost attribution: **80–85% lighting** in cited heavy cases.
- Adaptive Sampling Groups: full/half/quarter lighting rate; heavy smoke case up to **~50% savings**.
- Half-resolution resource mip: **~80–85% memory reduction**; low-end PC includes **6 GB VRAM minimum spec**.
- Slides 101–103 retain PS5-equivalent-settings condition and exclude async-shadow cost.
- Series S / Steam Deck / GTX 1660 / RX 5700 are shipping results; Notes do not claim Switch 2 had shipped at talk time.
- Slide 105 future-work list includes real-time fluid simulation and **full OIT/fog integration**; current pragmatic integration is not promoted to a complete unified solution.

## Boundary / visual checks

- Slides 1–20: workflow goal, raymarch fundamentals and all requirement groups retained.
- Slides 21–33: froxel/MBOIT baseline and complete failed Attempt 1 retained.
- Slides 34–49: early Smolder prototype, Glacier integration, moment shadows, smoke-gadget scope/timeline retained.
- Slides 50–62: OpenVDB/NanoVDB evaluation and custom runtime-format diagrams retained.
- Slides 63–72: artist adoption and overlapping-volume/segment progression retained.
- Slides 73–79: ideal OIT/fog model, explicit rejection of full rebuild and actual shipping-oriented pipeline retained.
- Slides 80–86: GI, clustered lighting, shadow culling/async and TAA/upscaler observations retained.
- Slides 87–96: performance diagnosis, rejected low-res path, adaptive sampling and resource mips retained.
- Slides 97–103: shipping visuals and all three performance tables retained.
- Slides 104–106: achieved goals, missing/future list and acknowledgements retained.
- Slide 107: only omitted unit; Thank You/Q&A title only.

## Catalog verification

- AIResourceDatabase Resources: `RES-20260816-007` read-back verified at row 90.
- KnowledgePortal SourceData: `RES-20260816-007` read-back verified at row 90.
- KnowledgePortal Catalog: `RES-20260816-007` read-back verified at row 3479.
