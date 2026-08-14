# Knowledge Rebuild Master Worklog

> Baseline reset: 2026-08-13  
> Recovery reconciliation: 2026-08-14  
> Resume QA: 2026-08-14  
> Scope: `sources/markdown/*.md` のHuman Knowledge Note **82件を全件再作成**する。  
> Current verified completion: **35 / 82 DONE**。  
> Remaining unfinished: **47 / 82**。

## 正本とBacklog

- Legacy 28件: `catalog/rebuild-backlog-legacy.json`
- CEDEC 2026 54件: `catalog/rebuild-backlog-cedec2026.json`
- Source Registry / Original / Evidence Workspace / Skillsは削除しない。
- Backlog JSONは**対象を忘れないためのread-only台帳**。完成したHuman Noteの公開Catalogは`catalog/documents*.json`へ再登録する。
- Legacy完成分は`catalog/documents.json`、CEDEC 2026完成分は`catalog/documents-cedec2026.json`へ登録する。現時点の公開対象は **35件**。

## 2026-08-14 Recovery reconciliation

手動Recoveryで11件のMarkdown本文・関連Figureが`main`へ戻ったあと、Repository stateを次のように整理した。

- Legacy 01-08はRecovery時点でDONEを確認し、Catalog / Metaへ再登録した。
- Legacy 09（学園アイドルマスター）、Legacy 10（Serac）、Legacy 11（Frostbite Volumetrics PDF）は成果物を保持したままRecovered WIPとして扱い、停止したAgent実行の完了宣言は信用せず再QA対象にした。
- Visibility VRS / GIBS / Frostbite VolumetricsのRepresentation Decisionが旧Figure pathを指していた箇所は、現在のMarkdownで実際に使用するArtifactへ整合させた。
- CEDEC 2026 54件はRecovery対象外。`catalog/documents-cedec2026.json`は未Publishのまま維持する。

## 2026-08-14 Resume QA — Legacy 09-11

Google DriveのPrimary Sourceと、`main`に救出済みのKnowledge Note / Evidence Workspace / Figureを再照合した。

- **Legacy 09 / 学園アイドルマスター**: Google Drive原本PDF `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft` と、既存Evidence `DOC-3FBC83135073` を再確認。Tile-based Deferred、Hybrid Rendering、GBuffer lifetime、SSR / Planar、TAA / FSR、Monitor / Decal Light、device-specific failureのCritical Factに矛盾なし。
- **Legacy 10 / Serac**: Google Drive原本PPTX `1bVURJft8uAdp6aCq9ueeHYAsyVfwkKwm` と、既存Evidence `DOC-E987BF5DBF03` を再確認。HLSL at Scale、旧C++ generator failure、Spire / TFX、DAG / Domain、DXC AST、Component Replacement、Extern、Automatic Interpolation、Node Graph、Production constraintsのCritical Factに矛盾なし。
- **Legacy 11 / Frostbite Volumetrics PDF**: Google Drive原本PDF `1E2HT57uLj3v6Fghj2_4odWqII3uIOJWB` と、既存Evidence `DOC-3647B41168E7` を再確認。Froxel / V-Buffer、Temporal Integration、energy-conservative accumulation、PS4 performance、volumetric shadow、particle voxelization、Future WorkのCritical Factに矛盾なし。
- 3資料とも`<!-- KNOWLEDGE_ENHANCED_V2 -->`、`source_scope`、`coverage_status`、`## この資料で分かること`、`## 情報境界`を保持する。
- Markdownで参照するlocalized SVGは`knowledge-figure-design type`と`full-redesign-v2` markerを保持していることを再確認した。
- CatalogはMarkdownで実際に表示するFigure membershipに合わせて再登録する。未使用のprovenance assetを表示Figureへ水増ししない。

この再QAによりLegacy 09-11をRecovered WIPからDONEへ昇格した。Source外の一般論やUnity 6への現在適用可否をSource Factへ混ぜない。

## 2026-08-14 Legacy 12 — Frostbite Volumetrics PPTX / Speaker Notes

Legacy 12は、同名PDF版を単純複製せず、Google Drive原本PPTX `1OkbS7E0wkly1drrra9afwBK1Zco8bT_k` の本文とSpeaker NotesをPrimary SourceとしてV2 Noteを再作成した。

- Evidence Workspace: `DOC-7E8B968F5D91`。
- Speaker Notesで確認できるImplementation Contextを中心に再構成した。特に、Material / Lighting分離、8x8 / 64-slice Froxel、720p約7MB・1080p約15MB per RGBA16F texture、V-Buffer、tiled light-list reuse、5% current Temporal EMA、解析積分、PS4 performanceを保持した。
- Temporal trail、moving light / material、reflection view、graph material等の未解決項目を実装済みへ昇格しない。
- Sun / Particle用Fourier Opacity MapsはSource自身がnon-unified special caseと説明しているため、Unified frameworkの例外として明示した。
- Existing V2 FigureをRepresentation Decisionに従って再利用し、同一内容のFigureを無駄に複製しない。PPTX Noteで新たにCatalog表示対象となるFigureは`frostbite_vol__012_ja.svg`、`__016_ja.svg`、`__021_ja.svg`、`__035_ja.svg`。Volumetric Shadow ArchitectureはPDF Noteと共有する。
- `representation.json`の旧`integration → __035`対応は不正確だったため、IntegrationはCode / Equation + Prose、`__035`はPerformance Chartへ役割を修正した。

Legacy 12を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 13 — ORCA / Online Radiance Cache Acceleration

Legacy 13はGoogle Drive原本PPTX `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx` の本文とSpeaker Notesを再確認し、旧Evidence `DOC-03C63F025BC3` を参考にしつつHuman Knowledge Note V2を新規再作成した。

- 講演内のPath Tracingはprimary direct lightingを含む完全all-ray pipelineではなく、主にindirect path部分を対象とする境界を明記した。
- RayMachineのTexture Space Cacheで起きたsingle-texel patch allocation / overshadingから、World-space GPU HashMapへ移るDecision Trailを保持した。
- Multi-scale Voxel Radiance Cache、Sparse / Reconstruction pixel分離、first-hit-only cache、毎frame rebuildというORCAの中核を整理した。
- Specular heuristicでqualityを戻すとpath countがcontent依存で増えるFailureと、Global Path Budgetによるrenormalizationを別Clusterとして保持した。
- Source代表値はXbox Series X / 1536×864のPT部分として、Baseline 14.2 ms、Basic ORCA 5.035 ms、Sparse path約82,944、Specular heuristic適用例6.488 ms、budget balancing後約84k pathsを条件付きで記載した。
- Figureは既存の`orca__hierarchy_reconstructed_ja.svg`、`orca__sparse_reconstruction_reconstructed_ja.svg`、`orca__performance_reconstructed_ja.svg`を再QAして採用。3枚とも`knowledge-figure-design`のtype markerと`full-redesign-v2` markerを保持する。
- Source外の一般的なRadiance Cache推奨や、他GPUでのspeedup保証は追加しない。

Legacy 13を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 14 — Hemispherical Lighting Insights

Legacy 14はGoogle Drive原本`SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf`（`1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw`）のSlide TextとPresentation NotesをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-1A8C78435C4E`。旧5 Evidence Unitを再レビューし、Baked Lighting topology / IrradZ / HHD / Hemispherical fit / Runtime blending / SH hemisphere multiply / Cone occlusionの7 Unitへ再構成した。
- AHDのnonlinear parameter blendingでIrradZがOvershootするFailureと、`Iz`をInvariantとして保持するIrradZ Encodingを分離して整理した。
- SourceのProduction Format例として`2.5 bytes / texel`を保持し、一般的なDirectional Lightmap容量へ拡張しない。
- HHDはConstant AmbientをHemisphere Lightへ置換し、Surface self-bounce近似とruntime Lightset blendingの双方を同じDirectional Modelで扱う流れとして整理した。
- SH FitではSphere全体ではなくUpper HemisphereをError Domainにし、Source例のRMSE `0.0473464 → 0.0165971`をReference Caseとして条件付きで保持した。Highlight DirectionはGolden Section Searchで求める。
- Dynamic Object向けProbe SHではLower HemisphereからのLight LeakをFailureとして保持し、Low-endのVertex HHDとHigher-endのPixel HLSHを別Performance Tierとして記録した。
- Runtime AOはScalar multiplyではなくNormal-centered Visibility ConeとしてSHへ適用する。Cone centerがNormalから外れるとHLSH approximation accuracyが低下するSource boundaryも明記した。
- Figureは既存の`hemisphere__017_ja.svg`、`hemisphere__026_ja.svg`、`hemisphere__061_ja.svg`を再QAして採用。3枚とも`knowledge-figure-design` type markerと`full-redesign-v2` generation markerを保持する。

Legacy 14を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 15 — FAST AS HELL / idTech 8 Global Illumination

Legacy 15はGoogle Drive原本PPTX `1caexXCgoO1zDddHUl8bPsrsr5LNdIYa5` の本文とSpeaker NotesをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-7AC1381980A0`。旧5 Evidence Unitを再レビューし、Precompute scale failure / RT visibility architecture / Cascaded Light Grid / Packed visibility hit / World Radiance Cache / Irradiance Volume / Final Gather & reconstruction / Complementary paths / Shipping performanceの9 Unitへ再構成した。
- idTech 7のPath-Traced LightmapをDOOM The Dark Ages規模へそのまま拡大したRough Estimateと、実測Shipping値を混同しないようSource boundaryを分離した。
- Hardware RTはFull pixel shadingではなくVisibility Toolとして扱い、Hitを128-bit packetへ保存してMaterial / LightingをWorld Radiance Cacheへ集約するDecision Trailを保持した。
- Cascaded Light Gridは16^3×8、Irradiance Volumeは16^3×6、Local Volumeは10^3、Probe raysは64/32/16というSource構成を条件付きで保持した。これらを一般的な最適値へ昇格しない。
- World Radiance Cacheは約25cm^3 quantization + LOD、約14MB、約20k active entries/frameというSource例を保持し、N-frame reuseとPrevious-frame Irradianceによるmultiple bounceを整理した。
- Final Gatherは1 ray/pixelでも0 shadingとし、Screen-space / Radiance Cache / Irradiance Volume lookupへ限定する点を中核として記録した。
- Shipping hotspotのSeries S / Series X / PS5 / PS5 Pro / PC値は特定Capture条件として保持し、Async effective costとSerial Totalを分離した。
- 旧Representation DecisionはFigure roleがずれており、`idtech8_gi__019_ja.svg`をLight GridではなくRadiance Cache、`__020_ja.svg`をIrradiance Volume、`__031_ja.svg`をShipping Performanceへ再整合した。
- Figureは既存の`idtech8_gi__011_ja.svg`、`__019_ja.svg`、`__020_ja.svg`、`__031_ja.svg`を再QAして採用。すべて`knowledge-figure-design` type markerと`full-redesign-v2` markerを保持する。

Legacy 15を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 16 — Strand-based Hair and Fur in Indiana Jones and the Great Circle

Legacy 16はGoogle Drive原本PPTX `1EcWb7hDcGdfLmeooDze7yFad3KvTzKKz` の本文とSpeaker NotesをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-E10B437D456F`。旧5 Evidence Unitを再レビューし、Production requirement / LOD & workload bounds / Simulation-Skinning-Culling / Software Raster & Visibility Atlas / Wave divergence & cache locality / Shading & self-visibility / Precomputed visibility × LOD failure / Composition & Motion / Shipping performance & memoryの9 Unitへ再構成した。
- 60 FPS target、Min-spec worst case約2 msというRequirementと、PrototypeのSeries X `8.4 ms Cull+Raster + 2.6 ms Shade+Compose`を別段階として保持した。PrototypeからShippingへの単純speedup ratioへ変換しない。
- LODはHigh 65k / Low 32k strands per asset、2000 segments / 64×64 tile、全Hair 2 million segmentsというSource上限を条件付きで記録し、一般的な最適値へ昇格しない。
- Hair segmentがpixelより細いこととAsync Computeへの移行を理由にConservative Software Rasterizerを採用し、Front 3 layers + additive coverage、22-bit segment index + 10-bit model-local depth、64×64 Tile Atlasへ分解した。
- Loop flattening / Wave専用LDS Pixel Request Stack / screen-space counting sort / strand-natural orderへの再sortを、DivergenceとL2 localityの別問題として整理した。Source例の`<100 µs` sortやRaster shader約2倍も特定条件として保持した。
- Marschner R/TT/TRTのPer-vertex shadingではSelf-shadowingをCriticalとし、Deep Opacity Maps / Density Volume Raymarch / Stochastic Visibility Probeの不採用理由と、Short / relatively static groomを利用したOffline Software Ray TracingのShipping判断を保持した。
- Precomputed VisibilityはStrong Windでartifactが出るほか、Continuous Strand LODで削除済みStrandのOcclusionがGhostとして残るFailureを明記した。SourceがFixed-step LODやDynamic Hair最適化を将来課題としている点を隠さない。
- CompositionはHair ModelごとのCamera-facing Quadを他のBlended GeometryとBack-to-frontに処理し、Front 3 samples + total coverageからMissing Radianceを再構成する。Perfect OITではなくDepth bias / Manual tweakが残る。
- Async無効時平均shotのSerial TotalはSeries S 2.39 ms / Series X 1.94 ms / PS5 1.95 ms / PS5 Pro 1.64 ms。Async overlapは平均約0.5 msを隠したSource例として保持した。
- Series S / Low PCのcontent-independent allocation 131 MB、Asset geometry streaming未実装、Dynamic Hairの追加最適化というSourceのMemory / Future Workも保持した。
- Figureは既存の`hair__pipeline_reconstructed_ja.svg`、`hair__visibility_wave_reconstructed_ja.svg`、`hair__performance_reconstructed_ja.svg`を再QAして採用。3枚とも`knowledge-figure-design` type markerと`full-redesign-v2` markerを保持する。

Legacy 16を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 17 — Concurrent Binary Trees V2

Legacy 17はGoogle Drive原本PDF `1ra0PbNCNcUl7xj2NKkwrQwbzN4BnzRrV` とDrive上のSource-derived Note `1qqf7WCGXMPlv6YAzVfOgW2VnPpGsG1NV`を突合し、Human Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-D992E586A541`。旧6 Unitを再レビューし、Scale boundary / CBT Memory Pool / Crack-free Bisection / Compact Tree / Memory Booking / Parallel Update / Single Representation boundary / Performance & Footprintを8 Evidenceへ拡張した。
- Source ContributionはData GenerationではなくTriangulation / Rendering側に限定し、Planet-scaleでFull-resolution GeometryをMaterializeできないことを出発点として明記した。
- CBTを`Bitfield + Sum-Reduction Tree`のSparse GPU Memory Poolとして整理し、Root active count、n-th active/inactive search、Allocation / Deallocationを本文へ厚めに残した。
- Bisector / heapID / Neighbor propagationをTopology correctnessとして扱い、Split数だけでなくPropagationに必要なWorst-case capacityをMemory Bookingする理由を分離した。
- 128K CBTをAtomic / Thread / Virtual / Raw Bitfieldへ分けるCompact representationと、Groupshared約3KBというSource例を条件付きで保持した。
- 新Visual policyに従い、既存3 Figureに加えて`cbt__update_pipeline_ja.svg`を新規生成。Classify → Book → Split/Merge → Propagation → Bit Update → Reductionの同期境界を可視化した。
- PS5-level / Full HD `250+ FPS`、128K pool約7MB等はReference Caseとして保持し、一般性能へ拡張しない。

Legacy 17を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 18 — Stochastic Tile-Based Lighting

Legacy 18はGoogle Drive原本PPTX `1rpyyQc8HvaX5lStFa-YefposJjGO4xU0` と、Driveに保持されたSource-derived full note `1SXhQl4XxSkGEgc85UbGcQCFaOpoOymfy`を突合してHuman Knowledge Note V2を再作成した。原PPTXは約111.4 MBでHeavy候補のため、Legacy 19（約404.8 MB）と同一Execution Windowへ無理に含めなかった。

- Evidence Workspace: `DOC-4E3F45D3C46F`。旧5 UnitのEvidenceを、UGC / Mobile constraint、Tiled Deferred / ReSTIR failure、Big Tile、Small Tile、Deferred Shadow、TAA、Performance、Mobile Data Layoutの8 Evidenceへ拡張した。
- 128×128 Big Tile / 16 unique candidates → Small Tile 1〜4 lightsという2-stage SRSを中核として、Scene Light countからFinal Lighting sample countを切り離すDecision Trailを保持した。
- Small-Tile PDFはShadow / BRDF / Materialを粗く評価し、Lambert + Blinn-Phong approximation、Positive offsetによるBias緩和など、Noise / Bias trade-offも本文から落とさない。
- ShadowをFinal Lightingから分離し、1 evaluation / 2×2 quad、8-bit shadow term、Persistent 16bpp atlas等を独立Knowledgeとして整理した。
- 新Visual policyに従い、既存Overview / Sampling / Performanceの3 Figureに加え`stb__shadow_lighting_pipeline_ja.svg`を生成。Small-Tile Sample → Deferred Shadow → Lighting → TAAのData Flowを追加した。
- Device performance値はAdreno 610 / 830 / RTX 4070 laptop等のSource test caseとして条件付きで保持し、Universal budgetへ一般化しない。

Legacy 18を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 19 — Real-Time SSS / Hybrid ReSTIR Path Tracing + Diffusion

Legacy 19はGoogle Drive原本PPTX `1rYjv2_KuwqYUyqVdO9EdtxO7OTTOxybs` の本文・Speaker Notesと、Drive上のSource-derived Note `1ugqNXir409xzNmocjsRyEGx9Pg1Yl3Gp`を突合してHuman Knowledge Note V2を再作成した。原PPTXは約404.8 MBのExtreme候補だったため、このExecution WindowはLegacy 19単独へ縮小した。

- Evidence Workspace: `DOC-E5027A739171`。旧5 Evidenceを、Diffusion Geometry Failure / Hybrid Scatter-order Decomposition / Truncated Single-scatter Sampling / Double-count Failure / Multiple-only Diffusion / Geometry-aware Blend / ReSTIR Transmission Direction / Performance / Layered-material Limitationの9 Evidenceへ拡張した。
- Diffusion ProfileのSemi-infinite / Flat assumptionと、Thin / Curved Geometry・大きなMean Free PathでのFailureを出発点として整理した。
- Zero / Single ScatterはRay-based、Higher-order Multiple ScatterはDiffusionという役割分担を明示し、Random Walk全部をRealtime化するのではなく誤差が目立つOrderへRay Budgetを集中する設計として記述した。
- Entry後にBoundary distanceを取得してExponential samplingを`[0,d0]`へRenormalizeするSingle-scattering Routineを独立Cluster化した。
- Explicit Single + Full BurleyでSingle ScatterをDouble CountするFailureを保持し、`Multiple-only = Full Burley - Single Profile`というEnergy Accountingへ分離した。
- ReSTIRはMany-lightそのものではなくTransmission Direction Samplingへ適用。Boundary TermをRIS targetにし、Temporal reuse + screen-space 3×3 Spatial reuse、Source上1 boundary-term sample / 1 extra ray per frameという条件を保持した。
- PerformanceはRTX 5090 / 1080p / DLAA / 13.74M triangles / kernel 2.38 ms / SSS vertex 4 ray casts / 2 shadow raysというSource SceneのReference Caseとして保持し、Universal Budgetへ一般化しない。
- 新Visual policyを強く適用し、既存3 Figureに加えて`sss__single_scatter_routine_ja.svg`、`sss__multiple_only_profile_ja.svg`、`sss__geometry_heuristic_ja.svg`の3 Figureを新規生成。本文量は削減せず、Process / Energy Accounting / Decision Flowを補助した。
- Hybrid化後もDiffuse Transmission + Specular Reflection等のLayered MaterialではDiffusion由来のColor mismatchが残るため、Ground Truth同等とは扱わない。

Legacy 19を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 20 — Lyra / LLM Code Review Operations

Legacy 20はGoogle Drive原本PDF `1dCKTpbDYHrv9LipzJI7trBFUEXdw2Ysf` の82ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-33076D59B43A`。旧5 EvidenceをFreeform Output Failure / Structured Contract / Hallucination Confirmation Cost / Multi-Agent Debate / Interactive Feedback / Traceable Logging / CloudWatch Dashboard / Reference Quality Metricsの8 Evidenceへ拡張した。
- 初期の「1 Callで完成Markdownを生成して投稿」から、JSON Schemaを内部ContractにしApplication Templateで表示する構成への転換を保持した。
- Version3では直列のPlan / Research / Validation / Posting flowから、Security / Quality等の複数Agentによる並列Debate・合意型へ移るDecision Trailを記述した。
- Finding IDとFeedback / status / posted_at等を結び、利用者評価・除外・再Reviewを改善Dataへ戻すHuman-in-the-Loopを独立Cluster化した。
- OperationsはCloudWatch Log Group → Logs Insights → Custom Dashboardで使用頻度 / Model利用 / Error / Traceを可視化し、改善優先度を決める基盤として整理した。
- 新Visual policyに従い、既存3 Figureに`lyra__review_feedback_loop_ja.svg`、`lyra__quality_comparison_ja.svg`を追加し合計5 Figureとした。比較数値Mean 0.475 / DRA 0.560 / FPRavg 0.119はModel世代・呼び出し方式が異なるReference Caseとしてのみ表示した。

Legacy 20を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 21 — Scenario Writer AI / Dify

Legacy 21はGoogle Drive原本PDF `1g-VSA86GwGztXt8If9EQqstzJuNpEoia` の81ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-E51533733F48`。Scenario Tool Decomposition / Context Reduction / Structured Extraction / Dialogue Vocabulary / Dialect Reviewed Data / Typo Task Decomposition / Dify Boundary / Human Judgmentの8 Evidenceへ再構成した。
- Character consistencyではConfluence HTMLをBeautifulSoupでText化し、AIで必要FieldだけJSON抽出してCompact ContextへするNoise Reductionを中核にした。
- Dialogue支援では過去台詞約100行 + 独自Vocabulary約1000語を使い、完成台詞ではなく意味に近い固有語Candidate探索へProblemを限定する設計を保持した。
- DialectはRelease済み・監修済みScenarioを正解DataとしてCharacter設定と組み合わせ、Character性を考慮した候補と理由を提示するFlowとして整理した。
- Typo検出は複数観点を個別Prompt / 複数Callへ分け、難しい漢字読みを二段階化する。装飾表現や複数解釈の最終判断はHumanへ残す。
- DifyはPrototype速度を活かす一方、任意Text参照 / Knowledge移送 / 外部File / Python Module等の制約を持ち、Production版Typo ToolをAWSへ移したBoundaryを明記した。
- 新規`scenario_ai__context_reduction_pipeline_ja.svg`、`scenario_ai__dialect_human_loop_ja.svg`を追加し、既存3 Figureと合わせ5 Figureとした。

Legacy 21を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 22 — Shadowverse: Worlds Beyond Architecture Redesign

Legacy 22はGoogle Drive原本PDF `1dol8fBmky7IAbUy1YwsM-xfbMwExPUMI` の74ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-326D8F6D7A18`。Architecture Rewrite / Mobile Stack / MagicOnion Selection / Park Game Loop / Dual Battle Logic Failure / Server Authoritative Battle / Network UX Trade-off / Shared Logic & Automationの8 Evidenceへ拡張した。
- 前作Codeの単純継承ではなく長期運用を見据えてArchitectureを再構築するGoalを最初に置いた。
- ParkではPhoton等 / Node.js / MagicOnionを社内実績・Unity親和性・拡張柔軟性から比較し、C#共有と将来Controlを重視してMagicOnionを採用したSource boundaryを保持した。
- HubのSession LifetimeとSpace単位Game Loopを分け、1 Serverで複数Spaceを管理・並列実行するPark Architectureを整理した。
- Battle LogicをClientからServerへ完全移行してAnti-cheat / AI安定性 / 実装Flowを簡潔化した一方、Card操作ごとの通信待ちがUI / Animation / Tempoへ新Failureを生むTrade-offを独立Cluster化した。
- 新規`svwb_arch__technology_selection_ja.svg`、`svwb_arch__server_migration_tradeoff_ja.svg`を追加し、既存3 Figureと合わせ5 Figureとした。

Legacy 22を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 23 — UmaMusume Video Production Quality Tool

Legacy 23はGoogle Drive原本PDF `17eZIHclD776Re25YT9o7CnpRtSngdgn6` をRaw取得し、Text Layerが実用にならないため51ページ全ページをVisual ReviewしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-AD094CAB6658`。Unity→AE Workflow / Compositing Materials / Editor Setup Preset / Pre-Simulation / Object Visibility / Material Options / Workflow Failures / Post-production Qualityの8 Evidenceへ再構成した。
- BeautyだけでなくDepth / Normal / Outline / Mask / Shade / Shadow等をAfter Effects用Data Productとして出力し、後工程の表現Controlを増やす構成を整理した。
- Recorder / Object / Material / Output設定を1 EditorWindowへ集約・保存し、TakeごとのSetup反復と設定漏れを減らすToolingを記述した。
- Capture前Pre-SimulationでRealtime Stateを揃え、撮影開始Frame差によるTake不一致を抑えるStable Captureを独立Knowledge化した。
- Category / Object単位Visibilityで1 Sceneから複数LayerをCaptureし、Mask色・Depth range・Output Format等のMaterial固有設定を制作素材として扱う。
- 新規`umamusume_video__editor_window_setup_ja.svg`、`umamusume_video__object_visibility_layers_ja.svg`を追加し、既存3 Figureと合わせ5 Figureとした。
- Sourceにない内部Class / Recorder API / Shader詳細は補完せず、UIと図版から確認できたProduction Flowの範囲へ限定した。

Legacy 23を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 24 — Cygames Neural Shading

Legacy 24はGoogle Drive原本PDF `1mqFbheaRYRkKpu6hkipHc7hffWyH--La` の95ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-0B6DF850F0FB`。Neural Shading motivation / Neural Texture trade-off / MLP inference / Latent representation / Training / Backpropagation / Slang+SlangPy / Cooperative Vectorの8 Evidenceへ再構成した。
- Neural Texture Compressionの`30〜80% Data削減 / 約1.5倍Texture sample時間`はSourceが整理したReference Caseとして条件付きで保持し、Universal performanceへ一般化しない。
- MLP runtimeを`Matrix × Vector + Bias + Activation`の反復としてGraphics Engineer向けに分解し、Latent DataとDecoder Functionの役割を整理した。
- TrainingはForward→Loss→Gradient→Update、BackpropはWeight/Bias/Neuron gradientへ分離して記述した。
- Slang/SlangPyのAutomatic DifferentiationとCooperative VectorによるMatrix accelerationをSoftware/Hardware integrationとして整理した。Shader Model 6.10のSource表記が「予定」であるBoundaryも保持した。
- 既存3 Figureに`neural_shading__applications_tradeoff_ja.svg`、`neural_shading__mlp_inference_pipeline_ja.svg`を追加し合計5 Figureとした。

Legacy 24を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 25 — Shadowverse WB VFX / 3D Background Visual Design

Legacy 25はGoogle Drive原本PDF `1vQI3dSSIZQXPSFXbxOqqFVDdgHqxfBNI` をRaw取得し、Text Layerが実用にならないため155ページ全ページをVisual ReviewしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-993E844262D1`。Dual Visual Goals / Bright-Modern Axes / NovaShader Selection / Effect Composition / Fixed Camera Background / Screen Readability / Dynamic Gimmick / Readability-Cost Trade-offの8 Evidenceへ再構成した。
- 「正統進化したVisual」と「直感的な視認性」をPlayabilityの同一要件として扱い、Effect方向性「明るくモダン」を緩急・視覚的新鮮さ・明るさへ分解した。
- NovaShaderは表現上限だけでなく高速Iteration / Learning Cost / Customization / Artist GUIをProduction判断に含める。
- BackgroundはFixed CameraをConstraintとしてPBR / Object配置 / Lightingを最終Battle Screenへ合わせ、Card/UIとのOverlapと情報量をScreen Area単位で調整する。
- Dynamic Gimmickは没入感を上げる一方、Readability / Draw Costを増やすためTiming / Brightness / Overlap / Pseudo Lighting等をTestplayで調整する。
- 既存3 Figureに`svwb_visual__effect_design_axes_ja.svg`、`svwb_visual__dynamic_gimmick_tradeoff_ja.svg`を追加し合計5 Figureとした。

Legacy 25を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 26 — Relink Endless Ragnarok CI Operations

Legacy 26はGoogle Drive原本PDF `1CRGQj2V5SKozAcQ0raotcmG5c3FSm8Sr` をRaw取得し、Text Layerが実用にならないため172ページ全ページをVisual ReviewしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-197D9EECCD46`。Infrastructure / Asset-Data / Final Imageの3 Quality Layer、Datadog Observability、Alert Feedback、Analysis File、Static Analysis、Failure→Detector、Snapshot Reproducibility、Snapshot Operationsの8 Evidenceへ再構成した。
- Build Machine metricとJenkins CI VisibilityをDatadogで同一時間軸へ重ね、Bottleneck検出とFix後の改善確認まで同じObservability Loopで扱う。
- Product Dataと分離したAnalysis FileへData Size / Setting / Error / Comment / Tool Version等を保存し、Project-wide Static AnalysisとKibanaへ接続する。
- 実際に見つかったFailureをPattern化し、Project-wide Scan→Batch Fix→Detector/CI Ruleへ戻す運用をProduction Knowledgeとして保持した。
- SnapshotQAはPixel Comparatorより先にRandom / Time / Jitter / Framerate等を固定し、同一Inputから「説明可能なDiff」を作るReproducibilityを前提にする。
- 既存3 Figureに`relink_ci__static_analysis_pipeline_ja.svg`、`relink_ci__snapshot_reproducibility_ja.svg`を追加し合計5 Figureとした。

Legacy 26を7 Gate完了としてDONEへ登録する。

## 2026-08-14 Legacy 27 — Relink Endless Ragnarok Battle Production

Legacy 27はGoogle Drive原本PDF `1Yr-Eww1FacrbXGqnKhGpUaXDeHjs9YO0` をRaw取得し、Text Layerが実用にならないため100ページ全ページをVisual ReviewしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-C94962EB3D53`。Battle Pillars / 84 Variation Iteration / Common-Unique Data / Party Action Constraint / Character AI / Meta AI / AI Naturalness / Assist Input Substitutionの8 Evidenceへ再構成した。
- 28 Character × 3 Master Style = 84 Variationを2〜3日単位のPrototype Loopで早期判断し、Common/Unique Data分離でScaleさせる。
- Link/Ougiは本人のCamera演出だけでなく、同じ瞬間の他Party Memberの移動・攻撃・視界をShared Gameplay Constraintとして扱う。
- Companion AIはCharacter AIとMeta AIへ分け、Character AIはBehavior TreeのDecisionをKey Inputへ変換して既存Character FSMを再利用する。
- Recovery Wait / Dodge Timing / Link Distance等を調整し、最大強度ではなくHuman-like NaturalnessをQuality Targetへ置く。
- Assist / Full Assistは別AIではなくContext-aware Input SubstitutionとしてCharacter FSMへ接続し、AutoPlay / QAへも再利用する。
- 既存3 Figureに`relink_battle__party_action_constraints_ja.svg`、`relink_battle__ai_naturalness_ja.svg`を追加し合計5 Figureとした。

Legacy 27を7 Gate完了としてDONEへ登録する。

## 2026-08-15 Legacy 28 — Relink Endless Ragnarok VFX Design

Legacy 28はGoogle Drive原本PDF `11Ujh25yFFp_yk6-Z6qwYhiGonlq696fz`（約123MB）をRaw取得し、Text Layerが実用にならないため125ページ全ページをVisual ReviewしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-EC2B2C7B6514`。旧partial / provisional 5 EvidenceをVFX as Information / Review Language / Hard-Soft Edge / Anchor / Brightness Hierarchy / Display Time / Screen Pressure / Spatial Densityの8 Evidenceへ再構成した。
- VFXを「派手な演出」ではなく、Playerの見る→理解→判断→入力を支える補助情報として定義し、「情報として成立」と「世界内で自然」を同時Goalにした。
- 感覚語だけのReviewをHard / Soft Edge、Anchor、明度配分へ分解し、Anchorは位置・方向・Timingの3手掛かりとして整理した。
- Final Screenでは表示時間・画面の圧・空間密度を別Constraintとして扱い、多人数Battleで危険範囲 / 自分 / 他Player VFXの優先度を分けて間引く。
- 既存3 Figureを再QAし、`relink_vfx__design_axes_ja.svg`、`relink_vfx__anchor_position_direction_timing_ja.svg`を追加して合計5 Figureとした。
- 原本SHA-256 `57bb823333e57573a5d37def84e3398a6391d024a4af374a5def1b03d59f98a1`をEvidence Stateへ固定した。

Legacy 28を7 Gate完了としてDONEへ登録する。これでLegacy 28件は全件DONE。

## 2026-08-15 CEDEC 2026 #001 — Neural LipSync / Strict Alignment + Signal Processing

CEDEC #001はGoogle Drive原本PDF `1ssd2tIg1parmC8DhOnTqiIuSEKcOE9iX` の123ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-6C6BC627D694`。Frame DNN Failure / L2R-HMM Forced Alignment / Phoneme Transcription / CTC Loose Alignment / Strict E2E Alignment / 100Hz Phoneme Signal / Signal Processing / Parameter Boundary等の9 Evidenceへ再レビューした。
- CTC Blank `ε`はASRの異長系列には有効だがLipSyncの口形状Timingには曖昧さを残すため、Blankを外しFrame Error Rateで厳密Alignmentを学習するDecision Trailを保持した。
- AIは完成Animationではなく音素とTimingの推定へ集中し、講演例約100HzのMulti-channel signalをUpsample→Low-pass / Attack / Release→DownsampleしてAnimation Curveへする。
- Cutoff 7Hz / Attack 20ms / Release 120ms、Giant / Normal / Tinyの3/6/9Hz等はSourceの設定例としてのみ扱いUniversal Defaultへ一般化しない。
- `cedec2026_001_alignment_evolution_ja.svg`、`cedec2026_001_signal_processing_pipeline_ja.svg`の2 Figureを新規生成した。

CEDEC #001を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #002 — Wwise Acoustics

CEDEC #002はGoogle Drive原本PDF `1GtPxX1jI6lriw4WUnVnuxkzEgURFD8Wg` の126ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-5BE4A5579A9F`。Demo Environment / Occlusion-Obstruction / Room Tone / Distance Behavior / Radial Emitter / Wwise Reflect / Phasing-Cost / Room-Geometry Role / Primary Ray Failureの9 Evidenceへ再構成した。
- OcclusionはDry / Wet双方、ObstructionはDry Pathのみへ影響するSource上のPath分離を中核にした。
- Room Tone / Portal / Transmission、Radial Emitter、Geometry-based Early Reflectionの責務を分け、ReflectのDelay / Decorrelation等はCPU / Memory Costを伴うことを保持した。
- L字RoomのPortal回折FailureでNumber Of Primary Raysを35→500へ増やすと改善した検証は`WG-83824`のFailure Investigationであり、500をProduction推奨値として扱わない。
- Room vs Geometryの使い分け章はSource自身が講演者独自見解と明記しているBoundaryを維持した。
- `cedec2026_002_room_portal_paths_ja.svg`、`cedec2026_002_acoustics_roles_ja.svg`の2 Figureを新規生成した。

CEDEC #002を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #003 — REALITY Asset Production Flow

CEDEC #003はGoogle Drive原本PDF `1szfKfyl5pDaViOhGHo3HMXSzHMMZCkAc` の95ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-6AD63339658B`。Production Scale / Quality vs Management Stabilization / 2D UXP Check / Maya-Unity Feedback / Unity Check Contract / Unknown Spec Stop / Self-Service Build / PR Review Automation / Release Controlの9 Evidenceへ再構成した。
- 月340以上の新規Item / 2800以上のFile / 月10本前後のGacha / 制作量約5倍というSource Scaleを条件付きで保持し、一般Benchmarkへしない。
- 約30 Category / 約50 TypeのUnity仕様を単一Toolへ隠蔽し、「ToolがOKなら問題ない」を運用Contract化する一方、Unknown Specは自動Acceptせず停止する。
- PR ReviewのSource例`5時間以上 → 約5分`を、単なる高速化ではなくBinary / Data参照を含むValidation EvidenceをPRへ返す責任境界変更として整理した。
- 既存`cedec2026_003_reality_asset_pipeline_ja.svg`を再利用し、`cedec2026_003_quality_management_stabilization_ja.svg`、`cedec2026_003_pr_review_automation_ja.svg`を追加して3 Figureとした。

CEDEC #003を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #004 — LBE Immersive System / vaud Field Operations

CEDEC #004はGoogle Drive原本PDF `1ky7YRXXV0xMdgeAxXSIb1v1k9zJN2JZy` の24ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-5850A0B20F1B`。LBE Constraint / Expo Output Scale / Studio-Runtime Split / Live Editing / External Control / Rapid Change / Monitor-Sync Failure / Updater / Watchdogの9 Evidenceへ再構成した。
- LBEは固定Channel Formatではなく、会場ごとにSpeaker・音響特性・自然環境・外部Systemが変わり、数時間〜1週間程度の短い現場作業もあり得ることを出発点にした。
- `vaud Studio`と`vaud Runtime`を分け、TCP/IP Remote ControlとLive EditによりSound Designerが実Speakerを聞きながら3D軌跡・Timingを変更できるFeedback Loopを整理した。
- ANIMA!現場で見つかった「Rendererが見えない」「実映像が必要」「更新が大変」「停止が怖い」を、Monitor → disguise制御 → Updater → Watchdogへ順番にSystem要件化した。
- Sourceの`3か月で180か所`は当該案件の修正実績として保持し、一般的な開発Velocityへ一般化しない。
- 既存`cedec2026_004_immersive_system_ja.svg`を再利用し、`cedec2026_004_vaud_live_edit_loop_ja.svg`、`cedec2026_004_field_iteration_hardening_ja.svg`を追加して3 Figureとした。

CEDEC #004を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #005 — Forza Horizon 6 Cultural Consulting

CEDEC #005はGoogle Drive原本PDF `1MaCTeCC7YrN4W9ZbYWi88RoJaBZK3fat`（約123.7MB）をRaw取得し、27ページ全ページをText + Visual Reviewして旧partial / provisional Workspaceを再構築した。

- Evidence Workspace: `DOC-B6C26991DBE4`。Cultural Consultant Role / Localization Boundary / Onboarding / Japanese-ness Target / Research Trip / Team Observation / AMA / World Detail Application / Synthesisの9 Evidenceへ拡張した。
- Cultural ConsultantをLocalization後工程ではなく、World / Character / History / Culture等の「何を作るか」へ開発初期から関わる役割として整理した。
- Onboardingは日本語・敬語・文化だけでなくGame Design / Car Culture / Art / Soundまで含むContext Syncとして扱う。
- Research Tripの「秩序ある混沌」「敬意」「細部への配慮」等は統計的な日本社会の断定ではなく、FH6制作のProduction ObservationとしてBoundaryを明記した。
- 生活感があること、日本を深く知る人にも大きな違和感が少ないこと、Forza HorizonらしいFantasy / FUNを同時に成立させるTargetを保持した。
- `cedec2026_005_cultural_consulting_pipeline_ja.svg`、`cedec2026_005_japaneseness_target_ja.svg`、`cedec2026_005_research_observation_lenses_ja.svg`の3 Figureを新規生成した。

CEDEC #005を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #006 — XR Audio Co-Create / EXPO2025 Overview

CEDEC #006はGoogle Drive原本PDF `1ms7jwDrHNh4pFYrXvE6foZvz665AI8Ci` の20ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-C274581AA41B`。XR Audio Concept / ANIMA Topology / ANIMA Integration / Spatial Role Placement / Theater Topology / Personal-vs-Shared Scale / Simultaneous Authoring / Co-Create Productionの8 Evidenceへ再構成した。
- ANIMA!はSpeaker 20ch + Floor Haptics 236chを映像・歩行Areaに合わせ、Speakerの立体音響と床下のSound/Vibrationを`vaud`で統合制御する構成として整理した。
- 超時空シアターはHMD 2ch×30とVenue Speaker 10ch + LFEを役割分担し、HMDはHead-relativeな繊細な定位、Venue側はSharedな大Scaleを担当する。
- Co-Createを完成物の最終同期ではなく、映像・Spatial Audio・Haptics・Visitor movementのConstraintを制作中から共有するFlowとして記述した。
- 既存`cedec2026_006_xr_audio_systems_ja.svg`を再利用し、`cedec2026_006_cocreate_roles_ja.svg`を追加して2 Figureとした。

CEDEC #006を7 Gate完了としてDONEへ登録する。

## 2026-08-15 CEDEC 2026 #007 — GPGPU × Cloth Simulation / UE5 Optimization

CEDEC #007はGoogle Drive原本PDF `14T_tNrdLaMUYXHRW8OepFA-cbAxSqvQw` の110ページ全文TextをPrimary SourceとしてHuman Knowledge Note V2を再作成した。

- Evidence Workspace: `DOC-548602632A1C`。PBD Constraint / UV Setup / Gauss-Seidel-vs-Jacobi / Embedding / WPO Plugin Boundary / GPU Data Layout / Uniform Work / Gather Regression / Solver Fusion-Fetch / Super Integrated Solverの10 Evidenceへ再構成した。
- Structure / Shear / Bending ConstraintをPBDのCoreとして整理し、UV GridをConstraint Authoring Dataとして利用するDecision Trailを保持した。
- 最大12 Constraintが同一Vertexを参照するRaceに対してGauss-Seidel+ColoringとJacobi+Atomicを比較し、Sourceでは揺れ方の好みと負荷懸念からJacobiを採用した。
- UE5 PluginではSimple/TBN EmbeddingとWPO + Unique UV + Result Textureを境界にし、VertexFactory / Deformer Graphへ深く依存しない保守性判断を保持した。
- OptimizationはAoS/SoA、Branch削減、失敗したGather化、Solver統合、Dispatch 3→1、Fetch前倒し、Super Integrated Solverまで測定順で整理した。
- Source値`0.99→0.95 ms`、Gather `0.95→1.32 ms`、Fusion `0.95→0.81 ms`、Fetch `0.81→0.65 ms`、最終約`0.05 ms`等は特定条件のReferenceとしてのみ扱う。Morton Sort `0.25→0.27 ms`のRegressionも削除しない。
- `cedec2026_007_pbd_constraints_ja.svg`、`cedec2026_007_jacobi_parallelism_ja.svg`、`cedec2026_007_embedding_wpo_pipeline_ja.svg`、`cedec2026_007_optimization_journey_ja.svg`の4 Figureを新規生成した。

CEDEC #007を7 Gate完了としてDONEへ登録する。

## 運用ルール

- ユーザーがこの表を渡して「次」と言ったら、`Status != DONE` の最小Batchから再開する。
- `B01` / `B02` ... の3資料単位は**進捗管理用のTracking Batch**であり、1回の実作業量を3資料へ固定する意味ではない。
- **Execution Windowは原則4資料を目標**とし、対象がLight〜StandardでSource取得・Visual review・Figure生成・QAを十分維持できる場合のみ5資料まで拡張してよい。
- 巨大資料、画像主体資料、高密度Speaker Notes、Code / Equationが多い資料、Source取得に制約がある資料、Figure生成量が多い資料では1〜3資料へ縮小する。
- Complexity triageではraw size / page・slide量 / text layer / Speaker Notes / visual density / Code・Equation / Figure QA量 / Source accessを確認する。`>100 MB`はHeavy候補、`>300 MB`はExtreme候補とするが、sizeだけで機械判定しない。
- Execution WindowはTracking Batch境界を跨いでよい。ただし**各資料は独立して下記7 Gateをすべて閉じる**。
- 作業量を増やすためにSource Review / Evidence / Representation Decision / Figure QA / 本文量 / Catalog / Validationを省略・共有・後回しにしない。
- 5資料を無理に完了させるより、4資料または1〜3資料へ縮小して品質を維持する方を優先する。
- 1資料を途中で次へ流さず、下記7 Gateを閉じてから`DONE`にする。
- 旧`evidence.jsonl` / `representation.json`は参考資料であり、再レビューなしに正しいと仮定しない。
- Figure枚数を先に決めない。`Representation Decision`の結果だけで0枚〜複数枚を決定する。
- Visual判断は従来より緩め、「図が無いと理解不能」だけでなく「図があるとかなり分かりやすい」主要Clusterも積極的にFigure Candidateとする。
- Figureを増やしても本文を削らない。Critical / 主要ImportantはSourceが支える範囲で背景・仕組み・採用理由・Trade-off / Failure / Constraintを従来より少し厚めに説明する。
- `visualRequired: true`なのにFigureが無い場合は`DONE`禁止。
- Sourceを十分に取得できない場合は`BLOCKED`。一般論・推測で埋めて完成扱いにしない。
- `strengthen-markdown`のAnti-summary条件に抵触する短文・数個の箇条書き資料はPublishしない。
- Markdown完成後にCatalogへ再登録し、Validationまで通して1資料完了とする。
- **Recovered / WIP / mainに存在する**ことと**DONE / Published**を同義にしない。

## 1資料あたりの7 Gate

| Gate | 内容 |
|---|---|
| SRC | 原資料のStructure / Text / Visualを必要範囲までReview |
| EVD | Critical / Important EvidenceとCoverageを確定 |
| KCL | Knowledge Clusterを構成し、Decision trailを保持 |
| REP | Prose / Table / Code / Original Figure / Diagram / Chartを判定 |
| FIG | 必要Figureを生成・Visual QA。不要なら`N/A`判定を記録 |
| NOTE | Human Knowledge Note V2を作成 |
| QA | Presentation / Source boundary / Catalog / Validator確認 |

**工数の数え方:** 1資料 = 7 Gate Unit。82資料 = **574 Gate Units**。  
現時点でDONEとして閉じた工数は **245 / 574 Gate Units**。

## Batch Progress

Legend: `TODO / ACTIVE / BLOCKED / DONE`

| Batch | Backlog | 対象 | 資料数 | 工数 | Status | 完了 | Figure数 | Notes |
|---|---|---|---:|---:|---|---:|---:|---|
| B01 | Legacy | 01-03 | 3 | 21 | DONE | 3/3 | 13 | Recovery後もDONEを維持 |
| B02 | Legacy | 04-06 | 3 | 21 | DONE | 3/3 | 13 | Caldera / Neural LightGrid / Visibility VRS。現行Figure構成へ再整合 |
| B03 | Legacy | 07-09 | 3 | 21 | DONE | 3/3 | 18 | 07 Smolder / 08 GIBS / 09 学園アイドルマスター。09はDrive Primary Sourceで再QA後にDONEへ昇格 |
| B04 | Legacy | 10-12 | 3 | 21 | DONE | 3/3 | 18 | 10 Serac / 11 Frostbite Volumetrics PDF / 12 Frostbite Volumetrics PPTX Speaker Notes。全てPrimary Source再確認済み |
| B05 | Legacy | 13-15 | 3 | 21 | DONE | 3/3 | 10 | 13 ORCA / 14 Hemispherical Lighting / 15 FAST AS HELL idTech 8 GI。全てPrimary Source再確認済み |
| B06 | Legacy | 16-18 | 3 | 21 | DONE | 3/3 | 11 | 16 Strand Hair / 17 CBT-V2 / 18 STB Lighting。17-18は新Visual policy適用後にDONE |
| B07 | Legacy | 19-21 | 3 | 21 | DONE | 3/3 | 16 | 19 Hybrid ReSTIR SSS / 20 Lyra / 21 Scenario AI。新Visual policy適用済み |
| B08 | Legacy | 22-24 | 3 | 21 | DONE | 3/3 | 15 | 22 Shadowverse WB Architecture / 23 UmaMusume Video / 24 Neural Shading。全て5 Figure構成 |
| B09 | Legacy | 25-27 | 3 | 21 | DONE | 3/3 | 15 | 25 Shadowverse WB Visual / 26 Relink CI / 27 Relink Battle。画像主体Sourceは全ページVisual Review済み |
| B10 | Legacy | 28 | 1 | 7 | DONE | 1/1 | 5 | 28 Relink Endless Ragnarok VFX Design。125ページ全ページVisual Review済み |
| B11 | CEDEC2026 | 001-003 | 3 | 21 | DONE | 3/3 | 7 | Neural LipSync / Wwise Acoustics / REALITY Asset Flow。全てPrimary Source全文Review済み |
| B12 | CEDEC2026 | 004-006 | 3 | 21 | DONE | 3/3 | 8 | LBE Immersive System / Forza Horizon 6 Cultural Consulting / XR Audio Co-Create。Primary Source全範囲Review済み |
| B13 | CEDEC2026 | 007-009 | 3 | 21 | ACTIVE | 1/3 | 4 | #007 GPGPU ClothをDONE。#008-009が次 |
| B14 | CEDEC2026 | 010-012 | 3 | 21 | TODO | 0/3 | TBD | 011 = NINJA GAIDEN 4 |
| B15 | CEDEC2026 | 013-015 | 3 | 21 | TODO | 0/3 | TBD | |
| B16 | CEDEC2026 | 016-018 | 3 | 21 | TODO | 0/3 | TBD | |
| B17 | CEDEC2026 | 019-021 | 3 | 21 | TODO | 0/3 | TBD | |
| B18 | CEDEC2026 | 022-024 | 3 | 21 | TODO | 0/3 | TBD | |
| B19 | CEDEC2026 | 025-027 | 3 | 21 | TODO | 0/3 | TBD | |
| B20 | CEDEC2026 | 028-030 | 3 | 21 | TODO | 0/3 | TBD | |
| B21 | CEDEC2026 | 031-033 | 3 | 21 | TODO | 0/3 | TBD | |
| B22 | CEDEC2026 | 034-036 | 3 | 21 | TODO | 0/3 | TBD | |
| B23 | CEDEC2026 | 037-039 | 3 | 21 | TODO | 0/3 | TBD | |
| B24 | CEDEC2026 | 040-042 | 3 | 21 | TODO | 0/3 | TBD | |
| B25 | CEDEC2026 | 043-045 | 3 | 21 | TODO | 0/3 | TBD | #043は巨大Source取得制約を再確認 |
| B26 | CEDEC2026 | 046-048 | 3 | 21 | TODO | 0/3 | TBD | |
| B27 | CEDEC2026 | 049-051 | 3 | 21 | TODO | 0/3 | TBD | |
| B28 | CEDEC2026 | 052-054 | 3 | 21 | TODO | 0/3 | TBD | |

## Completion definition

- Total: **28 Batch / 82資料 / 574 Gate Units**
- Current: **35 / 82 DONE**, **47未完了**
- `DONE`条件: 7 Gate完了。FIGはRepresentation Decisionで不要と判定した場合のみ`N/A`可。
- Batch完了時にこの表の`Status / 完了 / Figure数 / Notes`を書き換えてCommitする。
- Source / Evidence / Figure / Catalogに矛盾が見つかった資料は、本文が存在していても`DONE`を取り消す。
- 次回開始位置: **B13 / CEDEC 2026 #008**
