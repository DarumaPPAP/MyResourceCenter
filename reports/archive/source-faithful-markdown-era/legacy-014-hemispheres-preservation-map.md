# Legacy #014 Preservation Map — Hemispherical Lighting Insights

- Document ID: `DOC-4C1CB072B916`
- Source: `SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`
- Source units: **66 PDF pages**
- Unit basis: one PDF page = one Source Unit; each page includes slide artwork and, where present, presenter-note text in the page layout.
- Visual review: **66 / 66**

| Page | Preservation state | Accounted content |
|---:|---|---|
| 1 | `normalized` | Title / presenter intro and scope. |
| 2 | `normalized` | Acknowledgements and memo co-authors. |
| 3 | `normalized` | Four talk topics + technical memo overview. |
| 4 | `visual-preserved` | Call of Duty platform/content scalability visual context. |
| 5 | `visual-preserved` | Primary vs secondary diffuse baked-lighting split. |
| 6 | `visual-preserved` | Lightmap / light grid / surface light probe overview. |
| 7 | `merged-with-adjacent` | Section divider for SH and least-squares. |
| 8 | `normalized` | Generic least-squares formulation. |
| 9 | `normalized` | Normal equations / Gram matrix derivation. |
| 10 | `normalized` | SH orthonormal encoding. |
| 11 | `normalized` | SH bands and basis forms. |
| 12 | `visual-preserved` | Quadratic SH basis visual reconstruction. |
| 13 | `normalized` | SH production properties/trade-offs. |
| 14 | `merged-with-adjacent` | Lightmaps section divider. |
| 15 | `normalized` | Scalar irradiance lightmap definition. |
| 16 | `visual-preserved` | Scalar vs directional lightmap visual. |
| 17 | `visual-preserved` | Directional lighting-model comparison. |
| 18 | `normalized` | AHD equation and context. |
| 19 | `visual-preserved` | AHD interpolation overshoot vs IrradZ visual. |
| 20 | `normalized` | IrradZ stored parameters and reconstruction. |
| 21 | `visual-preserved` | IrradZ component textures / 2.5 bytes per texel visual. |
| 22 | `normalized` | Naive AHD ambient encoding setup. |
| 23 | `normalized` | Hemispherical occlusion concept. |
| 24 | `normalized` | Constant ambient optimal AHD equals hemisphere light. |
| 25 | `normalized` | Ambient + off-axis directional AHD has no exact solution. |
| 26 | `normalized` | HHD reconstruction equation. |
| 27 | `visual-preserved` | HHD component visual comparison. |
| 28 | `normalized` | IrradZ self-bounce approximation. |
| 29 | `normalized` | HHD fitting objective from quadratic SH. |
| 30 | `normalized` | Solve I_z / w_a / d with sample, least-squares, search. |
| 31 | `normalized` | Hemispherical Gram matrix for SH. |
| 32 | `visual-preserved` | Spherical vs hemispherical least-squares visual/RMSE. |
| 33 | `normalized` | Why optimal-linear direction is questioned. |
| 34 | `normalized` | HHD projection shows hemisphere contamination of linear direction. |
| 35 | `visual-preserved` | Optimal-linear+spherical-error visual. |
| 36 | `visual-preserved` | Searched-direction+hemispherical-error visual. |
| 37 | `visual-preserved` | Quadratic SH reference visual. |
| 38 | `visual-preserved` | Side-by-side RGB RMSE comparison. |
| 39 | `visual-preserved` | AHD vs HHD multi-probe RMSE table. |
| 40 | `visual-preserved` | Dynamic lightsets runtime-blending production context. |
| 41 | `visual-preserved` | Direct HHD parameter blend vs linear-SH blend visual. |
| 42 | `normalized` | Linear SH -> HHD inverse solve. |
| 43 | `visual-preserved` | Steep-normal blending comparison. |
| 44 | `visual-preserved` | Transition back to light grid / surface probes. |
| 45 | `merged-with-adjacent` | Section divider for SH and occlusion. |
| 46 | `visual-preserved` | No-occlusion light leakage visual. |
| 47 | `visual-preserved` | Hemisphere-occlusion corrected visual. |
| 48 | `normalized` | Hemisphere multiply as Gram-matrix multiply; 57 FMA rotation cost. |
| 49 | `normalized` | Efficient oriented quadratic-to-linear multiply derivation. |
| 50 | `normalized` | Low-end vertex-shader lighting path. |
| 51 | `normalized` | High-end HLSH pixel-shader projection. |
| 52 | `visual-preserved` | Quadratic SH/full multiply/HLSH visual comparison. |
| 53 | `normalized` | Shader implementation listing with cosAlpha parameter. |
| 54 | `visual-preserved` | ShaderToy implementation visual/reference. |
| 55 | `normalized` | Runtime AO -> visibility-cone formulation. |
| 56 | `normalized` | Cone Gram matrix from 0..alpha integral. |
| 57 | `visual-preserved` | Full SH cone multiply vs HLSH cone multiply visual. |
| 58 | `visual-preserved` | No-occlusion baseline visual. |
| 59 | `visual-preserved` | Hemisphere-occlusion visual. |
| 60 | `visual-preserved` | AO scalar scale failure visual. |
| 61 | `visual-preserved` | AO cone occlusion improvement visual. |
| 62 | `visual-preserved` | AO scale vs cone side-by-side visual. |
| 63 | `visual-preserved` | Final scene grounding comparison. |
| 64 | `normalized` | Source conclusions. |
| 65 | `omitted-with-reason` | Q&A divider; no unique technical fact. |
| 66 | `normalized` | References page. |

## Totals

- normalized: **32**
- merged-with-adjacent: **3**
- visual-preserved: **30**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **66 / 66**

## Omission rationale

- p.65 (`QUESTIONS`) is a Q&A divider and contains no unique technical claim. The closing context is retained by p.64 conclusions and p.66 references.

## Notes handling

- The source is already a “Presentation Notes” PDF. Presenter narration is baked into the PDF page itself rather than exposed as a separate Speaker Notes stream, so NOTE coverage is evaluated from the page text/layout.
