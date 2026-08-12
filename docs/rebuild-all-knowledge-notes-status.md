# Registered Knowledge Note Rebuild — 2026-08-12

## Result

MyResourceCenter にCatalog登録済みの **28 Documents / 28 Originals** を、`Lossless Source Preservation + Progressive Synthesis + Representation Decision + Progressive Disclosure` に基づいて再構成した。

- Rebuilt: **28 / 28**
- Source reacquired / directly reviewed: **23**
- Prior source-derived knowledge revalidated as partial: **5**
- Figure count was **not predetermined**.
- Existing SVGs were not automatically preserved. Each figure was mapped again through Representation Decision and retained only when it remained the best representation for that Knowledge Cluster.
- Human Notes no longer carry the old internal QA-heavy `原資料カバレッジ` / final checklist structure. Coverage / Evidence / Representation status live in `sources/evidence/<DOC-ID>/`.

## Source verification status

| # | Document | Source review in this rebuild | Coverage |
|---:|---|---|---|
| 1 | AVBOIT | Google Drive source text re-read | Full |
| 2 | Adaptive NanoMesh | Google Drive source text re-read | Full |
| 3 | Assassin's Creed Shadows RTGI | Raw PDF + source text / rendered-page review | Full |
| 4 | Caldera OpenUSD Dataset | Google Drive slide text / notes re-read | Full |
| 5 | Neural Light Grid | Previous source-derived extraction + source-backed figures; original PPTX reacquire timed out | **Partial** |
| 6 | Visibility VRS | Google Drive slide text / notes re-read | Full |
| 7 | Smolder Volumetrics | Google Drive slide text / notes re-read | Full |
| 8 | Frostbite GIBS | Raw PDF + all-page render / text review | Full |
| 9 | 学園アイドルマスター Mobile Rendering | Raw PDF + all-page render / text review | Full |
| 10 | Frostbite Serac | Google Drive slide text / speaker notes re-read | Full |
| 11 | Frostbite Unified Volumetrics — PDF | Raw PDF + rendered-page / text review | Full |
| 12 | Frostbite Unified Volumetrics — PPTX | Google Drive slide text / speaker notes re-read | Full |
| 13 | ORCA | Google Drive slide text / speaker notes re-read | Full |
| 14 | Hemispherical Lighting | Google Drive source text / presentation notes re-read | Full |
| 15 | idTech 8 GI | Google Drive slide text / speaker notes re-read | Full |
| 16 | Indiana Jones Strand Hair | Google Drive slide text / speaker notes re-read | Full |
| 17 | Concurrent Binary Trees V2 | Raw PDF + source text / rendered-range review | Full |
| 18 | Stochastic Tile-Based Lighting | Google Drive slide text / speaker notes re-read | Full |
| 19 | ReSTIR / Hybrid SSS | Google Drive slide text / speaker notes re-read | Full |
| 20 | Cygames Lyra LLM Code Review | Google Drive PDF text re-read | Full |
| 21 | Cygames Scenario Writer AI / Dify | Google Drive PDF text re-read | Full |
| 22 | Shadowverse Worlds Beyond Architecture | Google Drive PDF text re-read | Full |
| 23 | ウマ娘 Video Production Tool | Raw PDF + visual page review | Full |
| 24 | Cygames Neural Shading | Raw PDF + all-page render / text review | Full |
| 25 | Shadowverse Worlds Beyond VFX / 3D Background | >100MB + empty text layer; previous source-derived extraction / source-backed figures | **Partial** |
| 26 | Relink Endless Ragnarok CI Operations | >100MB source; previous source-derived extraction / public-session verified facts | **Partial** |
| 27 | Relink Endless Ragnarok Battle Production | >100MB source; previous registration had all 100 pages image-reviewed, current raw reacquire unavailable | **Partial** |
| 28 | Relink Endless Ragnarok VFX Design | >100MB source; previous source-derived extraction / official-session verified facts | **Partial** |

## Representation policy applied

Every rebuilt document uses the same decision order:

```text
Source Evidence
    ↓
Knowledge Cluster
    ↓
Representation Decision
    ├─ prose
    ├─ table
    ├─ code
    ├─ original figure
    ├─ reconstructed diagram
    ├─ chart
    └─ mixed
    ↓
Human Knowledge Note
```

The number of figures is an output of the decision pass, never an input quota. A diagram is retained/generated only when it communicates the supported information faster and more accurately than prose/table/code without inventing causality.

## Partial documents

Partial does **not** mean that missing source detail was silently inferred. For the five partial documents:

- Human Note is rebuilt from previously source-derived facts already preserved in MyResourceCenter and source-backed figures.
- New unsupported implementation details, parameters, thresholds, or numeric claims are not added.
- `coverage_status: partial` and workspace `finalizationStatus: provisional` are kept intentionally.
- When raw/source access becomes available, those five can resume from the current Evidence / Representation workspace rather than restarting the migration.

## Publication state

This rebuild is prepared on `refactor/rebuild-all-knowledge-notes-v2`. It should remain reviewable as a migration PR until repository validation can run. GitHub Actions is currently unable to start jobs because of the account Billing / Spending limit condition already observed on the repository; a failed run caused by that condition must not be interpreted as an implementation validation failure or pass.
