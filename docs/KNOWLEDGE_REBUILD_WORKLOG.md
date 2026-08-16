# Knowledge Rebuild Master Worklog — Clean Rebuild

> Reset date: 2026-08-15  
> Canonical policy: `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`  
> Scope: Legacy 28 + CEDEC 2026 54 = **82 documents**  
> Source-faithful completion: **14 / 82**  
> Pending: **68 / 82**  
> Current processing point: **Legacy #015 — FAST AS HELL — idTech 8 Global Illumination**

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
- Reconstructed visuals:
  - `sources/markdown/images/caldera__statistics_reconstructed_ja.svg`
  - `sources/markdown/images/caldera__conversion_reconstructed_ja.svg`
  - `sources/markdown/images/caldera__player_data_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-004`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal: **Synced / read-back verified**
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
- Reconstructed visuals:
  - `sources/markdown/images/neural_lightgrid__pivot_reconstructed_ja.svg`
  - `sources/markdown/images/neural_lightgrid__weighting_reconstructed_ja.svg`
  - `sources/markdown/images/neural_lightgrid__performance_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-005`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal SourceData: **Synced / read-back verified**
- KnowledgePortal Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #005 preservation totals

- normalized: **30**
- merged-with-adjacent: **7**
- visual-preserved: **59**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **97 / 97**

## Legacy #005 fidelity notes

- Failed approaches are retained instead of collapsing the document into the shipping solution: radiance-MLP / virtualized volume, GQN-inspired latent representation, and Ideas 3-N.
- Key shipping formulation preserved: probe values remain explicit while spatial weighting functions are optimized/generated and compressed.
- Weight support preserved: **8192 support points / 32 neighbors / 262,144 links / 8-wide 3-level BVH / 16 rays per leaf**.
- Runtime weighting network preserved: **3→8→8→1 / LeakyReLU / 113 coefficients**.
- Generator network preserved: **PCA 512 input / 6-layer 512-wide MLP / 113 coefficient output / ~4 TB training data / ~18 h offline training**.
- Production-like resampled runtime preserved: **0.22 ms PS4 Pro / 0.08 ms PS5 / 0.06 ms RTX 3090**.
- Product Field alternative and its non-adoption are retained; the source continues with the MLP representation because the shipping resample-path saving is too small to justify migration.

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
- Reconstructed visuals:
  - `sources/markdown/images/visibility_vrs__pipeline_reconstructed_ja.svg`
  - `sources/markdown/images/visibility_vrs__quad_utilization_reconstructed_ja.svg`
  - `sources/markdown/images/visibility_vrs__leading_vertex_reconstructed_ja.svg`
  - `sources/markdown/images/visibility_vrs__performance_reconstructed_ja.svg`
  - `sources/markdown/images/visibility_vrs__sparse_oit_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-006`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal SourceData: **Synced / read-back verified**
- KnowledgePortal Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #006 preservation totals

- normalized: **27**
- merged-with-adjacent: **51**
- visual-preserved: **106**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **185 / 185**

## Legacy #006 fidelity notes

- Quad-utilization mental model retained: large ~1x / ~10-pixel ~2x / 1-pixel 4x.
- Source-authored discrepancy retained: slide 26 = **3.1x**, Speaker Notes = **3.2x**.
- Hardware 2×2 VRSがtiny triangleのhelper-lane costを解消しない点と、software VRSの0.25x targetを保持。
- Leading Vertex algorithm、64-tri/64-vert clusters、6-bit local-index packing、MeshOptimizer integrationを保持。
- Analytic barycentric/attribute derivativesと`SampleGrad` pathを保持。Slide 106 code imageでsource自体が見切れているsignature textは補完していない。
- Synthetic testsのlarge/tiny/tiny+VRS tablesを保持。
- GeForce 3070 / 1080p / DX12 totals: **Forward 2.47 / Deferred 1.94 / VBuffer 1x 1.67 / 2x 1.44 / 4x 1.35 / variable 1.47 ms**。
- Source-authored discrepancy retained: slide 148 lighting **0.84 ms** vs slide 153 NSIGHT-adjusted **0.70 ms**。
- Fully-variable samplingのTAA/light-change ghosting caveatを保持し、sourceが1x/2x/4x fixed patternsをreliableとする点も保持。
- Slides 159–178のSparse OIT prototypeを同一資料の一部として保持。fixed sample budget / hash packing / pass sequence / **2.00 ms at 0.25× camera screen resolution**を保持。
- Source conclusionは条件付きのまま保持し、VBufferを全hardwareで常に高速とはしていない。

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
- Reconstructed visuals:
  - `sources/markdown/images/smolder__raymarch_requirements_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__attempts_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__runtime_format_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__segments_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__integration_pipeline_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__adaptive_performance_reconstructed_ja.svg`
  - `sources/markdown/images/smolder__performance_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-007`
- AIResourceDatabase: **Synced / read-back verified**
- KnowledgePortal SourceData: **Synced / read-back verified**
- KnowledgePortal Catalog: **Synced / read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #007 preservation totals

- normalized: **28**
- merged-with-adjacent: **6**
- visual-preserved: **72**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **107 / 107**

## Legacy #007 fidelity notes

- Artist workflow / first-class volumetric goalから開始し、high-end/low-endで別contentをauthoringしない要件を保持。
- Full-lighting条件を保持: **150–200 local lights**、3-level **64×64×16 DDGI probes**、sun shadow ranges 25 m / 200 m / global up to 4 km × 4 km。
- MBOIT baselineと**224 bits/pixel** representation、16-bit momentsを試してrejectした経緯を保持。
- Attempt 1 `Volumetric Particles`を失敗案として完全に残し、software rasterization / mip flattening / complexity / shadow cost / quality / authoringの問題を保持。
- Early Smolder prototype timingとshipping performanceを混同していない。
- Custom runtime format: logical **4×4×4** bricks、16-bit indirection、**65,535 bricks/frame** limit、shipping density **4 bits/voxel**、5×5×5 stored-border detailを保持。
- Overlap segments、CuteSort、Wave64/Wave32 cooperative GI、clustered lighting、shadow culling、async-compute setupを保持。
- OIT/fog integrationはideal unified modelとshipping-oriented pragmatic pathを分離。every-step OIT resolveの**~20% sample cost**とslide 105の`full integration` future boundaryを保持。
- Quarter-resolution rendering失敗を保持し、Adaptive Sampling Groupsへ移る理由を保持。heavy smoke caseのsavingは**最大~50%**。
- Half-resolution resource mipsによるanimation memory **~80–85% reduction**とlow-end PC **6 GB VRAM** targetを保持。
- PS5-equivalent-settingsでのslides 101–103 performance tablesを全列保持し、async shadow cost excluded条件を保持。
- Shipping resultsは**450+ volumes**、Series S / Steam Deck / GTX1660 / RX5700等を保持。Speaker NotesがSwitch 2 shippingを主張していない境界を保持。
- Slide 105のmissing/future listを削除せず、real-time fluid simulation、near rendering、frame streaming、full OIT/fog integration等を未実装のまま保持。

### Legacy #008 — Shipping Dynamic GI — Frostbite GIBS（Global Illumination Based on Surfels）

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Apers_Advances-s2024_Shipping-Dynamic-GI.pdf`
- Google Drive ID: `1Tox5QnuDzWDQ1Q_PVVeZSEbTv-satADk`
- Original size: **7,302,336 bytes**
- Document ID: `DOC-8F36629A52C4`
- Source Units: **67 PDF pages / 48 logical slides**
- Visual review: **67 / 67**
- Speaker Notes: **reviewed across all source pages**
- Canonical Markdown: `sources/markdown/Apers_Advances-s2024_Shipping-Dynamic-GI.md`
- Evidence: `sources/evidence/DOC-8F36629A52C4/`
- Preservation Map: `reports/source-faithful/legacy-008-gibs-preservation-map.md`
- QA: `reports/source-faithful/legacy-008-gibs-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/gibs__007_ja.svg`
  - `sources/markdown/images/gibs__029_ja.svg`
  - `sources/markdown/images/gibs__053_ja.svg`
- Catalog Resource: `RES-20260816-008`
- AIResourceDatabase Resources: **Synced / row 91 read-back verified**
- KnowledgePortal SourceData: **Synced / row 91 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3480 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #008 preservation totals

- normalized: **10**
- merged-with-adjacent: **19**
- visual-preserved: **37**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **67 / 67**

## Legacy #008 fidelity notes

- 2021 GIBS baseline **6–7 ms average**はshipping前referenceとして保持し、2024 Skate XBSXとの直接speedup比較にしていない。
- College Football 25の**130+ stadiums**、all indirect diffuse via GIBSを保持。
- Probe target **100k probes / 100 MB**、per-probe **784 B depth + 144 B irradiance + 96 B misc**を保持。
- Probe ray budget **100k rays**、最低**16 rays/update**、約**6k probe updates/frame**を保持。
- Surfel normal-basis修正、per-surfel reconstruction error bias、Probe coverage fallbackを保持。
- Static-geometry offline BLASで約**15% traversal improvement**、selective rebraidingで追加約**5%**をsource条件付きで保持。
- Ray scene simplificationはopaque/non-alpha-tested geometryとsimplified diffuse albedoであり、raster sceneと同等とはしていない。
- Primary ray **1000 m** referenceから**20 m cutoff + nearest Probe fallback**へ移る手法を保持し、fallbackがsource上明示的に**biased**である境界を保持。
- Skate baseline条件 **Xbox Series X / 1440p / no upscaling / max 200k rays / ~100k surfels / ~25k probes**を保持。
- Skate baseline table **3.20 ms**と、Offline BLAS / Rebraiding / 20m cutoff / Shadowmapを積み上げた**2.50 ms**を全component付きで保持。
- CFB25は30 Hzでdynamic/preload update、60 Hz gameplayでは**irradiance updatesをfreeze**してapply-onlyを**2 ms未満**へ収める。60 Hzをfully dynamic GIとはしていない。
- Summaryのlowest-spec budget **under 100 MB + 100k rays/frame**、Skate benchmarkのmax **200k rays/frame**、Series S entire GIBS **<500 MB**を別条件として保持。
- `What did not work out`のold ray binning、1-ray/probe double-buffer atlas、ReSTIR/stochastic apply rejectionを削除していない。

### Legacy #009 — 学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`
- Google Drive ID: `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft`
- Original size: **7,555,985 bytes**
- Document ID: `DOC-927F89DA3F32`
- Source Units: **69 PDF pages**
- Visual review: **69 / 69**
- Speaker Notes: **not separately present in source PDF**
- Canonical Markdown: `sources/markdown/CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.md`
- Evidence: `sources/evidence/DOC-927F89DA3F32/`
- Preservation Map: `reports/source-faithful/legacy-009-gakumas-preservation-map.md`
- QA: `reports/source-faithful/legacy-009-gakumas-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/gakumas__015_ja.svg`
  - `sources/markdown/images/gakumas__026_ja.svg`
  - `sources/markdown/images/gakumas__037_ja.svg`
- Catalog Resource: `RES-20260726-001` (**existing Resource ID updated in place; no duplicate created**)
- AIResourceDatabase Resources: **Synced / row 67 read-back verified**
- KnowledgePortal SourceData: **Synced / row 67 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3481 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #009 preservation totals

- normalized: **14**
- merged-with-adjacent: **10**
- visual-preserved: **44**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **69 / 69**

## Legacy #009 fidelity notes

- Release-time environment **Unity 2022.3.21f1 / URP 14.0.10 / Android Vulkan / iOS Metal iOS GPU Family4**をそのまま保持。
- **1 character 60k polygons / scene 1M polygons**、重い3Dをdownscale+FSR、さらに重い処理を**1/4 resolution**へ落とす方針を保持。
- Tile-based DeferredのRenderPass/SubPass/Attachments/`LOAD_FRAMEBUFFER_INPUT`、Memoryless、render-target aggregate **256bit**制約を保持。
- Opaque Deferred / Transparent Forward+ / Character Forwardというhybrid splitを保持。
- DepthID `R8G8B8A8_UNorm`、GBuffer0/1 Memoryless、GBuffer2 `R16G16B16A16_SFloat`、GBuffer3/4 `B10G11R11_UFloatPack32`を保持。
- Actor Forward段階でGBuffer2をMotionVector/Depth/MaterialID、GBuffer4をEmission出力へ再利用する構成を保持。
- Heavy transparentは**1/4 resolution**。TAAはVariance Clipping、material bit **2:ExcludeTAA / 4:NoJitter**を保持。
- ReflectionはHi-Z SSR + actor PlanarReflection + ReflectionProbeのhybrid。CharacterをSSR sourceから除外してartifactを減らす代わりにSSRへactorが映らなくなるtrade-offを保持。
- Scene約**280 Unity lights**、screen内**32**、overlap target約**4**、Monitor-driven Decal Light約**110**を保持。
- p.64-65のiOS/Android/Pixel/Xperia問題は講演時点のproduction observationとして保持し、現在の全端末へ一般化しない。
- Appendixのactor path **Deferred → Forward+ → Forward + light limit**、FSRはSource experienceとしてFXAAよりhigh-quality TAAとの組み合わせが有効だったという経緯を保持。

### Legacy #010 — FrostbiteにおけるSeracによる柔軟で拡張可能なShader Authoring

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.pptx`
- Google Drive ID: `1bVURJft8uAdp6aCq9ueeHYAsyVfwkKwm`
- Original size: **80,261,554 bytes**
- Document ID: `DOC-50BDA8FCAB35`
- Source Units: **56 PPTX slides**
- Visual review: **56 / 56**
- Speaker Notes: **56 / 56 checked; 51 substantive**
- Canonical Markdown: `sources/markdown/Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.md`
- Evidence: `sources/evidence/DOC-50BDA8FCAB35/`
- Preservation Map: `reports/source-faithful/legacy-010-serac-preservation-map.md`
- QA: `reports/source-faithful/legacy-010-serac-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/serac__029_ja.svg`
  - `sources/markdown/images/serac__038_ja.svg`
  - `sources/markdown/images/serac__047_ja.svg`
- Catalog Resource: `RES-20260816-010`
- AIResourceDatabase Resources: **Synced / row 92 read-back verified**
- KnowledgePortal SourceData: **Synced / row 92 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3482 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #010 preservation totals

- normalized: **24**
- merged-with-adjacent: **15**
- visual-preserved: **16**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **56 / 56**

## Legacy #010 fidelity notes

- Frostbiteが異なるAAA title / platform / rendering requirementを扱うため、one-size-fits-allではなくshader-side extensibilityが必要というSource framingを保持。
- HLSL at scaleのglobal definitions、centralized cbuffer/interpolator、string/register binding、CPU dispatchとの型付きlink不足、node graph integration不足を保持。
- 旧C++ code-generation pathのcode-printing-code / endless if-switch / hardcoded enum / slow iterationという問題を削除していない。
- Spire / TFXをinspirationとして保持し、約**180,000 lines of HLSL**を全面rewriteしないことがSerac導入の重要条件だった点を保持。
- Serac開始時期は**early 2018**。
- component / technique / export / DAG / Domain、DXC low-level **clang API**によるHLSL AST解析をSource順に保持。
- Component Replacementはruntime virtual dispatchではなくgenerated HLSLのreference type replacementであり、**1 interface implementation / shader permutation**という制約を保持。
- Speaker Notesの**130+ overridden components/interfaces**、**30+ GI-related interfaces**をSource-era production factとして保持。
- `extern` domainによるdata locality、backend cbuffer packing、type-safe C++ binding generation、automatic interpolation / float4 packingを保持。
- Serac function→node graph node、node graph→Serac interface implementationという双方向integrationを保持。
- Battlefield 2042のlimited shipping use、旧C++ generated pathのport、handwritten pure-HLSL shadersが全てport済みではない境界を保持。
- Source自身のnegative findingsを保持: componentはstateful classではない、fake virtual self-callはoverrideへredispatchしない、auto-interpolationはvaryingを増やし得る、generated HLSLがverbose。
- Bonus slidesのcustom culling / AST usage analysisを省略せず、full compiler approachがtoo slowで削除されsimple systemが**99% of cases**で十分というSource記述を保持。
- SourceはSeracを**Frostbite-specific solution, not a general solution**と明示しており、その境界を維持。

### Legacy #011 — Physically Based and Unified Volumetric Rendering in Frostbite

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Frostbite PB and unified volumetrics.pdf`
- Google Drive ID: `1E2HT57uLj3v6Fghj2_4odWqII3uIOJWB`
- Original size: **6,934,939 bytes**
- Document ID: `DOC-FD9778E67484`
- Source Units: **57 PDF pages**
- Visual review: **57 / 57**
- Speaker Notes: **not separately present in source PDF**
- Canonical Markdown: `sources/markdown/Frostbite PB and unified volumetrics__PDF.md`
- Evidence: `sources/evidence/DOC-FD9778E67484/`
- Preservation Map: `reports/source-faithful/legacy-011-frostbite-volumetrics-preservation-map.md`
- QA: `reports/source-faithful/legacy-011-frostbite-volumetrics-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/frostbite_vol__012_ja.svg`
  - `sources/markdown/images/frostbite_vol__016_ja.svg`
  - `sources/markdown/images/frostbite_vol__036_ja.svg`
  - `sources/markdown/images/frostbite_vol__053_ja.svg`
- Catalog Resource: `RES-20260716-009` (**existing Resource ID updated in place; no duplicate created**)
- AIResourceDatabase Resources: **Synced / row 36 read-back verified**
- KnowledgePortal SourceData: **Synced / row 36 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3483 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #011 preservation totals

- normalized: **20**
- merged-with-adjacent: **3**
- visual-preserved: **33**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **57 / 57**

## Legacy #011 fidelity notes

- Sourceのvolumetric frameworkを、**PBR participating-media parameters → Froxel/V-Buffer → light scattering → temporal integration → analytic final integration → volumetric shadow maps → particle voxelization**の順で保持。
- Froxel gridのSource default **8×8 volume tiles / 64 depth slices**と、既存Frostbite tiled lightingの**16×16 light tiles**再利用を保持。
- V-Bufferは**RGBA16F ×2**、scattering/transmittance outputも`RGBA16F`。wavelength-independent extinctionやsingle averaged phase `g`というSource時点の制約を保持。
- Temporal integrationはHalton jitter、history reprojection、**5% current blend**を保持する一方、animated material / moving light trailを未解決問題として残す。
- p.28の単純accumulationをSource自身が**Wrong**としている点を残し、p.29のtransmittanceに対する解析積分へ修正する流れを保持。
- PS4 / 900p / 64 depth slicesの性能は条件付きで保持: **8×8 total 2.95 ms / 16×16 total 0.83 ms**。8×8 scatteringはlocal 1.1 ms + sun 0.5 ms + temporal 0.4 ms。
- Volumetric Shadow Mapsは**3-level frustum-oriented clip-map**、3D transmittance textureとして保持。
- PS4 shadow測定: `32^3` VSM ray marchでspot **0.04 ms** / point **0.14 ms**、1k particle voxelization default **0.03 ms** / high **0.25 ms**。
- Bonus slidesを削除せず、particle extinction `1.0f → 2048u`、`InterlockedAdd`、UINT→Float16変換、trilinear/default・sphere/high quality、extinction-conservative normalizationまで保持。
- 2015年のproduction/future claimを現在のFrostbiteへ一般化せず、Source-era factとして境界を維持。

### Legacy #012 — Physically-Based & Unified Volumetric Rendering in Frostbite（PPTX / Speaker Notes版）

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `Frostbite PB and unified volumetrics.pptx`
- Google Drive ID: `1OkbS7E0wkly1drrra9afwBK1Zco8bT_k`
- Original size: **161,581,047 bytes**
- Document ID: `DOC-A8BE92FD5EEA`
- Source Units: **57 PPTX slides**
- Visual review: **57 / 57**
- Speaker Notes: **57 / 57 checked; 52 substantive**
- Canonical Markdown: `sources/markdown/Frostbite PB and unified volumetrics__PPTX.md`
- Evidence: `sources/evidence/DOC-A8BE92FD5EEA/`
- Preservation Map: `reports/source-faithful/legacy-012-frostbite-volumetrics-pptx-preservation-map.md`
- QA: `reports/source-faithful/legacy-012-frostbite-volumetrics-pptx-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/frostbite_vol_pptx__012_ja.svg`
  - `sources/markdown/images/frostbite_vol_pptx__023_ja.svg`
  - `sources/markdown/images/frostbite_vol_pptx__029_ja.svg`
  - `sources/markdown/images/frostbite_vol_pptx__036_ja.svg`
- Catalog Resource: `RES-20260816-012`
- AIResourceDatabase Resources: **Synced / row 93 read-back verified**
- KnowledgePortal SourceData: **Synced / row 93 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3484 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #012 preservation totals

- normalized: **27**
- merged-with-adjacent: **3**
- visual-preserved: **26**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **57 / 57**

## Legacy #012 fidelity notes

- PDF版と同じ57-slide sequenceだが、PPTX固有のSpeaker Notesを独立Source情報として保持し、**52 / 57 slides**にある実質的Notesを本文へ統合。
- Froxel default **8×8 / 64 slices**、既存light tiles **16×16**とlight-list cullingを再利用する設計理由を保持。
- Slide 12 Notesのmemory目安 **720p 160×90×64 ≈7 MB / 1080p 240×135×64 ≈15 MB per RGBA16F texture**をNotes由来として保持。
- V-Buffer **RGBA16F ×2**、single-lobe HG、wavelength-independent extinctionというSource-era制約を保持。
- Extinctionをtransmittanceではなく保持する理由を、linear accumulation / temporal integration / final analytic integrationの観点からNotesどおり保持。
- TemporalはHalton jitter、同期jitter、history reprojection、**5% current blend**を保持し、moving/intersecting volumeのdeep-compositing問題とmoving-light trailを未解決として残す。
- Slide 28の`Wrong`を消さず、Slide 29の `∫₀ᴰ exp(-σt x) S dx = (S - S exp(-σt D))/σt` への修正理由を保持。
- PS4 / 900p / 64 slicesのSource表 **2.95 ms (8×8) / 0.83 ms (16×16)** と8×8 breakdownを保持。
- VSMは3-level clip-map、world-space snapping、atlas binding、Bonusの32³/48³ debugとAmanatides & Woo traversalまで保持。
- Particle voxelizationは`1.0f → 2048u`、`InterlockedAdd`、UINT→Float16、extinction-conservative normalizationまで保持。
- 2015年当時のperformance / production / future claimを現在のengineへ一般化していない。

### Legacy #013 — Speeding up Path Tracing via ORCA

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `ORCA Siggraph r3.4_ Advances.pptx`
- Google Drive ID: `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx`
- Original size: **446,946,351 bytes**
- Document ID: `DOC-42A5A174297D`
- Source Units: **59 PPTX slides**
- Visual review: **59 / 59**
- Speaker Notes: **56 Notes relations / 49 substantive**
- Embedded videos reviewed: **slides 10 / 11 / 39 / 42 / 51**
- Canonical Markdown: `sources/markdown/ORCA Siggraph r3.4_ Advances.md`
- Evidence: `sources/evidence/DOC-42A5A174297D/`
- Preservation Map: `reports/source-faithful/legacy-013-orca-preservation-map.md`
- QA: `reports/source-faithful/legacy-013-orca-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/orca__pipeline_reconstructed_ja.svg`
  - `sources/markdown/images/orca__voxel_hierarchy_reconstructed_ja.svg`
  - `sources/markdown/images/orca__sparse_reconstruction_reconstructed_ja.svg`
  - `sources/markdown/images/orca__performance_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-013`
- AIResourceDatabase Resources: **Synced / row 94 read-back verified**
- KnowledgePortal SourceData: **Synced / row 94 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3485 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #013 preservation totals

- normalized: **30**
- merged-with-adjacent: **11**
- visual-preserved: **17**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **59 / 59**

## Legacy #013 fidelity notes

- Sourceの`Path Tracing`はprimary-view direct lightingではなく、G-Buffer/direct primaryを別経路にした**indirect lighting path tracing**を主対象として保持。
- RayMachine/TSSの8×8 texel patchとindirect rayのincoherence、worst-case **64:1 overshading**をORCAへ至る失敗・動機として保持。
- GPU HashMapはmap-address hash + checksum hash + linear probingを保持し、better hashingとmemory coherenceのtrade-offも削除していない。
- first-hit radianceを複数voxel scaleへ登録し、**16.16 fixed-point atomic accumulation**でcoarse levelへdownrezするmulti-scale hierarchyを保持。
- sparse full pathとreconstruction pathを分離し、default cacheは**毎frameゼロから再構築**。cache missのSource内表現差 `<1–2%` vs Notes `rarely >1%`を調停せず保持。
- Xbox Series X / 1536×864 / PT part only: baseline **14.2 ms**、Basic Sparse **5.035 ms**、Heuristics 1 **6.488 ms**、Heuristics 2 **10.639 ms**、fixed-budget Balanced **7.26 ms**を各pass付きで保持。
- specular heuristicによるview-dependent path増加を問題として残し、desired probabilityのglobal rescaleで約84k pathへ戻すfixed-budget approachを保持。
- optional temporal variance scoringはdefault ORCA要件へ昇格させず、history-free cacheとの境界を維持。
- F1 / PS5 Pro tableはSource条件付きで保持: frame **52.45 ms → 21.75 ms (1080p) → 14.31 ms (864p)**。SourceがORCAを**WIP**とし、F1 shippingを保証していない点を明示。
- FAQ slides 57–59を削除せず、direction quantization **4 bits ×2 = 256 slots**、SHARC **4%** vs ORCA **6.25%** seed、**64% double-duty**、SHARC 10-bounce/long-term vs ORCA 4-bounce/instantaneousの役割分離を保持。
- 未検証・out-of-scope案（voxel-size-dependent direction quantization、RIS candidate selection、SHARCを外した10-bounce ORCA）を確定仕様へ変換していない。

### Legacy #014 — Hemispherical Lighting Insights — Call of Duty Production Lessons

- Status: `DONE_SOURCE_FAITHFUL`
- Primary Source: `SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`
- Google Drive ID: `1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw`
- Original size: **49,258,808 bytes**
- Document ID: `DOC-4C1CB072B916`
- Source Units: **66 PDF pages**
- Visual review: **66 / 66**
- Presenter narration: **embedded in PDF page layout; no separate notes stream**
- Canonical Markdown: `sources/markdown/SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.md`
- Evidence: `sources/evidence/DOC-4C1CB072B916/`
- Preservation Map: `reports/source-faithful/legacy-014-hemispheres-preservation-map.md`
- QA: `reports/source-faithful/legacy-014-hemispheres-qa.md`
- Reconstructed visuals:
  - `sources/markdown/images/hemisphere__hhd_model_reconstructed_ja.svg`
  - `sources/markdown/images/hemisphere__least_squares_reconstructed_ja.svg`
  - `sources/markdown/images/hemisphere__sh_occlusion_reconstructed_ja.svg`
  - `sources/markdown/images/hemisphere__ao_cone_reconstructed_ja.svg`
- Catalog Resource: `RES-20260816-014`
- AIResourceDatabase Resources: **Synced / row 95 read-back verified**
- KnowledgePortal SourceData: **Synced / row 95 read-back verified**
- KnowledgePortal Catalog: **Synced / row 3486 read-back verified**
- Gates: **8 / 8 CLOSED**

## Legacy #014 preservation totals

- normalized: **32**
- merged-with-adjacent: **3**
- visual-preserved: **30**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **66 / 66**

## Legacy #014 fidelity notes

- Call of Dutyのsecondary diffuse lightingをlightmaps / light grid / surface probesで構成するSource framingと、mobile〜current-gen〜high-end PCへscaleするproduction contextを保持。
- AHD `Ca + max(n·d,0)Cd`のnonlinear interpolation問題からIrradZへ移る流れを保持し、IrradZ block encoding **2.5 bytes/texel**をSource値として記録。
- constant ambient radianceのoptimal AHDが`Ca=1/2, Cd=1/2, d=nv`のhemisphere lightになる点と、ambient + off-axis directionalではAHDに**No exact solution**である点を保持。
- HHDはambientをhemisphere termへ置換し、IrradZ `Iz / wa / d`を再利用する。self-bounce approximationもSource範囲で保持。
- hemispherical Gram matrixによる例は **RMSE 0.0473464 → 0.0165971**。searched direction + hemisphere errorのRGB RMSE **1.514 / 1.805 / 1.597** vs旧 **3.795 / 4.874 / 5.159**を保持。
- AHD/HHD 5-probe comparisonはmixedであり、HHDを常に低errorとはしていない。production上の主要利点は**HHD → linear SH → blend → HHD**のlightset blending。
- quadratic SH full rotationのSource記載 **57 multiplications/FMAs [Hable14]**と、oriented quadratic→linear multiplyで回避するlow-end HHD / high-end HLSH pathを保持。
- Runtime AOをvisibility coneとして扱い、`cos(alpha)=(1-visibility)/cos(theta)`からcone Gramへ一般化する流れを保持。HLSH cone multiplyはapproximationで、cone centreがhemisphere normalから離れるほどaccuracyが下がる境界を保持。
- p.65 Q&Aのみ`omitted-with-reason`。p.66 Referencesはsource citation contextとしてaccount済み。

## Progress

- Total documents: **82**
- Completed: **14**
- Pending: **68**
- Closed Gate Units: **112 / 656**
- Legacy: **14 / 28**
- CEDEC 2026: **0 / 54**

## Batch status

| Batch | Collection | Range | Status | Done | Next |
|---|---|---|---|---:|---|
| L01 | Legacy | 001-003 | DONE | 3/3 | — |
| L02 | Legacy | 004-006 | DONE | 3/3 | — |
| L03 | Legacy | 007-009 | DONE | 3/3 | — |
| L04 | Legacy | 010-012 | DONE | 3/3 | — |
| L05 | Legacy | 013-015 | ACTIVE | 2/3 | #015 FAST AS HELL — idTech 8 GI |
| L06-L10 | Legacy | 016-028 | TODO | 0 | after L05 |
| C01-C18 | CEDEC 2026 | 001-054 | TODO | 0 | after Legacy |

## Next Primary Source — Legacy #015

**FAST AS HELL — idTech 8 Global Illumination**

- Original: `SOUSA_SIGGRAPH_2025_Final.pptx`
- Google Drive ID: `1caexXCgoO1zDddHUl8bPsrsr5LNdIYa5`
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