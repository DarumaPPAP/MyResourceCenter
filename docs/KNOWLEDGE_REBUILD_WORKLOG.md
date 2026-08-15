# Knowledge Rebuild Master Worklog — Source-Faithful Reset

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **3 / 82**  
> Pending: **79 / 82**  
> Current processing point: **Legacy #003 — Ray Tracing the World of Assassin’s Creed Shadows**

## Policy

MyResourceCenterの正本は、Primary Sourceの説明順・具体例・Code・数値・比較・失敗例・Visual-only factを可能な限り保持した**Source-faithful Markdown**。

旧`DONE`はSource-faithful completionとして数えず、Google Drive Primary Sourceとの再比較が完了したものだけを`DONE_SOURCE_FAITHFUL`とする。

## Approved reference implementation

CEDEC 2026 #007 `GPGPU × クロスシミュレーション`

- Source Units: 110
- normalized: 101
- merged-with-adjacent: 8
- omitted-with-reason: 1
- unreadable: 0
- Status: `DONE_SOURCE_FAITHFUL`

## Legacy #001 — AVBOIT: DONE_SOURCE_FAITHFUL

- Original: `AVBOIT_SIG2025_MDROBOT-final.pdf`
- Drive ID: `10sUfQ6bC9Xba1PAnoTZEpdRlait8lFUk`
- Source Units: 136
- Canonical Markdown: `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`
- Preservation Map: `reports/source-faithful/legacy-001-avboit-preservation-map.md`
- QA: `reports/source-faithful/legacy-001-avboit-qa.md`

Preservation:

- normalized: 83
- merged-with-adjacent: 48
- visual-preserved: 3
- omitted-with-reason: 2
- unreadable: 0

All 8 gates: **CLOSED**.

## Legacy #002 — Mobile Seamless Rendering / Adaptive NanoMesh: DONE_SOURCE_FAITHFUL

Primary Source:

- Original: `AdavanceRealtimeRendering_NanoMesh0810.pdf`
- Google Drive ID: `1obT-tA734X8LlgmAzc6bok_QvMUsKv-c`
- Source Units: **36 pages**
- PDF: PowerPoint export / unencrypted

Canonical output:

- `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`
- Preservation Map: `reports/source-faithful/legacy-002-nanomesh-preservation-map.md`
- QA Report: `reports/source-faithful/legacy-002-nanomesh-qa.md`
- Evidence state: `sources/evidence/DOC-3E892BA01B45/state.json`

Preservation result:

- normalized: **28**
- merged-with-adjacent: **3**
- visual-preserved: **4**
- omitted-with-reason: **1**
- unreadable: **0**
- **36 / 36 accounted**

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

### What changed from legacy Knowledge Note

既存版はCluster Rendering / VisBuffer / Skinned Mesh / GI / Shadow / Performanceの大筋は保持していたが、Source-faithful基準では以下が不足していたためPrimary Sourceから復元した。

- pp.1–5: Shun Gao / Tencent Games / original motivation / 80M triangle demo / methodology
- pp.6–8: Cluster / Visibility Buffer backgroundとreferenced talks
- p.19: Brick GI default dimensions（0.5m voxel → 512×512×128m coverage）
- pp.20–21: BrickGroupBitMask → Brick → Voxel → VisFace Lighting Data lookup pseudocode
- p.23: Brick GI memory breakdown（各Texture / Format / Memory、Total 28MB）
- p.31: Immortalis-G715 detailed profiling + IO Streaming 1.55ms / +36.56MB
- p.32: 5-year-old low-end deviceの全stage breakdown
- p.35: Memory / software VRS / IO / GI cost / Ray Tracing未対応 / future Mesh Shader + Bindless

`omitted-with-reason`はp.36 Thanks / contactのみ。Technical pageの削除なし。

## Next Primary Source — Legacy #003

**Ray Tracing the World of Assassin’s Creed Shadows**

- Original: `Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf`
- Google Drive ID: `1UvRLS-vA9eTU_EQ2n7rVMd5JfrrGZ9QL`
- Existing Markdown: `sources/markdown/Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md`
- Next gate: **SRC**

## Completion gates

1 document = 8 gates.

| Gate | Requirement |
|---|---|
| SRC | Primary Source取得 / Structure・Text・Visual・Speaker Notes確認 |
| MAP | 全page / slideのPreservation Map確定 |
| TXT | Bullet / Sub-bullet / Code / Equation / Number / Example保持 |
| VIS | Visual-only factを確認し、original / reconstructed / accountedを決定 |
| NOTE | Source teaching orderを基本維持したSource-faithful Markdown完成 |
| REP | Supplemental figure / table / code presentation決定 |
| QA | 原資料 vs Markdown照合。欠落・誤圧縮・Source boundary確認 |
| CAT | Catalog / evidence state / migration status / worklog同期 |

Total migration effort: **656 Gate Units**.

Current closed effort: **24 / 656 Gate Units**.

- CEDEC 2026 #007 Reference: 8
- Legacy #001 AVBOIT: 8
- Legacy #002 NanoMesh: 8

## Reset Progress

| Batch | Collection | Range | Status | Done | Notes |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | ACTIVE | 2/3 | #001 AVBOIT DONE / #002 NanoMesh DONE / **Next #003 AC Shadows** |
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

- `catalog/rebuild-backlog-legacy.json`
- `catalog/rebuild-backlog-cedec2026.json`
- `catalog/source-faithful-rebuild-status.json`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Git workflow

- Permanent `work` branch only.
- Execution window開始前に`work`を`main`へsync。
- One execution window = one PR (`work → main`).
- Merge後、`work`をnew `main`へsync。
- No direct content work on `main`.

## Next action

**Legacy #003 — Assassin’s Creed ShadowsのRay Tracing講演をPrimary SourceからSRC / MAP開始。**
