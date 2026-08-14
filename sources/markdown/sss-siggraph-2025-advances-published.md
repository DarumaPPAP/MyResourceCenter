# Real-Time Subsurface Scattering — Hybrid ReSTIR Path Tracing + Diffusion

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PPTX
source_scope: full_pptx_text_and_speaker_notes_review + source-derived Drive note cross-check
coverage_status: complete
language: ja
source_id: 1rYjv2_KuwqYUyqVdO9EdtxO7OTTOxybs
document_id: DOC-E5027A739171
-->

## この資料で分かること

- Diffusion Profileが高速な一方、Thin / Curved GeometryやMean Free Pathが大きいMaterialでGeometryを見失う理由。
- Random WalkをそのままRealtime化するのではなく、**0 bounce / Single ScatteringだけをRay Tracingし、高次Multiple ScatteringをDiffusionへ任せる**Hybrid SSSの分解。
- Explicit Single ScatteringへBurley Diffusionをそのまま加えるとSingle Scatterを二重計上するため、Multiple-Scattering-Only Profileへ変換する必要があること。
- Entry TransmissionからBoundaryまでの距離を使ってSingle-Scatter Sampling Domainを切り詰め、無効Sampleを減らす実装。
- ReSTIRをLight Sampleではなく**Volumeへ入るTransmission Directionの選択**へ適用し、Temporal / Spatial reuseで少数Rayの価値を高める方法。
- DiffusionのGeometry Assumptionが崩れそうな場所をNormal derivativeで検出し、Contributionを弱めるPerformance-oriented Heuristic。
- RTX 5090 / 1080p / DLAA / 13.74M trianglesという講演条件で示された2.38 ms Kernel、SSS vertexあたり4 ray casts / 2 shadow raysというWorkload境界。
- Layered MaterialのColor Mismatchなど、Hybrid化後もDiffusion由来のLimitationsが残ること。

## 情報境界

本資料はNVIDIA Omniverse RTX Renderer / RTX Character RenderingでのSIGGRAPH 2025講演内容を扱う。`2.38 ms`、`4 ray casts`、`2 shadow rays`、`13.74M triangles`、`1080p / DLAA / RTX 5090`などは講演SceneのReference Caseであり、一般的なSSS Budgetではない。DiffusionをNormal derivativeで弱める処理も完全なThickness推定ではなく、Source自身がPerformance-oriented heuristicとして扱っている。

## 1. Problem — DiffusionはGeometryを知らない

Realtime SSSで広く使われるDiffusion Profileは、Volume Random Walkを直接追跡せず、Surface上のEntry Pointから距離`r`だけ離れた場所へEnergyがどれだけ出るかをRadial Profileとして近似する。

この近似が強いのは、Burley Profileを構築するときの前提が比較的よく成立する領域である。

- Homogeneous medium
- Semi-infinite / infinitely thick
- Locally flat surface
- Radially symmetric response

Skin、Wax、StoneのようにScatter Distanceに対して十分に厚く、局所Surfaceが比較的Flatなら、3D Volume Transportを2D Surface Integrationへ落とせるため非常に効率が良い。

しかしGeometryがThinになったり、曲率が大きかったり、Mean Free PathがGeometry Scaleに対して大きくなると、実際にはBack SideからEnergyが抜ける。Diffusion Profileは実Geometryの厚みを知らないため、依然としてSemi-infinite mediumのようにEnergyを拡散し、過剰なBlur / Bleedを生む。

ここがHybrid化の出発点である。問題は「Diffusionが遅い」ことではなく、**Geometry依存性の強いTransportをDiffusionだけでは表現できない**ことにある。

## 2. Ground Truth — Random Walkは正しいがRealtimeには重い

Ground Truthでは、Surface Transmissionを通ってObject内部へ入ったRayが、Absorption / Scatteringを繰り返してExitするまでRandom Walkする。

Volume係数は概念的に次で整理される。

- Absorption: `σ_a`
- Scattering: `σ_s`
- Extinction: `σ_t = σ_a + σ_s`
- Anisotropy: `g`

Renderer内部ではこれらのCoefficientが必要だが、Artistへ直接露出するには扱いづらい。そのため講演ではColorとMean Free PathのようなAuthoring ParameterからPhysical CoefficientへMappingし、Ray-based側とDiffusion側の両方で共有する。

Random WalkはGeometryを自然に考慮できる一方、Scatter回数・Direction・Distanceを何度もSamplingするためRealtime Costが高い。そこで「全部を近似する」か「全部をPath Traceする」かではなく、Scatter Orderごとの役割分担を行う。

## 3. Key Observation — Geometry detailは初期Scatterに集中する

講演の観察では、典型的なAssetで重要なDirectionalityやThin-feature detailの多くは、0 bounce / Single Scattering側が強く担う。一方、Higher-order Multiple ScatteringはよりDense / Softな見た目へ寄り、Diffusion Approximationと相性が良い。

![Hybrid SSS Pipeline](./images/sss__hybrid_pipeline_reconstructed_ja.svg)

*図: Geometry依存の強い0 / 1 ScatterをRay Tracingし、高次ScatterをDiffusionへ分担するHybrid構造。*

したがって基本設計は次になる。

1. Zero scattering / Boundary contributionをRay-basedに扱う。
2. Exactly one scatteringをGeometry-awareに明示計算する。
3. Higher-order multiple scatteringはDiffusion Profileで近似する。
4. 最終的に両者をEnergy accountingを壊さない形で合成する。

この分解は「Ray数を減らす」だけではない。**誤差が視覚的に目立つScatter OrderへRay Budgetを集中させる**設計である。

## 4. Single Scattering Routine — Boundaryを知ってSampling Domainを縮める

Entry Transmission BSDFをSampleしてObject内部へRayを入れた後、まず反対側のBoundaryまでTraceしてDistance `d0`を得る。Homogeneous MediumではTransmittanceがExponentialになるため、Scatter DistanceはInverse Transform Samplingできる。

しかし通常のInfinite-domain Exponential Sampleをそのまま使うと、`d0`より先を引いたSampleはGeometry外へ出てしまい無駄になる。そこでSampling Domainを`[0, d0]`へRenormalizeし、Object内部で成立するSampleへ確率質量を集中させる。

![Single Scattering Routine](./images/sss__single_scatter_routine_ja.svg)

*図: Entry → Boundary距離取得 → Truncated distance sample → Phase sample → Exit / Light evaluationの流れ。*

Single Scatter Routineの概念フローは次の通り。

1. Transmission BSDFをSampleしてInternal Rayを生成。
2. Opposite BoundaryまでTraceし`d0`を取得。
3. Zero-scatter Boundary Contributionを評価。
4. `[0, d0]`内でScatter Distance`t0`をSample。
5. Scatter PointでHenyey-Greenstein Phase FunctionをSample。
6. 新DirectionへRayを飛ばし次Boundaryまでの距離を調べる。
7. Exactly-one-scatterとして成立するPathだけを評価し、Higher-order側はこのRoutineから分離する。
8. Exit Transmission + Lighting Sampleを評価する。

Sourceでは、Distanceを先にSampleして`TMax`を短くする低Cost側と、先にBoundaryを正確に取ってVarianceを抑える側のTrade-offも扱われる。つまりRay order自体がQuality / Cost knobになる。

## 5. Failure — Burleyをそのまま足すとSingle Scatterを二重計上する

Hybrid化の初期実装では、Explicit Single Scatteringへ通常のBurley Diffusion Profileをそのまま加えると、結果がOver-saturated / Too brightになった。

理由は単純で、Burley Profileが**Single + Multipleを含むFull Scattering Response**だからである。Explicit Singleを別途計算した時点で、Full Profileに含まれるSingle成分と重複する。

![Multiple-only Diffusion](./images/sss__multiple_only_profile_ja.svg)

*図: Full DiffusionからSingle-scattering componentを除きHigher-orderだけを残すEnergy accounting。*

Energy conservationの観点では次の分解を目指す。

```text
Full Diffusion
= Single Scattering
+ Higher-order Multiple Scattering
```

したがってHybrid側では、

```text
Multiple-only Diffusion
= Full Burley
- Single-scattering Profile
```

とする。

講演ではScattering eventをSingle-scattering albedo `α`に関するTaylor seriesとして捉え、1次項をSingle Scatter成分として解析的に取り出す方向を説明する。Burley式を`α`の関数へ変換するため、Surface albedoと`α`の関係は独自Monte Carlo simulationでFitしている。

重要なのは数式そのものより、**近似を混ぜるときに各ApproximationがどのScatter Orderを既に含むかを明確化する**ことにある。

## 6. Geometry-aware Heuristic — Diffusionを信頼する場所を選ぶ

Multiple-only Profileへ直しても、DiffusionのSemi-infinite / Flat Assumptionは残る。Thin Ear、Leaf、Thin slabのような領域では、Higher-order側でもDiffusionが過剰にEnergyを残す可能性がある。

完全なThickness / Topology解析をRealtimeで追加するとCostが上がるため、SourceではSurface Normal derivativeを「FlatnessのProxy」として利用する。

![Geometry-aware Diffusion Blend](./images/sss__geometry_heuristic_ja.svg)

*図: Normal variationが大きい領域でDiffusion trustを下げるHeuristic。*

- Normal variationが小さい: Broad / Flatな領域とみなしDiffusionを比較的信頼する。
- Normal variationが大きい: Edge / Thin / Curved featureの可能性が高いとしてDiffusion Contributionを弱める。

これはGeometry Thicknessを正確に測っているわけではない。Source自身も、完全なGeometry knowledgeをDiffusionへ入れる代わりのPerformance-oriented heuristicとして説明している。したがって「Normal derivative = Thickness」と一般化してはいけない。

## 7. ReSTIR — LightではなくInternal DirectionをReuseする

Single ScatteringのVarianceは、Volumeへ入るTransmission / Refraction Directionをどれだけ良く選べるかに強く依存する。重要度にはRadiance strengthとScattering / Exit distanceが関わる。

この講演ではReSTIRをMany-light Samplingそのものではなく、**Boundary Termに寄与しやすいTransmission Directionの選択**へ適用する。

![ReSTIR direction reuse](./images/sss__restir_reconstructed_ja.svg)

*図: Transmission Direction SampleをReservoirへ入れ、Temporal / Spatial reuseする構造。*

Key DesignはBoundary TermをRIS target `p_hat`へ使うことにある。Reservoirから選択したDirectionを使う際、Weightが求めたいEstimatorと噛み合うため、Directionを使ってBoundary Termを再評価するための追加Geometry Rayを抑えられる。

Sourceの具体的なReuseは次の通り。

- Temporal reuse
- Screen-space Spatial reuse
- Standard `3×3` region内のSpatial reuse
- ReservoirへTransmission sampleをStreaming

講演ではRoutineのConstant overheadを**1 boundary-term sample / 1 extra ray per frame**として説明する。Sample数を増やす場合も各Transmission BSDF sampleをReservoirへ通し、少数Sampleの実効品質を上げる。

ここでもReSTIRは魔法のNoise removerではない。History / Spatial compatibilityやDisocclusion時の挙動を含めて評価すべきReuse機構である。

## 8. Lighting estimatorは固定しない

Hybrid SSS AlgorithmはUnderlying Lighting Systemを1つに固定していない。Irradiance / Radiance estimationとしてSourceは複数の候補を挙げる。

- LTC irradiance + ratio shadow estimator
- Sample-based many-light lighting
- 1-sample Monte Carlo integration
- ReSTIR
- Screen-space cache
- Probe cache
- Hash-grid cache

つまりSSS側は「Lightをどう選ぶか」より、得られたIrradiance / RadianceをGeometry-aware Single ScatterとDiffusionへどう接続するかを中心にする。Lighting samplerが改善されれば、SSS側もそのBenefitを受けられる構造になっている。

## 9. Performance — 何が2.38 msに含まれるか

![Hybrid ReSTIR SSS Performance](./images/sss__performance_reconstructed_ja.svg)

*図: Sourceで提示されたRTX 5090 / 1080p条件のWorkload snapshot。*

SourceのPerformance Analysisは以下の条件で提示される。

- Resolution: `1080p`
- AA: `DLAA`
- GPU: `RTX 5090`
- Scene: `13.74M triangles`
- Main path-tracing kernel: `2.38 ms`
- SSS vertex: 約`4 ray casts`
- そのうち`2 shadow rays`

この数字はSSSだけを孤立させたUniversal Costではない。Primary hit、NEE shadow、Diffusion Profile用Geometry Sample、Explicit Light Sample、Single-scattering内部Rayなどを含む講演SceneのKernel構成として読む必要がある。

SourceではSingle-scattering routine自体について`2 regular rays + 2 shadow rays`というWorkload説明も行う。Shadow rayは`ACCEPT_FIRST_HIT_AND_END_SEARCH`のようにFirst-hitで終了できるRayとして扱われる。

## 10. Path-traced frameworkがLayered Geometryを自然に扱う

Ray-based Transportを残したBenefitはThin Geometryだけではない。講演SceneではGlasses越しのFace SSSや、Separate glass geometryであるCornea、その後ろのSSS MaterialとしてのChoroidなど、Refraction / Layered Geometryを同じPath-tracing frameworkへ載せている。

Reflection GI側はScene例で最大8 bounceまで許容したケースも示される。ただしこれはSSS Hybrid Algorithmそのものの必須Bounce数ではなく、講演Scene全体のPath-tracing設定である。

## 11. Limitations — Hybrid化してもDiffusion由来の誤差は残る

Hybrid化によってDiffusion-onlyよりGeometry detailへ強くなるが、Higher-order Multiple Scatterを依然としてDiffusionへ任せる以上、DiffusionのMaterial Assumptionは完全には消えない。

Sourceは複雑なLayered MaterialでGround TruthとのColor mismatchが残る例を示す。Diffuse TransmissionとSpecular Reflectionが組み合わさり、Incoming Direction依存のTransmission Weightを持つようなMaterialでは、Burley Profile生成時のAssumptionと実際のTransportが一致しない。

また極端にDenseならDiffusionが得意で、極端にSparseならSingle Scatterが支配しやすいが、その中間密度ではHigher-order Energy / Color BleedをDiffusionだけで補う近似誤差が目立つ場合がある。

したがって本手法は「Random Walkと同一」ではない。**Random Walkへ近づくために、誤差の大きい部分だけをPath Traceし、残りをApproximationするProduction compromise**として理解するのが適切である。

## 12. 実装時に見るべきDecision Trail

この資料から実装判断として持ち帰りやすいのは、個別Equationより次の順序である。

1. Diffusion-onlyのFailureをGeometry Scale / MFP / Curvatureで特定する。
2. Scatter Orderを分解し、どのOrderがVisual detailを支配するかを見る。
3. 0 / 1 ScatterへRay Budgetを集中する。
4. Full Diffusionをそのまま足さず、Energy overlapを除く。
5. Higher-order側でもGeometry Assumptionが壊れる場所をHeuristicで抑える。
6. ReSTIRでExpensive Direction SampleをTemporal / Spatial reuseする。
7. PerformanceをRay countだけでなくKernel全体のWorkloadとして測る。

この順序を崩すと、たとえばReSTIRだけ導入してVarianceは減ったがDiffusion Double Countが残る、あるいはRayを増やしたのにThin GeometryでHigher-order Diffusionが依然としてOvershootするといった問題が残る。

## 13. Production向けチェックポイント

実装・検証では少なくとも以下を分離して測る。

- Diffusion-only vs Hybrid vs Random-walk Reference
- Thin / Thick Geometry
- Low / Medium / High Mean Free Path
- Flat / Highly Curved Surface
- Zero / Single / Higher-order contribution
- Temporal reuse ON / OFF
- Spatial reuse ON / OFF
- Camera cut / Disocclusion
- Layered transmission / refraction
- Kernel timeとRegular ray / Shadow ray内訳

画質比較では「柔らかく見えるか」だけでなく、Ear / Nose / Eyelid / Thin slabのLight bleed量、Color conservation、Back-side leakage、Temporal stabilityを見る必要がある。

## 14. まとめ

Hybrid ReSTIR SSSの本質は、Realtime SSSを1つのTechniqueで全部解こうとしないことにある。

- Diffusionは高速だがGeometryを直接知らない。
- Random WalkはGeometry-awareだがRealtimeには高価。
- 初期ScatterはGeometry detailへ強く効くためRay Tracingする。
- Higher-orderはMultiple-only Diffusionへ任せる。
- Normal derivativeでDiffusionを信頼しにくい場所を抑える。
- ReSTIRでTransmission Direction SampleをReuseし、少ないRayを有効活用する。

結果として、**必要なTransport Orderだけを正確に解き、残りをSource-backed Approximationへ落とす**というRealtime Renderingの典型的なCost / Quality分解になっている。

## 情報境界・未解決事項

- Normal derivativeはThicknessの正確な推定ではない。
- Multiple-only DiffusionでもLayered MaterialのColor mismatchは完全には消えない。
- `2.38 ms`はRTX 5090 / 1080p / DLAA / 13.74M trianglesのSource Scene条件である。
- ReSTIRの1 extra ray / frameという説明も講演Routineの構成に紐づく。
- Source外のConsole / Mobile適用性、他GPUでの速度、Unity / Unrealへのそのままの移植可否は本資料からは保証できない。
