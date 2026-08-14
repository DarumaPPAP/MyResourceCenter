# Physically Based and Unified Volumetric Rendering in Frostbite

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full (physical pages 1-57)
coverage_status: complete
language: ja
-->

## この資料で分かること

- Distance/height fog、screen-space light shafts、particlesを個別Effectのまま積み上げず、同じParticipating Mediaの物理量へ戻す理由。
- Camera frustum aligned 3D texture、すなわちFroxelとV-Bufferへmedia dataを集め、既存のtiled lightingへ接続する方法。
- `absorption`、`scattering`、`extinction`、`albedo`、`phase g`、`emissive`をmaterial authoringとruntime bufferの共通契約にする方法。
- 1 sample / FroxelをTemporal Integrationで支える具体策と、material animation・moving lightでtrailが残る境界。
- Source上で`Wrong`とされたsingle-transmittance accumulationを、Froxel depth内の解析積分へ置き換えるDecision Trail。
- Mitsubaとの比較を「数値誤差が証明された」と誇張せず、原資料が実際に示すvalidation範囲で読む方法。
- PS4 900p / 64 depth slicesの条件で、8×8と16×16 volume tileがどのstage costを変えるか。
- Volumetric shadow mapをcommon light shadow systemへ組み込み、particlesをatomic voxelizationする方法。

## 出発点 — 個別Effectを同じParticipating Mediaへ戻す

講演時点のFrostbiteでは、volumetric表現が次のような別々の仕組みに分かれていた（pages 4–8）。

- Global distance / height fog
- Screen-space light shafts
- Particles
- Billboard、analytic fog / light scattering、splatting、light volumeなどの先行実装

これらの手法が無価値という主張ではない。問題は、局所的なdustやexplosion、広域fog、light shaftを別の特殊Effectとして扱い続けると、material parameter、lighting、shadow、opaque / transparent / particle間のinteractionが一つの契約へ収束しにくいことにある。

Sourceが置いた要求は次の通り。

| 要求 | 意味 |
|---|---|
| Physically based volumetric rendering | 見た目用の任意値でなく、吸収・散乱・位相など意味のある量を使う |
| Decouple material from lighting | Density/material生成と、どのLightで照らすかを分ける |
| Coherent results | Effectごとに光の振る舞いが変わる状態を避ける |
| Unified interactions | Regular / volumetric shadow、opaque、transparent、particlesを同じ系へ接続する |
| Art-direction freedom | 物理量の意味を保ちつつ、productionで扱える入力にする |

結論でSourceは、Participating Media material definitionとlighting/shadow interactionをまとめたframeworkを、Frostbiteで今後使う方針としている（page 45）。ただし、これは「すべてのvolumetric問題が完成した」という宣言ではない。Temporal、reflection、transparent shadow、4K scalingなどはFuture Workに残る。

## 物理モデル — 吸収・散乱・透過を同じ量で扱う

Single scatteringの基本は、cameraからsurfaceまでの透過と、view ray途中で発生するin-scatteringを同じtransmittanceで扱うことにある（page 11）。

```text
Tr(x, xs) = exp(- integral[0..s] sigma_t(x) dx)

Li = surface contribution through Tr
   + integral along view ray of in-scattered light through Tr

Vis(x, light) = regularShadowMap(x, light)
              * volumetricShadowMap(x, light)
```

ここで、volumetric shadowはregular shadowの置き換えではなく、surface occlusionへmedia内の透過を掛け合わせる要素である。

Material contractは次の通り（page 15）。

| 量 | Source表記 | 関係 / 単位 |
|---|---|---|
| Absorption | `σa` | m⁻¹ |
| Scattering | `σs` | m⁻¹ |
| Extinction | `σt` | `σs + σa` |
| Albedo | `ρ` | `σs / σt` |
| Phase | `g` | 散乱方向の非対称性 |
| Emissive | `σe` | irradiance · m⁻¹ |

Artistは`{absorption, scattering}`または`{albedo, extinction}`でauthoringできる。Source自身が「Artistが意味を理解するtrainingが重要」と強調しており、単にUIのparameter名を変えるだけでは成立しない。

## Froxel / V-Buffer — 3段のData Flow

Camera frustumへalignした3D textureを使い、そのworld-space voxelを**Froxel（frustum voxel）**と呼ぶ（page 12）。

Frostbiteは16×16 tileのdeferred lightingを持つため、volume tileをlight tileへalignし、culling済みlight listを再利用する。Volume tileは8×8や4×4へ細かくでき、講演のdefaultは**8×8、64 depth slices**。画面解像度をtileで割るinteger divisionには補正が必要とされる。

![Unified Volumetric RenderingのData Flow](./images/frostbite_vol__unified_pipeline_reconstructed_ja.svg)

*原資料pages 12–20, 27–31の技術内容を基に日本語で再構成。*

Core pipelineは3段である（pages 13–18）。

1. Participating Media material propertiesをFroxelへvoxelizeする。
2. 各Froxelでlight scatteringとextinctionを評価する。
3. View ray方向へfront-to-back integrationし、sceneへ適用する。

### V-Bufferの内容

Depth fog、height fog、local fog volume（density texture有無を含む）をV-Bufferへ書く。FormatはRGBA16F 2本。

| Buffer | R | G | B | A |
|---|---|---|---|---|
| PM properties 0 | Scattering R | Scattering G | Scattering B | Extinction |
| PM properties 1 | Emissive R | Emissive G | Emissive B | Phase `g` |

ここでは複数phase lobeを持たず、`g`はaverage。Extinction `σt`は講演時点でwavelength independentという制約がある。これらを完成済みFeatureとして拡張解釈してはいけない。

## Lighting — 既存Light Listを再利用し、Shadowを積にする

各FroxelはPM propertiesを1回sampleし、scattered lightとextinctionを評価する（pages 18–20）。

- Indirect light: local fog volume中心のFrostbite diffuse SH light probeを使い、phase functionをSH cosine lobeとして積分する。
- Sun: cascaded shadow mapsをsampleする。
- Local lights: tiled-lighting codeとpost-culling forward tile light listを再利用する。
- Scatteringが無いFroxelではlocal light処理をskipする。
- Shadow: regular shadow mapとvolumetric shadow mapの両方を使う。

出力はscattered light to camera RGBとextinctionを持つRGBA16F scattering/transmittance buffer。MaterialのvoxelizationとLight evaluationを分けることで、同じdensity fieldを異なるLightへ接続できる。

## Temporal Integration — 安さとTrailを同時に記録する

1 sample / Froxel / frameでは、強いmaterialやshadowをunder-sampleし、camera motionでaliasingが出る（pages 21–26）。Sourceの採用策は次の組み合わせ。

1. Halton sequenceでsample位置をjitterする。
2. 同一view ray上では同じoffsetを使う。
3. Scattering sampleとmaterial sampleを同期してjitterする。
4. Previous frameのscattering / extinctionを現在Froxelへreprojectする。
5. Current sampleを5%としてprevious historyとblendするEMAを使う。
6. Previous positionがfrustum外ならhistoryをskipする。

![Temporal Volumetric IntegrationのData Flow](./images/frostbite_vol__temporal_reprojection_reconstructed_ja.svg)

*原資料pages 21–26の技術内容を基に日本語で再構成。*

この方法は低sample密度を時間方向へ分散するが、Sourceは残る問題も明示する。

- Material animationがtrailを残す。
- Moving lightがtrailを残す。
- 複数volumeのintersectionをどう扱うか。
- Fluid simulationのようなanimated volumeをどう扱うか。

`velocity`を使ったreprojectionとneighbour clampingは問い/検討案として列挙されるだけで、採用済み解ではない。したがって、この資料を「Temporal artifactを解決した方式」と要約するのは誤りである。

## Final Integration — Single transmittance sampleを捨てる

Sourceが明確にrejectするのは、各Froxelのscattered lightを現在のtransmittanceへ単純加算し、Froxel終端のtransmittanceだけで更新するcodeである（page 28）。

```text
Wrong:
  accumulated.rgb += scatteredLight * accumulated.transmittance
  accumulated.transmittance *= exp(-extinction * stepLength)
```

問題は、single scattered-light sample `S`そのものではなく、Froxel depth内のtransmittance変化をsingle sampleで代表させることにある。高extinctionではenergy-conservativeにならない。

そこで、Froxel depth `D`内では`S`と`σt`を一定とし、lightingをtransmittanceに関して解析積分する（page 29）。

```text
integral[0..D] exp(-sigma_t * x) * S dx
  = (S - S * exp(-sigma_t * D)) / sigma_t
```

![Energy-conservative integrationの原資料page](./images/frostbite_vol__029_original.png)

*Original Figure — hash検証済みPDF page 29のrender。高extinction時のfailure、rejected code、採用した積分式そのものがEvidenceのため再描画していない。*

この修正は、volumetric shadow適用時のlight leakingも改善する比較へつながる（page 30）。ただし、Sourceは全Scene・全Densityでartifactが消えるという一般保証を与えていない。

## Scene適用とValidation — 見た目の比較を数値精度へ誇張しない

Final PM volumeが持つ`{Li, Tr}`はpre-multiplied color/alphaに似た形でsceneへ適用される（page 31）。

- Opaque surface: per pixelで適用。
- Transparent surface: per vertexでvolumeを評価し、per pixelで適用。

Validationでは、Mitsubaのphysically based path tracerと条件を揃える。Sourceが明記する条件はsingle scattering only、exposure等。Scene 1ではlight above / light inside、Scene 2では`g=0` / `g=0.9`についてrenderとluminance gradientを並べる（pages 32–34）。

![FrostbiteとMitsubaの原資料比較](./images/frostbite_vol__033_original.png)

*Original Figure — hash検証済みPDF page 33のrender。Frostbite / Mitsubaのrenderとluminance gradientがEvidenceのため再描画していない。*

資料にはnumeric error、PSNR、許容thresholdは無い。この比較から言えるのは、同条件でreferenceを並べるvalidation手順を採ったことと、Sourceが示したvisual resultまでである。「数値的に一致した」「誤差ゼロ」とは結論できない。

## Performance — XY Froxel解像度をQuality Knobとして読む

講演の主なPerformance例は次の条件（pages 35–36）。

- Platform: PS4
- Resolution: 900p
- Depth: 64 slices
- Sun + shadow cascade
- 14 point lights
- そのうち2 lightsがregular + volumetric shadow
- 6 local fog volumes
- すべてdensity textureあり

| Stage | 8×8 volume tile | 16×16 volume tile |
|---|---:|---:|
| PM material voxelization | 0.45 ms | 0.15 ms |
| Light scattering | 2.00 ms | 0.50 ms |
| Final accumulation | 0.40 ms | 0.08 ms |
| Application（Fog pass） | +0.1 ms | +0.1 ms |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8時のLight scattering 2.00 msは、次の内訳として示される。

| Component | GPU time |
|---|---:|
| Local lights | 1.1 ms |
| + Sun scattering | +0.5 ms |
| + Temporal integration | +0.4 ms |

16×16は速いが、XY方向のFroxelが粗くなる。Sourceが示す読み方は「速い設定を固定する」ことではなく、high/low frequency media、local lights、emissiveの必要性に合わせてuse caseを計画すること。

## Volumetric Shadow Maps — Secondary rayの透過を保存する

Heterogeneous mediaでは、light位置の`σt`だけでsecondary rayのattenuationを近似できない（page 51）。Cameraから見えるFroxelだけではout-of-view shadow casterも欠落する。

Sourceの構成（pages 38–41, 50–52）:

- Frustum-orientedな3-level extinction clip-mapを追加し、out-of-view casterのextinctionを保持する。
- Volumetric shadow mapは3D textureへtransmittanceを保存する。
- Point / spot lightsへortho / perspective mappingを用いる。
- Common light shadow systemへopaque、particles、Participating Mediaを入れる。
- Regular shadow visibilityとvolumetric transmittanceを掛け合わせる。

![Volumetric Shadow Map Architecture](./images/frostbite_vol__shadow_architecture_reconstructed_ja.svg)

*原資料pages 11, 38–41, 50–52の技術内容を基に日本語で再構成。Page 38がortho/perspectiveとpoint/spotの個別対応を明記しないため、図でも対応を推測していない。*

PS4でのSource値:

| Workload | GPU time |
|---|---:|
| 32³ volumetric shadow map / spot light | 0.04 ms |
| 32³ volumetric shadow map / point light | 0.14 ms |

この値にはresolution、map size、platformの条件が付く。他のGPU、map size、light countへの保証値ではない。

## Particle Shadows — Atomic VoxelizationとExtinction保存

Particleはsunのcascaded translucent shadowを持つ一方、local lightとのinteractionにはvolumetric shadow mapが必要になる（pages 52–56）。Shadow receiverはopaque、transparent、other effects、particles、Participating Mediaにまたがるため、particle extinctionをvolumeへvoxelizeする。

実装順:

1. Intermediate UINT cascaded extinction volumeをclearする。
2. Particle contributionをvoxelizeする。
3. `InterlockedAdd`で同一voxelへの並列writeを統合する。
4. `1.0f extinction → 2048u`のmappingを使う。
5. UINT volumeをFloat16 extinction volumeへconvert / addする。

ただしatomicに足すだけではscale-consistentにならない。大きいvoxel cascadeでは、同じparticleが同じvoxelへ書く回数が増え、over-shadowする。Sourceはparticleの`σt`をunit cube基準とし、per-voxel contributionを次で正規化する（page 56）。

```text
sigma_t' = sigma_t / (voxelCount * voxelVolume)
```

![Particle Voxelization Process](./images/frostbite_vol__particle_voxelization_reconstructed_ja.svg)

*原資料pages 52–56の技術内容を基に日本語で再構成。*

Voxel footprintは4方式を比較する。

| Method | Source上の位置づけ |
|---|---|
| Point | 比較対象 |
| 2×2×2 cube | 比較対象 |
| Trilinear | Default |
| Sphere | High-quality option、per-emitterで選択 |

![Particle voxelization methodの原資料比較](./images/frostbite_vol__054_original.png)

*Original Figure — hash検証済みPDF page 54のrender。4 methodの見た目とDefault / High-quality label自体がEvidenceのため再描画していない。*

Particle volumetric shadowはsoftでsharp detailを持たず、高extinctionのmoving lightではflickerし得る。Quality optionを上げればこの制約がすべて消えるとはSourceは述べていない。

PerformanceはPS4で次の通り（page 41）。

| 1k particle voxelization | GPU time |
|---|---:|
| Default quality | 0.03 ms |
| High quality | 0.25 ms |

## Production範囲とFuture Work

Sourceはproduction適用と未完了項目を分けている。

| 状態 | 内容 |
|---|---|
| Production使用 | Fourier opacity mapsによるsun / particle scatteringとself-shadowing |
| Production使用 | 改良されたphysically based sky / atmosphere（Frostbite、Ghost、DICEの協業。複数titleを例示） |
| Future Work | Area light solid angleに関するphase function integral |
| Future Work | Reflection viewへの組み込み |
| Future Work | Graph-based material definition、GPU simulation、streaming |
| Future Work | Better temporal integration、sun volumetric shadow、transparent surface shadow |
| Future Work | V-Buffer packing、particle voxelization、shadow-map generation最適化 |
| Future Work | 4K screenへ効率的にscaleする方法 |

「Future Workにある」ことを、この講演時点で実装済みと読み替えてはいけない。

## Decision Trail

| 問題 | 試行 / 代替 | 採用判断 | 得たもの / 残る制約 |
|---|---|---|---|
| Fog、shaft、particleが別Effect | Billboard、analytic、splatting等の個別手法 | Physically meaningful PM materialへ統一 | Material / lighting / shadowを共通化。Artist trainingが必要 |
| Volume lightingでlight cullingを重複したくない | Volume専用の全Light評価 | Froxel tileをtiled deferred lightingへalign | Culled light list再利用。Tile resolutionとdivision補正が必要 |
| 1 sample / Froxelがmotionでaliasing | Spatial sample数を増やす代わりにTemporal history | Halton jitter + synchronized sample + reprojection + EMA | Costを抑えるがdynamic material / moving light trailが残る |
| Single transmittance sampleがenergyを壊す | Source上で`Wrong`のfront-to-back update | Froxel depth内を解析積分 | High-extinction挙動を改善。Froxel内一定という近似範囲 |
| Heterogeneous mediaのsecondary shadow | Light位置`σt`による近似 | 3D transmittance volumetric shadow map | Correctなray attenuationへ近づく。Map生成・ray march cost |
| Particle並列writeとcascade scale | Direct accumulation | UINT `InterlockedAdd` + per-volume normalization | Atomic consistencyとextinction conservation。High-quality footprintは高Cost |

## 情報境界

- Primary SourceはGoogle Drive登録`Frostbite PB and unified volumetrics.pdf`の全57 physical pages。
- Original PDF 6,934,939 bytesを取得し、SHA-256 `cfe9a8d40d3eaec06686bc24d7df8b5f6b88e54ee42c41d60291bbdfbd852a0d`を確認した。Source access exceptionはない。
- 全57ページをtext extractionとrenderの両方で監査した。Page単位hashとEvidence Ledgerは`sources/evidence/DOC-3647B41168E7/`に保持する。
- Original Figure 3件はhash-verified PDFをPoppler 26.05.0で1280 px幅にrenderしたもの。視覚比較そのものがEvidenceなのでSVGへ置換していない。
- Reconstructed SVG 4件はRepresentation Decisionでrelation / data flowが主題と判定したClusterだけを図化した。性能値や未採用案を追加していない。
- PS4、900p、64 depth slices、scene light/fog構成、tile size、map size、particle count、qualityを伴う数値は、その条件に限定される。
- Mitsuba比較はSourceのvisual validation。numeric errorや一般的なreference一致を意味しない。
- `velocity reprojection`、neighbour clamping、transparent shadow、reflection support、4K scaling等の未完了項目を、一般論で補完していない。
