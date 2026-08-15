# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **7 / 82**  
> Pending: **75 / 82**  
> Current processing point: **Legacy #008 — Shipping Dynamic GI — Frostbite GIBS（Global Illumination Based on Surfels）**

## Reset policy

2026-08-15のclean rebuild以降にSource-faithful基準で完成した成果物だけを正本として積み上げる。Primary Source inventory、Backlog、Protocol、Catalog schema、toolingは保持する。

## Completed

### Legacy #001 — AVBOIT
- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 136 pages
- Canonical Markdown: `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md`
- Evidence: `sources/evidence/DOC-6CE36A9C2BA7/`
- Gates: **8 / 8 CLOSED**

### Legacy #002 — Adaptive NanoMesh
- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 36 pages
- Canonical Markdown: `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`
- Evidence: `sources/evidence/DOC-3E892BA01B45/`
- Gates: **8 / 8 CLOSED**

### Legacy #003 — Ray Tracing the World of Assassin’s Creed Shadows
- Status: `DONE_SOURCE_FAITHFUL`
- Source Units: 141 pages
- Canonical Markdown: `sources/markdown/Advances 2025 - Raytracing the world of Assassin’s Creed Shadows.md`
- Evidence: `sources/evidence/DOC-C29B55EBE666/`
- Catalog Resource: `RES-20260815-003`
- Gates: **8 / 8 CLOSED**

### Legacy #004 — Caldera — Call of Duty: Warzone OpenUSD データセット
- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_2024_Caldera_Atvi_new_template.pptx`
- Google Drive ID: `1jiChGgro-bgeh398mF5V-vRUIheKanZP`
- Source Units: **14 slides**
- Visual review: **14 / 14**
- Speaker Notes: **reviewed**
- Canonical Markdown: `sources/markdown/Advances_2024_Caldera_Atvi_new_template.md`
- Evidence: `sources/evidence/DOC-FC9E8FACCF59/`
- Preservation Map: `reports/source-faithful/legacy-004-caldera-preservation-map.md`
- QA: `reports/source-faithful/legacy-004-caldera-qa.md`
- Catalog Resource: `RES-20260816-004`
- AIResourceDatabase / KnowledgePortal: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

### Legacy #005 — Neural Light Grid
- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`
- Google Drive ID: `1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`
- Source Units: **97 slides**
- Visual review: **97 / 97**
- Speaker Notes: **97 / 97 reviewed**
- Canonical Markdown: `sources/markdown/Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.md`
- Evidence: `sources/evidence/DOC-39C21B4FE243/`
- Preservation Map: `reports/source-faithful/legacy-005-neural-light-grid-preservation-map.md`
- QA: `reports/source-faithful/legacy-005-neural-light-grid-qa.md`
- Catalog Resource: `RES-20260816-005`
- AIResourceDatabase / KnowledgePortal SourceData / Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #005 preservation totals
- normalized: **30**
- merged-with-adjacent: **7**
- visual-preserved: **59**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **97 / 97**

## Legacy #005 fidelity notes
- Failed approaches are retained: radiance-MLP / virtualized volume, GQN-inspired latent representation, Ideas 3-N.
- Weight support: **8192 support points / 32 neighbors / 262,144 links / 8-wide 3-level BVH / 16 rays per leaf**.
- Runtime weighting network: **3→8→8→1 / LeakyReLU / 113 coefficients**.
- Generator: **PCA 512 / 6-layer 512-wide MLP / 113 output / ~4 TB training data / ~18 h**.
- Production-like runtime: **0.22 ms PS4 Pro / 0.08 ms PS5 / 0.06 ms RTX 3090**.
- Product Field alternative and non-adoption retained.

### Legacy #006 — Variable Rate Shading with Visibility Buffer Rendering
- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx`
- Google Drive ID: `1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37`
- Document ID: `DOC-5298706AD10C`
- Source Units: **185 slides**
- Visual review: **185 / 185**
- Speaker Notes: **185 / 185 reviewed**
- Canonical Markdown: `sources/markdown/Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.md`
- Evidence: `sources/evidence/DOC-5298706AD10C/`
- Preservation Map: `reports/source-faithful/legacy-006-visibility-vrs-preservation-map.md`
- QA: `reports/source-faithful/legacy-006-visibility-vrs-qa.md`
- Catalog Resource: `RES-20260816-006`
- AIResourceDatabase / KnowledgePortal SourceData / Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #006 preservation totals
- normalized: **27**
- merged-with-adjacent: **51**
- visual-preserved: **106**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **185 / 185**

## Legacy #006 fidelity notes
- Quad-utilization mental model: large ~1x / ~10-pixel ~2x / 1-pixel 4x.
- Source discrepancy: slide 26 **3.1x** / Notes **3.2x** retained.
- Leading Vertex, 64-tri/64-vert clusters, 6-bit local-index packing and MeshOptimizer integration retained.
- Analytic derivatives / `SampleGrad` retained; clipped code text not invented.
- GeForce 3070 / 1080p / DX12 totals: **Forward 2.47 / Deferred 1.94 / VBuffer 1x 1.67 / 2x 1.44 / 4x 1.35 / variable 1.47 ms**.
- slide 148 **0.84 ms** vs slide 153 adjusted **0.70 ms** retained.
- Sparse OIT prototype slides 159–178 retained; **2.00 ms at 0.25× camera resolution**.

### Legacy #007 — Smolder — Real-Time Volumetric Effect Rendering in Glacier and *007 First Light*
- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `AlexanderMueller_Smolder_Siggraph26.pptx`
- Google Drive ID: `14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe`
- Original size: **271,391,736 bytes**
- Document ID: `DOC-B169DDB37E0D`
- Source Units: **107 slides**
- Visual review: **107 / 107**
- Speaker Notes: **107 / 107 reviewed**
- Canonical Markdown: `sources/markdown/AlexanderMueller_Smolder_Siggraph26.md`
- Evidence: `sources/evidence/DOC-B169DDB37E0D/`
- Preservation Map: `reports/source-faithful/legacy-007-smolder-preservation-map.md`
- QA: `reports/source-faithful/legacy-007-smolder-qa.md`
- Reconstructed visuals: raymarch requirements / attempts / runtime format / segments / OIT-fog integration / adaptive sampling / performance.
- Catalog Resource: `RES-20260816-007`
- AIResourceDatabase / KnowledgePortal SourceData / Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #007 preservation totals
- normalized: **28**
- merged-with-adjacent: **6**
- visual-preserved: **72**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **107 / 107**

## Legacy #007 fidelity notes
- Artist workflow / first-class volumetric goalとone-system/no-fallback-authoring要件を保持。
- Full lighting: **150–200 local lights**、DDGI **64×64×16 × 3**、sun 25 m / 200 m / global up to 4 km × 4 km。
- MBOIT **224 bits/pixel**、16-bit moments rejectionを保持。
- Attempt 1 `Volumetric Particles`を失敗案のまま保持。
- Early prototype timingとshipping performanceを混同しない。
- Custom format: logical **4×4×4** bricks、16-bit indirection、**65,535 bricks/frame**、**4 bits/voxel**、stored **5×5×5** border detail。
- overlap segments / CuteSort / Wave64-Wave32 GI / clustered lighting / shadow culling / async computeを保持。
- OIT/fogはidealとpragmatic shipping pathを分離。every-step resolveの **~20%** costとfuture `full integration` boundaryを保持。
- Quarter-res rejection→Adaptive Sampling Groupsを保持。heavy smokeで**最大~50% savings**。
- half-res resource mips **~80–85% memory reduction**、low-end PC **6 GB VRAM** target。
- slides 101–103 performance tablesを全列、PS5-equivalent / async-shadow-excluded条件付きで保持。
- shipping **450+ volumes**、Series S / Steam Deck / GTX1660 / RX5700を保持。Switch 2 shippingは主張しない。
- slide 105 future list（real-time fluid sim / near rendering / streaming / full OIT-fog integration等）を未実装のまま保持。

## Progress
- Total documents: **82**
- Completed: **7**
- Pending: **75**
- Closed Gate Units: **56 / 656**
- Legacy: **7 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | DONE | 3/3 | — |
| L03 | Legacy | 007-009 | ACTIVE | 1/3 | #008 Shipping Dynamic GI |
| L04-L10 | Legacy | 010-028 | TODO | 0 | after L03 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #008

**Shipping Dynamic GI — Frostbite GIBS（Global Illumination Based on Surfels）**

- Original: `Apers_Advances-s2024_Shipping-Dynamic-GI.pdf`
- Google Drive ID: `1Tox5QnuDzWDQ1Q_PVVeZSEbTv-satADk`
- Next gate: **SRC**

## Completion gates
`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT`

1 documentにつき8 Gate。すべて閉じるまで`DONE_SOURCE_FAITHFUL`にしない。

## Git workflow
- Permanent `work` branch only.
- Before each execution window, sync `work` to `main`.
- One execution window = one PR (`work → main`).
- After merge, sync `work` to the new `main`.
- No direct content work on `main`.
