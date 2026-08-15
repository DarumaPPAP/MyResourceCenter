# Source-Faithful Rebuild Protocol

> Effective: 2026-08-15
> Canonical pilot: CEDEC 2026 #007
> Primary goal: **PPTX / PDF → high-fidelity Markdown conversion**

## 1. Purpose

MyResourceCenter の資料変換は、原資料から重要項目だけを抽出したKnowledge Summaryを作ることを第一目的にしない。

正本は **Source-faithful Markdown** とする。

原資料の説明順、具体例、数値、比較、失敗例、Code、Equation、Speaker Notes、Figure固有情報、補助的な説明を可能な限り保持してMarkdownへ移植する。その上で、読みやすさのための正規化・補足図・追加解説を加える。

```text
Primary Source
    ↓
Source Unit Review
    ↓
Preservation Map
    ↓
Source-faithful Markdown
    ↓
Readable Normalization
    ↓
Supplemental Figure / Explanation
    ↓
QA / Catalog
```

## 2. Canonical reference

CEDEC 2026 #007 `GPGPU × クロスシミュレーション` を、今後の変換品質のReference Implementationとする。

このPilotでは110 Source Unitsに対して:

- normalized: 101
- merged-with-adjacent: 8
- omitted-with-reason: 1
- unreadable: 0

を記録し、各Source Unitの扱いを説明可能にした。

## 3. Retention contract

原則として次を削らない。

- title / speaker / project / session context
- section progression
- body text / bullet / sub-bullet
- definitions and beginner-oriented explanations
- examples / analogies / anecdotes that explain a concept
- code / pseudo-code / equations
- numeric values and measurement conditions
- before / after comparisons
- rejected alternatives / failed experiments
- trade-offs / limitations / caveats
- feature lists / option lists
- speaker notes when present
- visual-only facts that cannot be recovered from text
- conclusion / production lessons

Importance classification must **never** authorize deletion. It may only affect explanation depth, figure priority, and QA priority.

## 4. Allowed normalization

The following are allowed when no unique information is lost.

- consecutive title slides → one Markdown heading
- repeated sentence fragments → one complete statement
- layout-only repetition → readable list / table
- multi-slide progressive reveal → one section preserving all revealed facts
- source figure + text duplication → text preserved once, figure retained or reconstructed when useful

Any actual omission requires `omitted-with-reason` in the Preservation Map.

## 5. Preservation Map

Every source page / slide must end in exactly one state:

- `normalized`
- `merged-with-adjacent`
- `visual-preserved`
- `omitted-with-reason`
- `unreadable`

`coverageStatus: complete` is forbidden unless all source units are accounted for.

`reviewed all pages` is not equivalent to `complete`.

## 6. Representation Decision

Representation decides **how retained information is presented**, not whether it survives.

Valid roles:

- `source-original`
- `source-reconstructed`
- `supplemental`

Supplemental diagrams are additive. They never replace the source prose, code, table, numeric evidence, or source-specific explanation they summarize.

## 7. Evidence / synthesis roles

Evidence supports QA and traceability. It is not a compressed substitute for the Markdown body.

Synthesis is `supplementary-only`. It may provide navigation and interpretation but cannot delete, compress, reorder, or replace source units.

## 8. Conversion gates

A document is `DONE_SOURCE_FAITHFUL` only when all gates close.

| Gate | Requirement |
|---|---|
| SRC | Primary source acquired and full structure reviewed |
| MAP | Every source unit assigned a Preservation Map state |
| TXT | Text / lists / code / equations / numbers retained |
| VIS | Visual-only facts reviewed and preserved or explicitly accounted |
| NOTE | Source-faithful Markdown completed in source teaching order |
| REP | Supplemental figures / tables chosen without replacing source content |
| QA | Source-vs-Markdown spot check + boundary check |
| CAT | Catalog / state / worklog synchronized |

## 9. Execution window

Quality determines batch size.

- Light: 3–4 documents
- Standard: 2–3 documents
- Heavy / 100+ pages / image-heavy / notes-heavy: 1–2 documents
- Extreme / >300MB / extraction-constrained: 1 document

Never increase throughput by reducing retention.

## 10. Migration rule for existing documents

All pre-2026-08-15 `DONE` states produced under synthesis-first rules are considered **legacy completion only** and do not count as Source-faithful completion until revalidated.

Existing Markdown / Figure / Evidence files are not deleted. They may be reused only after comparison with the Primary Source.

The rebuild sequence restarts at **Legacy #001**.

CEDEC 2026 #007 is retained as the already-approved Reference Implementation and counts as `DONE_SOURCE_FAITHFUL`; it does not change the fact that processing order restarts from Legacy #001.

## 11. Git / Drive operation

- Google Drive Primary Source is mandatory when available.
- Source Registry / Backlog remain source identity registries; old `coverageStatus` values are not migration status.
- Migration status lives in `catalog/source-faithful-rebuild-status.json` and `docs/KNOWLEDGE_REBUILD_WORKLOG.md`.
- Reuse permanent `work` branch.
- One execution window = one PR, `work → main`.
- Do not remove the prior version until the replacement is complete and reviewed.
