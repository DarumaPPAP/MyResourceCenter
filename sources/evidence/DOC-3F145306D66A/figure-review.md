# Smolder figure review

Scope: REP-003, REP-005, REP-006, REP-010.

## Source integrity

| Artifact | Source range | Integrity decision |
|---|---|---|
| smolder__attempts_reconstructed_ja.svg | slides 25–47 | Attempt 1、failure、shadow alternatives、prototype numbersのみ。Prototype numbersにはGPU・resolution条件を表示。 |
| smolder__runtime_format_reconstructed_ja.svg | slides 50–62 | Logical 4×4×4 bricksとstored 5×5×5 bricksを分離。16-bit limit、2-bit failure、border-memory trade-offを保持。 |
| smolder__segments_reconstructed_ja.svg | slides 67–72 | 007での4-volume limit、Wave32/64 group size、8 float16 depths、bitmasks、internal-hole非対応を保持。 |
| smolder__adaptive_performance_reconstructed_ja.svg | slides 87–94 | Whole-resolution pathをRejectedとして表示。80–85% lighting shareと最大約50% savingsの条件を併記。 |

Source外のnode、edge、優劣、値は追加していない。すべてのcaptionは再構成境界を明示する。

## Type and layout

- Attempt pivot: ordinal Timelineではなく、decision/rejectionが本質なのでFlowchartへ変更。
- Runtime format: authoring payloadがpackerとruntime dataを通るためData flow。
- Segments: intersections→sort→segment/mask→raymarchというtyped payloadのData flow。
- Adaptive groups: thresholdに応じた処理順が主題で、数量barではないためProcessへ変更。
- 全図1600×900、主axisはleft-to-right、斜めconnectorなし、focalは1–2要素。
- Node 9以下。本文17 px基準。外部font/image/JavaScript依存なし。

## Mechanical checks

- Generation marker: present in all four SVGs.
- data-fit=text / data-box: present on every framed text group.
- data-bounds=strict: present on primary frames and canvas text.
- Target-only overflow/readability audit: 4 SVGs checked, issues = 0.
- Repository-wide checker: target Smolder figures = 0 issues; one unrelated pre-existing `ng4__render_pipeline_ja.svg` issue remains outside KR-007 ownership.
- PNG render review at 1600×900: complete for all four target SVGs; titles, focal flow, conditions, and footers readable.
