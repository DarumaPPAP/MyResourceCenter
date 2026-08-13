# Figure review — DOC-951E68AE9350

## Scope

- REP-001: Original figure, source slide 9 (`ppt/media/image12.png`); the slide 6–9 perceptual argument supplies context. The raster is evidence and is not reconstructed.
- REP-002: Bar chart, slides 16–37. Values are conceptual relative PS invocation rates; Software VRS is labelled target.
- REP-003: Process, slides 39–53. Only source-stated render stages and implementation requirements are represented.
- REP-005: Flowchart, slides 73–97. Greedy, DFS rotation and failure routing retain the source decision trail.
- REP-008: Original figure, source slide 118 (`ppt/media/image89.png`). The actual green edge mask is evidence and is not reconstructed.
- REP-009: Bar chart, slides 145–153. One test condition only; common prepass/visibility and shadow work is explicitly omitted.
- REP-010: Process, slides 159–178. Prototype and fixed overhead are preserved as constraints.

## Gate A — Source integrity

- All nodes, values and relations trace to the listed evidence IDs and slide ranges.
- Synthetic 2021 and March of the Monkeys measurements are not mixed.
- GPU / resolution / API / scene / material / omitted-pass conditions are attached to the March chart.
- Software VRS 0.25× is identified as a target, not a result.
- Original visual evidence remains raster and is not translated into synthetic SVG geometry.

## Gate B/C — Type and hierarchy

- Quantitative categories use Bar chart; pass sequence uses Process; algorithm branches use Flowchart.
- One message per figure; each reconstructed figure remains at or below seven main steps/groups.
- Table/code/prose decisions are deliberately not turned into figures.

## Gate D/E/F — Layout and mechanics

- Reconstructed SVGs use one dominant axis, orthogonal connectors, black editorial style and 17px-or-larger body text.
- SVGs carry both required generation markers, `data-fit`/`data-box`, and strict bounds on principal text/frame groups.
- Mechanical overflow/readability check is required after generation; verifier should confirm issue count 0.

## Gate G — Repository integration

- All seven artifacts are embedded next to their explanations in the target Markdown.
- Catalog synchronization is intentionally deferred to Integration Single Writer.
