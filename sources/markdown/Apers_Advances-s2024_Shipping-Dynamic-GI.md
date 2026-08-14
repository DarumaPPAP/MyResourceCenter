# Shipping Dynamic GI — GIBSをProduction Budgetへ収める設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full (physical PDF pages 1-67; numbered slide pages 1-48)
coverage_status: complete
language: ja
source_sha256: sha256:8F5464B0CAD9B871EAC57CDDB55DCD0E387B1D7C58F6E32AF954FF35967C663A
-->

FrostbiteのRendering EngineerであるDiede ApersによるSIGGRAPH 2024講演。Global Illumination Based on Surfels（GIBS）を、研究段階の6–7ms級Systemから複数のProductionでShippingできるDynamic Diffuse GIへ変えたIncremental improvementを扱う。

## この資料で分かること

- SurfelでRay tracing rateとShading rateを分離し、ProbeでDeferred path外とCoverage holeを支えるGIBSの役割分担。
- `100K probes / 100MB / 100K rays`という上限から、Probe atlasと約6K probes/frameの更新Scheduleを逆算する方法。
- Normal basis不整合、Ray originのWorld-space error、Spawn latencyという3種類のSurfel failureと、それぞれ異なる修正。
- `50+` Compute shaders、Offline BLAS、Selective rebraiding、Simplified RT scene、Inline tracingを組み合わせたCost削減。
- 1000m級Primary rayのWorst-caseを、反復上限・例示20m cutoff・Nearest probe fallbackでBoundするDecision Trail。
- Xbox Series X上のSkate flythroughで、同一条件の累積平均を`3.18ms → 2.50ms`へ落とした内訳。
- College Football 25で、30HzのPreload時に更新し、60Hz GameplayではIrradianceを凍結して`2ms未満`にするTitle-specific operation。
- Ray binning、1 ray/probeのDouble buffer、Stochastic surfel applyを試し、Shipping経路から外した理由。

## 1. なぜGIBSをShippingする必要があったか

Frostbiteにはすでに複数のGI経路があった。しかし、従来経路は「高品質か」「動的か」だけでなく、Authoring costとContent capabilityでProductionを制約していた（PDF physical pages 4–6）。

| System | 資料での位置づけ | Production上の境界 |
|---|---|---|
| Flux | 高品質なDiffuse GI | Fully precomputed |
| Enlighten | 部分的に動的更新 | 完全Dynamicではない |
| GiGrid | Flux / Enlighten用のIrradiance probe volumeをStreaming | 元SystemのAuthoringとCapability制約を消さない |
| GIBS | Surfelを基盤にしたDynamic Diffuse GI | Ray、Memory、Worst-case costをShipping budgetへ収める必要がある |

Large/Open World、Destructionを含むDynamic environment、Procedural content、User-generated contentでは、Precompute中心のWorkflowは作業量だけでなく表現可能性そのものを制限する。GIBSはこの制限を外す選択肢として導入された。

### 2021年版からの出発点

2021年版の核はすでに揃っていた（physical pages 7–9）。SurfelがRay tracing rateとShading rateを分離し、Probe volumeがTransparentなどDeferred path外の任意位置へIrradianceを供給する。ただし未Shippingで、平均GPU timeは6–7msだった。

2024年版の重要点は、別のGI Systemを追加したことではない。講演自身が「新しいSystemはない」と区切り、既存のSurfel、Probe、Ray-tracing infrastructureをProduction制約へ合わせて改良した過程を示している。

## 2. 2つのProductionが要求したもの

| Title | Content / Platform条件 | GIBSに求めたもの |
|---|---|---|
| College Football 25 | Current-generation console、130超のStadium、複数Time-of-day | すべてのIndirect diffuseをGIBSで供給し、Stadium × Time-of-dayのAuthoring explosionを減らす |
| Skate | MobileからConsole / PC、User-generated content | Low-endはEnlighten + GiGrid、High-endはGIBS。High fidelityと生成Content間のLighting consistencyを両立する |

同じGIBSでも運用は同じではない。Skateは60HzでFully dynamicを維持し、CFB25はLevel load時にStadium geometryとLightingを固定できる性質を使ってGameplay中の更新を止める。この違いが、後述する`4ms未満`と`2ms未満`の読み分けに直結する（physical pages 10–11, 57–63）。

## 3. System Overview — SurfelとProbeは同じ仕事をしない

![GIBS System Overviewの原資料図](./images/gibs__012_original.webp)

*原資料physical page 12のSlide領域を忠実にRaster crop。GBuffer、RT scene、Surfel、Probe、Irradiance buffer、Deferred Tiled LightingのTopology自体をEvidenceとして保持する。*

毎Frameの主なDataflowは次の通り（physical pages 12–13）。

| 入力 / Storage | 更新 | 消費先 |
|---|---|---|
| GBufferのDepth / Vertex Normal / Instance ID | New surfelをspawn | Persistent surfel群へ統合 |
| Opaque mesh / Vertex Normal / Material IDを持つTLAS | SurfelとClipmap probeからRay trace | Surfel / Probe lighting update |
| Persistent + New surfels | LightingをIrradiance bufferへ格納 | Deferred Tiled LightingがMain viewへ適用 |
| Clipmap probes | Ray traceとFilteringでIrradiance volumeを更新 | TransparentなどDeferred外で直接sampleし、SurfelのFallbackにも使う |

SurfelはVisible surface上の詳細なShading cacheで、Probeは空間内の疎なIrradiance volumeである。両者を単に二重化したのではない。Probeは、Deferred path外、Surfel未配置領域、短いPrimary rayのMissという3つの境界でFallbackになる。

## 4. Probe System — DDGI型へ寄せてもBudgetは増やせない

従来のSpherical Harmonic係数へのHardware trilinear interpolationから、DDGIに近いOctahedral representation + Software interpolationへ変更した。Irradianceに加えてVariance depth attenuationを持たせ、CFB crowdでStand下の暗いProbeが上へLeakする問題を抑える（physical page 15）。

### 1KB/probeの内訳

最大Targetは`3 clips / 約100K probes / 100MB`である。すなわち約`1KB/probe`しか使えず、IrradianceとDepthは各Component約4 bytesという前提になる（physical pages 16–17）。

| Probe data | 採用Resolution | 意味 | 単純Byte計算 |
|---|---:|---|---:|
| Variance depth | `14×14` | Bilinear filtering用`2×2 border`込み。Depth解像度を優先 | `14×14×4 = 784 B` |
| Irradiance | `6×6` | Borderを除く実効`4×4 = 16 directions` | `6×6×4 = 144 B` |
| Filtering / Misc | — | History統計など | `96 B` |
| 合計 | — | 約1KB/probe | `1,024 B` |

この合計は資料の値を単純に足した再計算であり、新しい測定値ではない。IrradianceとDepthを同じResolutionにせずDepthへ多く割り当てた点が、Leak抑制を重く見た設計判断である。

### 100K raysから約6K updatesへ

Probe用Budgetも`100K rays/frame`である。100K probesを毎Frame均等更新すれば`1 ray/probe`だが、Octahedral IrradianceのInline convolutionには最低16 raysが要る。そのため更新対象を約`6K probes/frame`へAmortizeする（physical pages 18–19）。

1. 1 Frameにつき1つのClipmap levelを見る。
2. Player移動などで位置が変わったProbeを高Priorityにする。
3. 近傍Geometryを見ないProbeを低Priorityにする。
4. 上位約6K probesだけをTraceする。
5. 更新Latencyは、Surfelでも使うMulti-Scale Mean EstimatorでHysteresisを駆動して緩和する。

統計はProbe当たり1 setだけなのでDirectional informationは持たない。講演では実用上十分とするが、これは手法の明示的な情報境界である。

## 5. SurfelのQuality Failureを3つ潰す

Surfelの問題は一つの「品質改善」ではない。原因がNormal、Position error、Coverage latencyで異なるため、修正も分けている（physical pages 20–25）。

| Failure | 試行 / 既存案 | なぜ足りないか | 採用した処理 | 結果 / 制約 |
|---|---|---|---|---|
| Shading normal / Depth variationとNormal tangent basisの不整合 | DepthからGeometric normalを再構成 | Depth planeを常に忠実に再構成できず、Bogus normalまたはSpawn rejectionになる | GBuffer laydown時のVertex-interpolated normalをExport | 同じCoverageでSurfel数と高密度Acceleration-grid entryを減らす |
| Ray originの固定Offset | 保守的に大きい一定Offset | View matrix + Nonlinear depth由来のWorld reconstruction errorはSurfelごとに違い、天井近傍ではRayが屋外へ逃げる | Per-surfelのWorld-space error boundを保存しOffsetを決定 | Light leakを抑えつつ過剰Offsetを避ける |
| 新しく見えたSurfaceのCoverage hole | Grid cell内Surfelの平均Irradiance | CellにSurfelが一つもなければFallback自体が成立しない | 低Coverage中は既存Clipmap probeをInitial irradiance estimateに使う | 追加Storage / GPU cycleなし。Surfelが揃うまでの初期値を提供 |

3つ目ではProbeを高品質Surfelの代用品に固定するのではなく、Spawnが複数FrameへAmortizeされる期間だけ初期推定に使う。GIBSのFallback設計は、欠損時に別表現へ一時的に退避してWorkをBoundする点で一貫している。

## 6. Computeを先に整える

GIBSは毎Frame`50超`のCompute shaderをDispatchする一方、Ray intersectionを発行するShaderは6個だけである。したがってRay traversalだけを速くしても、Structured data trafficと不要なTexel workが残る（physical pages 27–28）。

- RDNA consoleをTargetに、Surfel iteration loopをScalarizeしてStructured data trafficを減らす。
- Persistent surfelsとNew surfelsを別々に3D acceleration structureへBinする。資料が示す通りBin処理は2回になるが、後続LoopをScalarに保つ。
- Screen tileを分類し、Surfel / ProbeのShader codeを必要なTexelだけで実行する。

この層は派手なGI Algorithmではない。しかしApplyやUpdateを毎Frame回すSystemでは、Rayを発行しない大多数のDispatchもShipping costに含まれる。

## 7. Acceleration StructureをOfflineから直す

![Ray tracing cost診断の原資料Viewmode](./images/gibs__029_cost_original.webp)

*原資料physical page 29のSlide領域を忠実にRaster crop。Intersection cost per pixel、Triangle cost、Mesh costという3種のDiagnostic viewをEvidenceとして保持する。*

Runtime tuningの前に、Traversalを悪化させるAssetを可視化する。診断後のOffline mesh pipelineではLarge geometryをSplitし、Small geometryをMergeし、Local axisへAlignする（physical pages 29–30）。

| Intervention | 適用境界 | 資料の効果 |
|---|---|---:|
| Offline BLAS | Static geometry | Ray traversalを約15%改善 |
| Selective rebraiding | Offline BLASの上へ追加 | さらに約5%改善 |

このPercentは後述のGIBS total frame time差ではなく、該当するRay traversal改善である。単位を混ぜると、`−0.25ms`のCumulative frame-time差と同じ測定だと誤読してしまう。

## 8. RT Sceneの正確さを意図的に落とす

GIBSのRay-tracing sceneはMain render sceneの完全な複製ではない（physical pages 31–32）。

- OpaqueかつNon-alpha-tested geometryだけを含める。
- Primary hitではMaterial graph全体を評価せず、Mesh-material subsetごとに単色のSimplified diffuse albedoを使う。
- VegetationなどはこのSceneから欠落し得る。
- Simplified albedoのAuthoring workflowは講演時点でManual。将来自動化Systemを予定するが、その設計や完成状態は資料にない。

目的は正確な最終ColorをRay hitで再現することではなく、Diffuse irradiance推定に必要なOcclusion、Hit distance、Geometric normal、Material IDを、予測可能なCostで得ることにある。ここには明示的なFidelity / Cost trade-offがある。

## 9. Inline RTとAsync overlap

Ray-tracing callはCompute上のDXR 1.1型Inline tracingへ移し、Indirect argumentsでWorkloadをCompactする。可能なFrameではAsync queueをGeometry stageとOverlapし、BLAS / TLAS buildはGBuffer laydownと常時Async overlapする。Buildが終わればSurfel spawnとTraceへ進める（physical pages 33–34）。

ここでのDecisionは「全部をAsyncにすれば無料」ではない。講演が保証するのは、依存が許すFrameでのOverlapと、GBuffer laydownに重ねるAS buildである。完了依存は残る。

## 10. Primary / Secondary Rayの責務を分ける

| Ray | Origin / Purpose | Hit時に必要な情報 |
|---|---|---|
| Primary | Surfel / Probe centerからSceneへ。間接光を運ぶSurfaceを探す | Distance、Triangle geometric normal、Material ID |
| Secondary | Primary hit surfaceからDirect light visibilityを推定するShadow ray | 選択Lightが遮蔽されるか |

### Primary RayのWorst-caseを20m + Probe fallbackでBoundする

従来のPrimary rayは実質無限で、実装上1000mに制限してもIntersection数を事前に読めなかった。Ray propertyでBinしても、どのRayが高CostかはTraversal前に分からない。一本の長いRayがWavefront laneを占有し、他LaneがInactiveになる（physical pages 37–38）。

![Primary RayをBoundするFlowchart](./images/gibs__bounded_primary_ray_ja.svg)

*原資料physical pages 35–40の定義とDecisionを日本語で再構成。20mは資料が示す例示値であり、普遍的な定数ではない。*

採用策は、保守的な最大反復数と短いRay length（資料例は20m）を設定し、SurfelからのRayがEndpointまでHitしなければNearest clipmap probeからRay方向のIrradianceをSampleすることだった。Probeは有限解像度でIrradianceを保持するためBiasは入る。それでもIntersection workをBoundし、屋内へ外光が届くような収束の難しい場面ではConvergence rateも改善した（physical pages 39–40）。

### Secondary RayはShadow MapがあればTraceしない

Primary hit後、Direct light候補からReservoir samplingで1 Lightを選ぶ。選択LightにShadow mapがあればSecondary shadow rayを発行せず、そのMapをSampleする。なければRay traceする。この既存Visibility dataの再利用がRay intersection requestを大きく減らす（physical page 41）。

## 11. GIBSの役割分担をTitle別に読む

結果SlideのVisual decompositionは、ProbeとSurfelの比重がTitleで同じではないことを示す（physical pages 43–52）。

| Example | Probeの主な役割 | Surfelの主な役割 |
|---|---|---|
| College Football 25 Stadium | Crowd / PlayerへIndirect diffuse | StandなどStatic geometryへIndirect diffuse |
| Skate | Surfel ray cacheとCoverage fallback。画面への直接適用より補助が中心 | Surfel locationからMain surfaceのIndirect diffuseを形成 |

どちらも最後にDirect diffuseと合成してFinal imageを作るが、Probeを常に画面へ同じ比率でApplyするわけではない。

## 12. Shipping Performance — Skateの測定条件を崩さない

性能値は、次の一つのCamera flythroughに紐づく（physical pages 53–56）。

| 条件 | 値 |
|---|---|
| Platform | Xbox Series X |
| Resolution | 1440p、Upscalingなし |
| Target | 60fps、16ms GPU frame |
| Ray budget | 最大200K rays/frame |
| Active surfels | 約100K。毎Frame spawn / recycle |
| Probes | `32×8×32 × 3` reduced-height clipmaps、約25K |

![Skate Baseline performanceの原資料Trace](./images/gibs__053_baseline_original.webp)

*原資料physical page 53のSlide領域を忠実にRaster crop。Component構成とFrame間変動をEvidenceとして保持する。*

![Skate Optimized performanceの原資料Trace](./images/gibs__055_optimized_original.webp)

*原資料physical page 55のSlide領域を忠実にRaster crop。同じRunでOptimizationを有効にしたTrace、Component表、Cumulative表を保持する。*

| Scope | Baseline | Optimized | 表示差分 |
|---|---:|---:|---:|
| Misc | 0.42ms | 0.42ms | −0.00ms |
| Apply | 0.56ms | 0.56ms | −0.00ms |
| Probes | 0.67ms | 0.44ms | −0.23ms（Tracing約34%減） |
| Surfels | 1.64ms | 0.96ms | −0.68ms（表の算術では約41%減、約59%残） |
| Total（Source表記） | 約3.20ms | 2.50ms | −0.70ms |

BaselineではRun平均を約3.2ms、最高点を4msと説明する。Componentの丸め値を単純加算するとSource表の`Total ~3.20`とは一致しないため、ここではSourceの表示値をそのまま保持し、再計算値へ置換していない。Optimized runは全区間で3msを超えず、Surfel durationのFrame間変動も小さくなった。

なお、physical page 56のspeaker textはSurfelsを「about 60% less」と述べる。これは表から算出した約41%減とは一致せず、計算上の約59%残と概数だけが近い。Source内部の表現矛盾として両方を保持し、どちらかへの補正は推定しない。

### Cumulative improvement

| 累積状態 | 平均GIBS GPU time | 直前状態からの差 |
|---|---:|---:|
| Baseline | 3.18ms | — |
| + Offline BLAS | 2.93ms | −0.25ms |
| + Selective rebraiding | 2.83ms | −0.10ms |
| + 20m cutoff | 2.62ms | −0.21ms |
| + Shadow-map sampling | 2.50ms | −0.12ms |

![Skateの累積GIBS GPU time](./images/gibs__shipping_performance_ja.svg)

*原資料physical pages 53–56の同一条件・累積平均を日本語で再構成。各Barは独立Benchmarkではなく、Optimizationを順に積み上げた値。*

2021年の約6ms平均より大幅に速いが、その測定はPS5上の別Gameである。したがって`6ms → 2.5ms`を同一BenchmarkのSpeedupとして扱うことはできない。

## 13. College Football 25 — 30Hzで更新し60Hzでは凍結する

CFB25ではRT instanceのOverlapが多く、Fallback用Low-detail meshも一般にないため、各Rayが高Costになる。Gameplay中は60fpsだがGIBS allocationは2msしかない。一方、Gameplay外は30fpsで、GIBSをFully active / dynamicにしてBudgetへ収められる（physical pages 57–58）。

![College Football 25のGIBS operating state](./images/gibs__cfb_operating_modes_ja.svg)

*原資料physical pages 57–58のProduction operationを日本語で再構成。`2ms未満`はFrozen apply-only stateの値であり、Fully dynamic updateの値ではない。*

Stadium geometryとLightingがLevel load時に一度決まる性質を利用し、30Hz preload sequenceへSurfel / Ray budgetを多く配る。60Hz Gameplayへ入るとIrradiance updateを止め、毎FrameはCached surfel / probe lightingだけを画面へApplyする。これが`2ms未満`の条件である。

## 14. 試したが採用しなかったもの

| Alternative | 期待 | 不採用理由 | Shipping経路に残したもの |
|---|---|---|---|
| 2021年型Ray binning | 類似RayをまとめTraversal効率を上げる | Ray数とRedundancyが減りTraversal自体も最適化されたため、Sorting overheadに見合わない | `needs shadow ray`などRay propertyでのCompactionはHardware utilization維持に有効 |
| 1 ray/probe/frameをBackbuffer atlasへ蓄積 | 全Probeを少量ずつ更新し、全Texel有効後にFrontbufferへConvolve | Depth atlasのDouble-buffer memoryと、毎Frame Probe dataをCopyするOverhead | 約6K probesへAmortizeしたInline convolution |
| Texelごとに固定数SurfelをReSTIRでStochastic evaluation | Apply costを評価Surfel数でBound | Scalarized loadを使うNaive half-resolution（Quarter-rate）Apply + Cheap spatial upscaleの方が速い | Half-resolution ApplyとSpatial upscale |

「以前効いた」「Algorithmとして高度」という理由では残していない。Workloadと既存Optimizationが変われば、SortingやReservoir processingのOverheadを含めて再評価する（physical pages 60–61）。

## 15. 最終的なBudget / Platform Boundary

| Scope | Dynamic状態 | Performance / Resource boundary |
|---|---|---|
| Skate console | 60HzでFully dynamic | 4ms未満 |
| College Football 25 Gameplay | Irradiance updateを停止したFrozen state | 2ms未満でApply |
| Lowest-spec platform | Fully featured GIBS | Surfel + Probeを100MB未満、100K rays/frame |
| Xbox Series S | GIBS全体 | すべてのRay-tracing resource込みで500MB以内 |

Skate測定の`最大200K rays/frame`とLowest-specの`100K rays/frame`は矛盾ではなく、別条件である。同様に、Probe maximum targetの`約100K probes / 100MB`、Skate runの`約25K probes`、Lowest-specの`Surfel + Probe <100MB`、XBSSの`GIBS全体 <500MB`は、それぞれ対象StorageとPlatformが違う（physical pages 16–19, 53, 62–63）。

## 16. Shippingで得たもの

最終成果は、単一の最速Presetではない（physical pages 62–63）。

- SkateではFully dynamic diffuse GIを60Hz consoleへ持ち込み、High-fidelity LightingとUser-generated contentのConsistencyを得た。
- CFB25ではStadium × Time-of-dayの組合せに対するAuthoring時間を削減し、Gameplay stateに応じてSystemの一部を止めた。
- Lowest-specでもSurfel / Probe memoryとRay budgetをBoundし、機能を残した。

共通しているのは、SurfelとProbeを相互Fallbackとして使い、Accuracyを一律に最大化するのではなく「どのWorkを、いつ、どの表現で代替できるか」を明示したことである。

## 17. Decision Trail

| Problem / Constraint | Attempt / Baseline | Rejection / Failure | Adopted decision | Result / Remaining boundary |
|---|---|---|---|---|
| Fully precomputed GIのAuthoring / Capability制約 | Flux / Enlighten / GiGrid | Large world、Destruction、Generated contentに限界 | GIBSをDynamic optionとしてProduction化 | Ray / Memory budgetを別途Boundする必要 |
| Probe 100K raysで1 ray/probeしか出せない | 全Probeを均等更新、Double-buffer蓄積も試行 | Convolutionに16 rays、Double-buffer memory / Copy overhead | 約6KをPriority更新 + Inline convolution + Hysteresis | Update latency、方向別統計なし |
| Surfel normal basis不整合 | DepthからGeometric normal再構成 | Bogus normal / Spawn rejection | Vertex-interpolated normal export | Coverage維持でSurfel density低下 |
| 固定Ray-origin offsetのLight leak | 保守的な一定Offset | Reconstruction errorがSurfelごとに異なる | Per-surfel World-space error bound | Error dataを保持してOffset決定 |
| Surfel未配置Cell | Grid-cell average | Surfelがゼロなら推定不能 | Clipmap probeのInitial estimate | Probe resolution由来の近似 |
| Primary ray Worst-case | 1000m ray + binning | Intersection数を事前に予測不能 | 反復上限 + 例示20m + Probe fallback | Biasを受け入れ、CostとConvergenceを改善 |
| Secondary shadow request | 常にRay trace | 既存Shadow mapと重複 | Shadow mapがあればReuse | MapがないLightはTrace |
| CFB 60Hzの2ms allocation | Fully dynamic update | Overlapping instance / LOD不足でRayが高Cost | 30Hz preload後、60HzはFrozen apply-only | Fixed stadium geometry / lightingに依存 |

## 18. 資料から導ける検証観点

資料自身が示す範囲でImplementationを検証するなら、平均値だけでは足りない。

1. Intersection cost per pixel、Triangle cost、Mesh costのViewmodeを分け、Hot assetをOffline mesh operationへ結び付ける。
2. Skate値はPlatform、Resolution、Upscaling、FPS target、Ray / Surfel / Probe数を固定し、Component traceとCumulative averageを別々に記録する。
3. Averageだけでなく、Surfel durationのFrame間変動とRun最大値を見る。
4. Short-ray testではHit率だけでなく、Traversal iteration bound、Probe fallbackの使用、収束の変化を併記する。
5. CFBのBelow-2ms testでは、Irradiance updateが停止しているFrozen stateであることをTest conditionに含める。

講演はこれらのDiagnosticと結果を示すが、Source asset、Benchmark executable、Scene-by-scene distributionは提供しない。したがって数値の独立再現手順までは確定できない。

## 情報境界

- Sourceは[Advances in Real-Time Rendering 2024 course page](https://advances.realtimerendering.com/s2024/index.html)から取得できる[公式配布PDF](https://advances.realtimerendering.com/s2024/content/EA-GIBS2/Apers_Advances-s2024_Shipping-Dynamic-GI.pdf)の全67 physical pages。48枚のNumbered slideとPDF physical pageが一致しないため、本文の参照はPhysical pageで統一した。
- 検証したPDFは7,302,336 bytes、SHA-256は`8F5464B0CAD9B871EAC57CDDB55DCD0E387B1D7C58F6E32AF954FF35967C663A`。登録Google Drive objectはFilename / MIME / SizeまでRead-onlyで確認したが、ConnectorがHash用Local byte streamをMaterializeしなかったため、Byte-level verificationと全抽出には同名・同Sizeの公式配布物を使った。DriveへのWriteは行っていない。
- Original FigureはSource slide領域の忠実なRaster crop。Reconstructed FigureはCaptionに明記し、SourceのNode、Branch、Value、Conditionだけで構成した。
- Probe atlasの`1,024 B`はSource記載Dimensionsと4 bytes/componentを足した算術再計算。新しい測定ではない。
- 2021年の約6–7msと2024年Skateの2.50msはPlatform / Gameが異なる。直接のSpeedup比には使えない。
- Skateの200K rays、Lowest-specの100K rays、CFBのFrozen 2msは別条件。無条件のGIBS性能値へ一般化しない。
- Sourceは2021年版Algorithm全体を再説明せず、2024年までのIncremental changesへ焦点を当てる。Material authoring自動化の詳細とReproducible benchmark packageもSource範囲外である。
