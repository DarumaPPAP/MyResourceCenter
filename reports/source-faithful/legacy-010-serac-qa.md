# Legacy #010 — Frostbite Serac Shader Authoring — Source-faithful QA

Source slides: **56**  
Accounted slides: **56**  
Visual review: **56 / 56**  
Speaker Notes: **56 / 56 checked; 51 contain substantive notes, 5 contain no substantive explanatory notes**  
Primary source: Google Drive PPTX `1bVURJft8uAdp6aCq9ueeHYAsyVfwkKwm`

## Gates

- SRC: **CLOSED** — original **80,261,554-byte** PPTX acquired and inspected; all 56 slides parsed from the Primary Source.
- MAP: **CLOSED** — every source slide assigned exactly one Preservation Map state.
- TXT: **CLOSED** — slide text, embedded HLSL/Serac examples, architecture terms, production status, limitations and Bonus usage-analysis material retained in source order.
- VIS: **CLOSED** — all 56 slides visually reviewed from the Primary Source. Direct LibreOffice PPTX→PDF export did not complete for this image-heavy deck, so visual inspection used direct OOXML shape/media extraction and layout reconstruction from the unmodified PPTX, plus focused inspection of key slides. No visual fact beyond source text, notes, or embedded source media was invented.
- NOTE: **CLOSED** — all 56 Speaker Notes streams checked; 51 contain substantive explanatory material and 5 title/section/contact-style slides contain no substantive explanatory notes.
- REP: **CLOSED** — three reconstructed diagrams are additive navigation aids; source facts remain independently preserved in prose/code/tables.
- QA: **CLOSED** — source order, terminology, numeric claims, architectural constraints, production boundaries and Bonus slides cross-checked against slide text, notes and visuals.
- CAT: **CLOSED** — `RES-20260816-010` read-back verified in AIResourceDatabase Resources, KnowledgePortal SourceData and KnowledgePortal Catalog.

## Preservation totals

- normalized: **24**
- merged-with-adjacent: **15**
- visual-preserved: **16**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **56 / 56**

## High-risk source facts checked

- Frostbite's shader-code scale is described as roughly **180,000 lines of HLSL** when Spire-style approaches were being evaluated.
- Serac development began in **early 2018**.
- Serac wraps/embeds HLSL rather than requiring a wholesale rewrite of the existing HLSL codebase.
- A shader is described through **components**, **techniques**, exported dependencies, a generated **DAG**, and partitioning into execution **domains**.
- Embedded HLSL is parsed through DXC's low-level **clang APIs** into an AST; the source does not present Serac as a new full replacement compiler for HLSL.
- Component replacement substitutes the generated reference type per shader permutation and retains the source constraint of **one implementation per interface per shader permutation**.
- Speaker Notes report **130+ components/interfaces overridden somewhere in the engine** and **30+ GI-related interfaces**; these counts are preserved as source-era Frostbite production observations.
- `extern` domains such as PerVertex / PerDispatch / PerView / PerInstance are used for data locality and type-safe HLSL/C++ binding generation.
- Automatic interpolation follows domain crossings in the DAG and can pack interpolators; the source explicitly notes the risk of accidentally creating too many interpolators.
- Node Graph integration is bidirectional: Serac functions can appear as graph nodes, and graphs can implement Serac interfaces through generated bridge components/functions.
- Battlefield 2042 is presented as shipping **limited Serac use**, notably terrain virtual-texture composition; the source does not claim all handwritten HLSL had been ported.
- Source limitations remain explicit: components are not ordinary stateful classes, fake-virtual self-calls do not dynamically redispatch to an override, generated HLSL can be verbose, and Serac is a **Frostbite-specific solution rather than a general solution**.
- Bonus usage analysis records extern references and inter-component function calls from ASTs; a previous fuller compiler-style approach was too slow, while the simpler analysis is stated to be sufficient in **99% of cases**.

## Visual / boundary checks

- Slides 4-10 were reviewed as visually led examples of Frostbite title diversity and the no-one-size-fits-all premise.
- Slides 13-16 preserve the old C++ generation / Spire / TFX transition and associated diagrams/code imagery.
- Slides 26, 28-29, 33 and 38 preserve DAG/domain, DXC AST, replacement and interpolation visuals.
- Slides 44-51 retain graph integration, production status, what went well/less well and future-work boundaries.
- Slides 54-56 retain Bonus culling / usage-analysis material rather than dropping it as appendix content.
- Slide 52 is the only omitted unit: Questions/contact only, with no unique technical content.
- Reconstructed diagrams:
  - `sources/markdown/images/serac__029_ja.svg`
  - `sources/markdown/images/serac__038_ja.svg`
  - `sources/markdown/images/serac__047_ja.svg`

## Catalog verification

- AIResourceDatabase Resources: `RES-20260816-010` read-back verified at **row 92**.
- KnowledgePortal SourceData: `RES-20260816-010` read-back verified at **row 92**.
- KnowledgePortal Catalog: `RES-20260816-010` read-back verified at **row 3482**.
