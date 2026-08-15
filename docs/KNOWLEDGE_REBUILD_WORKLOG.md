# Knowledge Rebuild Master Worklog — Source-Faithful Reset

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **2 / 82**  
> Pending: **80 / 82**  
> Current processing point: **Legacy #002 — Adaptive NanoMesh**

## Why this worklog was reset

以前の`DONE`は、Primary Sourceを全ページReviewしたうえで重要Knowledge Clusterへ再編集する`progressive synthesis / Knowledge Note`基準を含んでいた。

本来の目的は **PPTX / PDFの情報量・説明順・具体例・Code・数値・失敗例・補助説明を可能な限り保持してMarkdownへ変換すること** なので、旧`DONE`はSource-faithful migrationの完了数として数えない。

既存Markdown / Figure / Evidence / Catalogは、Primary Source比較が終わるまで比較材料として保持する。

## Approved reference implementation

CEDEC 2026 #007 `GPGPU × クロスシミュレーション` はReference Implementationとして`DONE_SOURCE_FAITHFUL`。

- Source Units: 110
- normalized: 101
- merged-with-adjacent: 8
- omitted-with-reason: 1
- unreadable: 0

## Legacy #001 — AVBOIT: DONE_SOURCE_FAITHFUL

Primary Source:

- Original: `AVBOIT_SIG2025_MDROBOT-final.pdf`
- Google Drive ID: `10sUfQ6bC9Xba1PAnoTZEpdRlait8lFUk`
- Size: 6,089,237 bytes
- Source Units: **136 pages**

Canonical output:

- `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`
- Preservation Map: `reports/source-faithful/legacy-001-avboit-preservation-map.md`
- QA Report: `reports/source-faithful/legacy-001-avboit-qa.md`
- Evidence state: `sources/evidence/DOC-6CE36A9C2BA7/state.json`

Preservation result:

- normalized: **83**
- merged-with-adjacent: **48**
- visual-preserved: **3**
- omitted-with-reason: **2**
- unreadable: **0**
- **136 / 136 accounted**

All 8 gates are closed:

| Gate | Status |
|---|---|
| SRC | CLOSED |
| MAP | CLOSED |
| TXT | CLOSED |
| VIS | CLOSED |
| NOTE | CLOSED |
| REP | CLOSED |
| QA | CLOSED |
| CAT | CLOSED |

### What changed from legacy Knowledge Note V2

特に圧縮されていた以下をPrimary Sourceから復元した。

- pp.1-8: speaker / OIT team / acknowledgements / production scenario context
- pp.9-20: Painter's Algorithm、Weighted Blending equation、MRT0/MRT1/MRT2、Full-screen Resolve、Transmittance Integral architecture
- pp.29-45: No OIT / MBOIT / WBOIT visual sequence、Depth Complexity failure、Shift invariance failureの進行
- pp.46-61: Raster voxelization制約、Atomic extinction、packed U8、spinlock vs Overflow-Min、RGB packing
- pp.62-97: splat/sample aliasing、occupancy、zero-transmittance depth、same-slice fail、Adaptive Depth Warp
- pp.98-117: 4K PS5 / PS4 / GTX1060 performance、long-distance robustness、Environment Art / VFX / 3D UI production impact
- pp.123-135: references / Q&A / Bonus RGB approximation、0.125-inch glass fail、fog skew、self tint / self correction

`omitted-with-reason`はp.124のnon-technical promotional slideとp.136のclosing boilerplateのみ。AVBOIT技術ページは削除していない。

## Next Primary Source — Legacy #002

**モバイル向け Seamless Rendering / Adaptive NanoMesh**

- Original: `AdavanceRealtimeRendering_NanoMesh0810.pdf`
- Google Drive ID: `1obT-tA734X8LlgmAzc6bok_QvMUsKv-c`
- Existing Markdown: `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`
- Next gate: **SRC**

次回は原本PDFを取得し、全page review → Preservation Mapから開始する。

## Completion gates

1 document = 8 gates.

| Gate | Requirement |
|---|---|
| SRC | Primary Source取得 / Structure・Text・Visual・Speaker Notes確認 |
| MAP | 全page / slideのPreservation Map確定 |
| TXT | Bullet / Sub-bullet / Code / Equation / Number / Example保持 |
| VIS | Visual-only factを確認し、original / reconstructed / accountedを決定 |
| NOTE | Source teaching orderを基本維持したSource-faithful Markdown完成 |
| REP | Supplemental figure / table / code presentation決定。Retention判断は禁止 |
| QA | 原資料 vs Markdown照合。欠落・誤圧縮・Source boundary確認 |
| CAT | Catalog / evidence state / migration status / worklog同期 |

Total migration effort: **82 × 8 = 656 Gate Units**.

Current source-faithful closed effort: **16 / 656 Gate Units**.

- CEDEC 2026 #007 Reference: 8
- Legacy #001 AVBOIT: 8

## Reset Progress

Legend: `TODO / ACTIVE / DONE_SOURCE_FAITHFUL / REFERENCE_DONE`

| Batch | Collection | Range | Status | Done | Notes |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | ACTIVE | 1/3 | #001 AVBOIT DONE; **Next #002 NanoMesh** |
| L02 | Legacy | 004-006 | TODO | 0/3 | |
| L03 | Legacy | 007-009 | TODO | 0/3 | |
| L04 | Legacy | 010-012 | TODO | 0/3 | |
| L05 | Legacy | 013-015 | TODO | 0/3 | |
| L06 | Legacy | 016-018 | TODO | 0/3 | |
| L07 | Legacy | 019-021 | TODO | 0/3 | |
| L08 | Legacy | 022-024 | TODO | 0/3 | |
| L09 | Legacy | 025-027 | TODO | 0/3 | |
| L10 | Legacy | 028 | TODO | 0/1 | |
| C01 | CEDEC2026 | 001-003 | TODO | 0/3 | |
| C02 | CEDEC2026 | 004-006 | TODO | 0/3 | |
| C03 | CEDEC2026 | 007-009 | REFERENCE_DONE | 1/3 | #007 approved Reference; #008-009 remain |
| C04 | CEDEC2026 | 010-012 | TODO | 0/3 | |
| C05 | CEDEC2026 | 013-015 | TODO | 0/3 | |
| C06 | CEDEC2026 | 016-018 | TODO | 0/3 | |
| C07 | CEDEC2026 | 019-021 | TODO | 0/3 | |
| C08 | CEDEC2026 | 022-024 | TODO | 0/3 | |
| C09 | CEDEC2026 | 025-027 | TODO | 0/3 | |
| C10 | CEDEC2026 | 028-030 | TODO | 0/3 | |
| C11 | CEDEC2026 | 031-033 | TODO | 0/3 | |
| C12 | CEDEC2026 | 034-036 | TODO | 0/3 | |
| C13 | CEDEC2026 | 037-039 | TODO | 0/3 | |
| C14 | CEDEC2026 | 040-042 | TODO | 0/3 | |
| C15 | CEDEC2026 | 043-045 | TODO | 0/3 | |
| C16 | CEDEC2026 | 046-048 | TODO | 0/3 | |
| C17 | CEDEC2026 | 049-051 | TODO | 0/3 | |
| C18 | CEDEC2026 | 052-054 | TODO | 0/3 | |

## Canonical registries

- Legacy source registry: `catalog/rebuild-backlog-legacy.json`
- CEDEC 2026 source registry: `catalog/rebuild-backlog-cedec2026.json`
- Migration status: `catalog/source-faithful-rebuild-status.json`
- Conversion protocol: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

Backlog内の旧`coverageStatus`はSource-faithful migration statusとして解釈しない。

## Rules for old artifacts

- Existing published Markdown does not equal Source-faithful completion.
- Old Evidence can be reused only after Primary Source comparison.
- Existing Figure can be reused only if it does not replace missing Source information and visual facts are still correct.
- Replacement is promoted to the existing canonical Markdown path only after all Source preservation and QA checks pass.
- If source access / extraction is insufficient, mark `BLOCKED`; never fill missing material from general knowledge.

## Git workflow

- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.

## Next action

**Legacy #002 — `AdavanceRealtimeRendering_NanoMesh0810.pdf` のSRC / MAPを開始する。**
