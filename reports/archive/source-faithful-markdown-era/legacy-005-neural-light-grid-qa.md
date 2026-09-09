# Legacy #005 — Neural Light Grid Source-faithful QA

Source slides: **97**  
Accounted slides: **97**  
Speaker Notes: **97 / 97 reviewed**  
Visual review: **97 / 97**  
Primary source: Google Drive PPTX `1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`

## Gates

- SRC: **CLOSED** — original 155,098,920-byte PPTX reacquired from Google Drive; 97-slide structure and 97 Speaker Notes units extracted.
- MAP: **CLOSED** — 97/97 slides assigned exactly one preservation state.
- TXT: **CLOSED** — slide text, Speaker Notes, equations, numbers, hardware conditions, failed alternatives and caveats retained in source teaching order.
- VIS: **CLOSED** — all 97 slides rendered and visually inspected; result comparisons, architecture diagrams, formula, timing/memory tables and Product Field visuals explicitly represented.
- NOTE: **CLOSED** — canonical Markdown rebuilt from the Primary Source, not the previous partial extraction.
- REP: **CLOSED** — three source-reconstructed SVGs are additive; full source facts remain in prose/tables/equations.
- QA: **CLOSED** — boundary slides, high-risk numeric claims, failed approaches, MLP/hypernetwork dimensions, tables and conclusions cross-checked.
- CAT: **CLOSED** — AIResourceDatabase and KnowledgePortal SourceData/Catalog synchronized and read-back verified as `RES-20260816-005`.

## Preservation totals

- normalized: **30**
- merged-with-adjacent: **7**
- visual-preserved: **59**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **97 / 97**

## High-risk facts checked

- Call of Duty target context: **60 Hz**, wide hardware range from mobile to high-end PC.
- Idea 1: roughly **1-inch** bake density; **4×4×4 texel** virtualized pages; **128 bricks/frame ≈ 1 ms on PS4**.
- Idea 1 offline cost: **1–2 h** bake on 32-core i9; **≈16 h** training on Titan RTX; around **500 voxels × 2 min/voxel**; normal test-scene bake about **20 s** in Speaker Notes.
- Idea 2: **6-layer / 512-wide** decoder ≈ **3 ms per 4×4×4 brick** on PS4; 128 bricks **>300 ms**; 768/1024-wide variant around **10 ms/brick** and still insufficient quality.
- Formalization preserved: `argmin_{Lp,Φp} ∫_S L(L(x),Lhat(x))`, with `Lhat(x)=Σ Φp(x)Lp`.
- Weight support: **8192 points**, **32 neighbors**, **262,144 connections**, **8-wide BVH**, **3 levels**, **16 rays/leaf**.
- Probe lighting: directly bake **256 / 8192** support points; k-means selection; visibility propagation.
- Runtime weight MLP: **3→8→8→1**, LeakyReLU, **113 coefficients**.
- Tiny-network training: custom Adam/backprop; source Notes report CPU PyTorch around **100× slower** in tests and GPU PyTorch only **≈15% faster** than custom CPU on AMD 5995WX + RTX 3090.
- Hierarchy: factor-4 subdivision, **64 children max**, **3 levels max**, payloads **2³ / 3³ / 5³** probes.
- Generator network: **6-layer / 512-wide**, LeakyReLU + skip connections, PCA **512 coefficients** input, **113 coefficients** output.
- Generator training: about **4 TB** weighting functions, about **18 h** offline training.
- Generator bake throughput: source Notes roughly **60K probes/s** vs direct optimization **50–60 probes/s**.
- Runtime MLP 1080p totals: **5.10 ms PS4 Pro / 1.56 ms PS5 / 0.90 ms RTX 3090**.
- Resampled totals: **0.22 / 0.08 / 0.06 ms** respectively.
- Product Field totals: **2.25 / 0.79 / 0.49 ms** respectively for per-pixel path.
- Product Field resolution examples: **3³ / 5³ / 7³ / 9³**; source still ships/sticks to the MLP version because the use-case saving is minuscule.

## Visual boundary check

- Slides 1–13: title, speaker, Activision context and Call of Duty motivation retained.
- Slides 21–40: failed approaches remain fully represented; they were not compressed into only the shipping solution.
- Slide 47 formula was read from the rendered slide and transcribed semantically.
- Slides 68–78 result visuals were reviewed as comparisons; original copyrighted screenshots were not duplicated, but their comparison role and Notes-backed claims were retained.
- Slides 79–81 and 88 tables were transcribed numerically.
- Slides 93–95 conclusions retain the speaker's deliberately limited view of runtime/rendering ML.
- Slide 96 acknowledgements retained.
- Slide 97 is the only omission: Q&A title only, no unique technical content.

## Catalog verification

- Resource ID: `RES-20260816-005`
- AIResourceDatabase / Resources: **Synced / read-back verified**.
- KnowledgePortal / SourceData: **Synced / read-back verified**.
- KnowledgePortal / Catalog: **Synced / read-back verified**. Initial partial append was detected before closure and row 104 was explicitly repaired and verified.

All eight conversion gates are closed.
