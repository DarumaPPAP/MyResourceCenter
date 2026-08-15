# Legacy #003 — Assassin’s Creed Shadows Source Preservation Map

Primary source: `Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf`  
Google Drive ID: `1UvRLS-vA9eTU_EQ2n7rVMd5JfrrGZ9QL`  
Source pages: **141**  
Visual review: **141 / 141**  
Canonical Markdown: `sources/markdown/Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md`

## Preservation states

- `normalized`: technical meaning, source order, values, formulas and implementation sequence normalized into Markdown.
- `merged-with-adjacent`: section divider merged into the following/adjacent section without dropping sequence.
- `visual-preserved`: page is primarily a visual comparison/result; comparison intent and conclusion are preserved in source order.
- `omitted-with-reason`: no unique technical information; reason explicitly recorded.
- `unreadable`: unreadable source content. **None.**

## Complete page accounting

| State | Pages | Count | Treatment |
|---|---|---:|---|
| `normalized` | 1-7, 9, 11-26, 28-34, 36-52, 54-60, 65-79, 81-86, 91-95, 97-110, 120-124, 126-134, 141 | **110** | Technical text/values/formulas normalized into canonical note. |
| `merged-with-adjacent` | 10, 27, 35, 53, 64, 80, 90, 96, 111, 119, 125, 135 | **12** | Section/title divider merged with adjacent source section. |
| `visual-preserved` | 61-63, 87-89, 112-118, 136-140 | **18** | Visual comparison sequence and stated conclusion preserved in prose; no additional numerical claim inferred. |
| `omitted-with-reason` | 8 | **1** | AC Shadows video-introduction placeholder only; existence retained in structure, no unique technical text to normalize. |
| `unreadable` | — | **0** | None. |

**Accounted = 110 + 12 + 18 + 1 = 141 / 141 pages.**

## Source-order section mapping

| Pages | Source section | Canonical representation |
|---:|---|---|
| 1-9 | Scalability / motivation / platform scalability | §1 |
| 10-26 | Algorithm overview / previous work / per-pixel + probe summary | §2 |
| 27-34 | Ray tracing scene description | §3 |
| 35-52 | Probe volume | §4 |
| 53-63 | Per-pixel indirect diffuse | §5 |
| 64-79 | Per-pixel indirect specular | §6 |
| 80-89 | Alpha-tested materials | §7 |
| 90-95 | Translucency | §8 |
| 96-110 | Light leaks | §9 |
| 111-118 | Occlusion | §10 |
| 119-124 | Noise | §11 |
| 125-131 | Performance | §12 |
| 132-133 | Limitations | §13 |
| 134 | Future work | §14 |
| 135-140 | Questions / result comparison | §15 |
| 141 | EXTRA — convolution output border | §15 |

## Reconstructed implementation visuals

- `sources/markdown/images/ac_shadows__028_ja.svg` — p28 coarse RT scene description.
- `sources/markdown/images/ac_shadows__037_ja.svg` — p36-37 / p127 probe layout, buffers and memory.
- `sources/markdown/images/ac_shadows__129_ja.svg` — p129-131 platform GPU timings.

These SVGs preserve the technical semantics and values of the source but are not presented as verbatim source artwork.

## High-risk preservation checks

- p5 uniform-distribution extrapolation table retained, including 624-day / ~1.9 TB case.
- p28-34 coarse BVH/material simplification details retained.
- p36-52 probe volume layout, metadata, budgets, hit/miss split, convolution and relocation retained.
- p54-60 quarter-resolution diffuse tracing, source percentages, SH encoding and denoising retained.
- p65-79 half-resolution specular, GGX sampling, ray skipping, dynamic cubemap, demodulation and firefly removal retained.
- p81-89 alpha-test alternatives and relative costs retained with source caveat that opaque-approximation bias was not analyzed.
- p97-110 direct/indirect leak mitigations retained, including secondary shadow map and Probe AO formula.
- p120-124 material/disocclusion denoising special cases retained.
- p126-131 BVH memory, probe memory and platform timing tables retained.
- p132-134 limitations and future-work caveats retained rather than converted into generic recommendations.
