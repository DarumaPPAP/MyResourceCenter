# Legacy #003 — Assassin’s Creed Shadows Source-faithful QA

Source pages: 141. Accounted pages: 141.

## Gates

- SRC: CLOSED — Google Drive primary PDF fetched directly.
- MAP: CLOSED — 141/141 pages accounted.
- TXT: CLOSED — canonical Markdown follows source order.
- VIS: CLOSED — all 141 pages visually reviewed; 3 reconstructed SVGs added.
- NOTE: CLOSED — rebuilt from primary PDF, not legacy Markdown.
- REP: CLOSED — algorithms, values, tables, limitations represented.
- QA: CLOSED — page totals and high-risk numeric facts checked.
- CAT: CLOSED — AIResourceDatabase and KnowledgePortal synchronized as `RES-20260815-003`.

## Preservation totals

- normalized: 110
- merged-with-adjacent: 12
- visual-preserved: 18
- omitted-with-reason: 1
- unreadable: 0

## Verified high-risk source facts

- Probe volume: 5 cascades × 16×16×8 = 10,240 probes, 2–32 m spacing.
- Probe buffers: 73 MB total; G-buffer 55 MB.
- Diffuse GI: quarter resolution.
- Specular GI: half resolution.
- Secondary shadow map: 1k×1k, 128 m coverage, 4×4 tiles, 16-frame update.
- Typical XBSX BVH: about 300 MB BLAS + 20 MB TLAS.
- Diffuse no-async totals: PS5 7.12 ms / PS5 Pro 3.25 / XSX 4.98 / XSS 5.22 / RTX 4070 2.65.
- Specular totals: PS5 Pro 3.77 ms / RTX 4070 3.22.
- Source explicitly retains probe leaks, raster/BVH mismatch, noise and denoising cost as limitations.

## Final result

`DONE_SOURCE_FAITHFUL`
