# Legacy #009 — 学園アイドルマスター Mobile Rendering Pipeline — Source-faithful QA

Source pages: **69**  
Accounted pages: **69**  
Visual review: **69 / 69**  
Speaker Notes: **not separately present in source PDF**  
Primary source: Google Drive PDF `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft`

## Gates

- SRC: **CLOSED** — original 7,555,985-byte PDF acquired and inspected; 69/69 pages rendered.
- MAP: **CLOSED** — every source page assigned exactly one Preservation Map state.
- TXT: **CLOSED** — body text, buffer formats/channels, code, numeric constraints, device-specific notes and Appendix retained.
- VIS: **CLOSED** — all 69 pages visually inspected; image-only comparisons and diagrams explicitly accounted.
- NOTE: **CLOSED** — canonical Markdown rebuilt in source teaching order; no separate Speaker Notes stream exists in the PDF.
- REP: **CLOSED** — three reconstructed diagrams are additive; source facts remain in prose/tables/code.
- QA: **CLOSED** — section boundaries, code snippets, buffer formats, numeric values and platform caveats cross-checked.
- CAT: **CLOSED** — `RES-20260726-001` verified in AIResourceDatabase Resources, KnowledgePortal SourceData and KnowledgePortal Catalog.

## Preservation totals

- normalized: **14**
- merged-with-adjacent: **10**
- visual-preserved: **44**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **69 / 69**

## High-risk source facts checked

- Release environment: **Unity 2022.3.21f1 / URP 14.0.10 / Android Vulkan / iOS Metal iOS GPU Family4**.
- Scale: one character **60k polygons**, scene **1M polygons**.
- Tile-based Deferred: mobile render-target aggregate **<=256bit**; SubPass switching is not assumed free.
- Pipeline split retained: opaque Deferred / transparent Forward+ / character Forward.
- DepthID: `R8G8B8A8_UNorm`, face normal + MaterialID/SSRMask.
- GBuffer 0/1 are Memoryless; GBuffer2 `R16G16B16A16_SFloat`; GBuffer3/4 `B10G11R11_UFloatPack32`.
- Additive-light ShadowMask is dithered and packed into **8bit**.
- Downscale Transparent is **1/4 resolution** for heavy particles/lens flare/volumetric light.
- TAA Source code keeps bit meanings `2:ExcludeTAA`, `4:NoJitter`.
- SSR actor exclusion trade-off retained: floor artifacts improve, actor SSR disappears and PlanarReflection covers actor reflection.
- Unity-light scene count **~280**, on-screen limit **32**, target overlap **~4**; Decal Light scene **~110**.
- iOS/Android/Pixel observations retained strictly as source-specific production issues, not current universal device facts.
- Appendix retained: Deferred actor path ran out of GBuffer, Forward+ was too expensive, then Forward + tighter light count was adopted.
- Appendix FSR claim retained as source experience: FXAA pairing was ineffective, high-quality TAA pairing was effective; source asks for a soft/noise-free input image.

## Visual / boundary checks

- p.4-5, 14, 20, 24, 28, 34-35, 43, 47, 51, 53-54, 58 were reviewed as visual-bearing/image-only or comparison-heavy pages.
- p.15 full rendering-flow graph is reconstructed by `gakumas__015_ja.svg`.
- p.26-29 Deferred/Actor buffer reuse is reconstructed by `gakumas__026_ja.svg`.
- p.37-51 hybrid reflection design is reconstructed by `gakumas__037_ja.svg`.
- p.68 is the only omitted unit: thank-you only; p.69 Appendix is retained.

## Catalog verification

- AIResourceDatabase Resources: `RES-20260726-001` read-back verified.
- KnowledgePortal SourceData: `RES-20260726-001` read-back verified.
- KnowledgePortal Catalog: `RES-20260726-001` read-back verified.
