# Physically-Based & Unified Volumetric Rendering in Frostbite — PPTX / Speaker Notes版

> **Source-faithful rebuild**  
> Primary Source: `Frostbite PB and unified volumetrics.pptx`  
> Google Drive ID: `1OkbS7E0wkly1drrra9afwBK1Zco8bT_k`  
> Source size: **161,581,047 bytes**  
> Source Units: **57 slides**  
> Speaker Notes: **57 / 57 checked; 52 substantive**  
> Visual review: **57 / 57**  
> Document ID: `DOC-A8BE92FD5EEA`

## Source boundary

この文書は、Sébastien HillaireによるSIGGRAPH 2015 *Advances in Real-Time Rendering*講演のPPTX原本だけを正本として再構築している。PDF版と同じ57-slide sequenceを持つが、PPTXには講演者のSpeaker Notesが含まれており、設計理由・実装上の判断・制約・将来課題が追加されている。そのため、PDF版からの再要約ではなく、PPTXのslide text / embedded visuals / Speaker Notesをslide順に再監査した。

講演時点のFrostbite、PS4、900pなどの性能値や「future」記述は**2015年当時のSource claim**として保持し、現在のFrostbiteや他engineへ自動的に一般化しない。

---

## 1. 目的 — 従来のFog/Light Shaft/Particlesを統一されたPBR volumetricへ拡張する（slides 1–10）

### slides 1–4 — 背景

- FrostbiteはすでにPhysically Based Renderingへ移行しており、講演はその次の課題としてvolumetric renderingを扱う。
- 当時のvolumetric機能は主に**global distance/height fog、screen-space light shafts、particles**に限定されていた。
- Speaker Notesは「既存手法が悪い」のではなく、sky/atmosphere、large-scale fog、heterogeneous media、air scattering、scattering occlusionなど、より広い表現が必要だったという動機を明示する。

### slides 5–7 — 欲しかった表現とprevious work

目標は、以下を一つのproduction frameworkで扱えるようにすることだった。

- atmosphere / clouds
- varying-density participating media
- scattering events
- dense fog
- scattering occlusion / volumetric shadows

既存手法の整理では、analytic fog / analytic light scatteringは高速だがshadowやheterogeneous mediaに弱く、screen-space light shaftは高品質でもsun/skyがscreen上に見えている必要がある、とNotesで補足される。Splatting/light volumesやWronskiのVolumetric Fogも参照するが、Frostbite側はよりphysically-basedで、かつ複数entity間のinteractionを統一したかった。

### slide 8 — Scope and motivation

Sourceが置く要件は三つ。

1. **Physically based volumetric rendering**
   - meaningful material parameters
   - materialとlightingの分離
   - coherent results
2. **Unified volumetric interactions**
   - lighting
   - regular shadow + volumetric shadow
3. **opaque / transparent / particles / participating mediaを同一frameworkで接続**

Speaker Notesは、light entity側に「scattering colour」を持たせるようなmaterial/lighting混在を避け、media parameterを理解可能な物理量としてauthoringすることを重要視している。

### slides 9–10 — Results / Outline

Results slideは映像主体。以降は `Volumetric rendering → Volumetric shadows → More volumetric rendering in Frostbite → Conclusion` の順で進む。

---

## 2. Single scatteringとFroxel volume（slides 11–14）

### slide 11 — single scattering

講演は**single scattering限定**で進む。Notesは、surface BRDFだけの場合よりparticipating mediaが複雑になる理由を次の順で説明する。

- lightからsample pointまでのtransmittance
- view ray上でscattered lightを積分
- 各sampleからcameraまでのtransmittance
- phase function
- regular shadow map（opaque）
- volumetric shadow map（participating media / volumetric entity）

つまりSourceの中心問題は、「各Froxelでlightを評価する」だけではなく、**view ray上の散乱と透過を一貫した形で積分すること**にある。

### slide 12 — clip-space volume / Froxel

Frustum-aligned 3D textureを使い、world spaceへ写したfrustum voxelを**Froxel**として扱う。

Frostbite側の既存構造:

- tiled-based deferred lighting
- light tile: **16×16 pixels**
- tileごとにculled light listを保持

Volumetric側:

- volume tileをlight tileへalignment
- forward light tile listのculling結果を再利用
- volume tile自体は8×8や4×4まで小さくできる
- default: **8×8 volume tiles / 64 depth slices**

Speaker Notesはメモリ目安も示す。

| Resolution | Froxel grid | RGBA16F texture目安 |
|---|---:|---:|
| 720p | 160×90×64 | 約7 MB |
| 1080p | 240×135×64 | 約15 MB |

この値は**1枚のRGBA16F texture**についてのNotes記載である。

![Froxel / light-tile relation](images/frostbite_vol_pptx__012_ja.svg)

### slides 13–14 — data flow / material stage

Sourceのpipelineは一貫して3段階。

1. **Material properties** — participating-media entityをvolumeへvoxelize
2. **Froxel Light Scattering** — scene light / shadow情報とmaterial volumeからscatteringを生成
3. **Final integration** — camera view ray方向へ積分し、sceneへ適用できる表現へ変換

slide 14は同じdata-flow図のStage 1強調版なので、adjacent buildとして統合している。

---

## 3. Participating-media material / V-Buffer（slides 15–17）

### slide 15 — material definition

Sourceが採用するmaterial parameter:

- absorption `σa` [m⁻¹]
- scattering `σs` [m⁻¹]
- phase `g`
- emissive `σe` [irradiance·m⁻¹]
- extinction `σt = σs + σa`
- albedo `ρ = σs / σt`

Artistは `{absorption, scattering}` あるいは `{albedo, extinction}` でauthoringできる。Notesは、PBR parameterは意味を理解しないまま使うと制御できないため、**artist educationが重要**だと明示する。

### slide 16 — PM properties voxelization

PM source:

- depth fog
- height fog
- local fog volumes
- optional density textures

これらを**V-Buffer**へvoxelizeする。material parameterは基本的にlinearに加算し、phase `g`だけ平均する。

V-Buffer layout:

| Texture | R | G | B | A | Format |
|---|---|---|---|---|---|
| V-Buffer 0 | Scattering R | Scattering G | Scattering B | Extinction | RGBA16F |
| V-Buffer 1 | Emissive R | Emissive G | Emissive B | Phase `g` | RGBA16F |

Source制約:

- single-lobe HG phase function
- extinctionは**wavelength independent**（当時の帯域/容量節約判断）
- emissive local fog volumeは、local lightとは一致しない安価なambient-like発光表現にも使える

### slide 17

同じdata-flow図のStage 2強調版。adjacent buildとして統合。

---

## 4. Froxel light scattering（slides 18–20）

### slide 18 — per-Froxel integration

各Froxelを1 threadが担当し、以下を生成する。

- scattered light to camera RGB
- extinction

Outputは`RGBA16F`。Notesで重要なのは、transmittanceではなく**extinctionを保持する理由**である。

- extinctionはlinear
- temporal integrationしやすい
- 最終段でenergy-conservativeなscattering integrationに使える

### slide 19 — Sun / Ambient / Emissive

- indirect: Frostbite diffuse SH light probe
- **1 probe at local fog volume centre**
- phase functionに対しSH cosine lobeとして積分
- sun: cascaded shadow mapsをsample

Notesは、sun shadowにexponential shadow mapを使わなくてもtemporal upsamplingで十分softにできた、というSource判断を記す。

### slide 20 — Local lights

- tiled-lighting codeを再利用
- forward tile light list post-cullingを利用
- materialにscatteringがなければlocal-light evaluationをskip
- shadowはregular shadow mapとvolumetric shadow mapを両方扱う

---

## 5. Temporal volumetric integration（slides 21–26）

### slides 21–22 — 問題

1 Froxel / frameあたり1 sampleでは、thick mediaやlocal-light contributionでunder-samplingが強く、camera motionやshadowによってaliasingが悪化する。slides 22は映像主体で、tree shadowのaliasingを示す。

### slide 23 — temporal solution

Sourceの手順:

1. Halton sequenceでsampleをjitter
2. 同じoffsetをview ray上のsampleへ適用
3. material sampleとscattering sampleを**同期してjitter**
4. previous scattering/extinctionをreproject
5. currentを**5%**混ぜるexponential moving average
6. previous frustum外ならhistoryを使わない

![Temporal integration](images/frostbite_vol_pptx__023_ja.svg)

### slides 24–25 — 結果

- before/after temporal integration
- local-light shadow aliasingがsoftになり、ちらつきが抑えられる

### slide 26 — 残課題

Sourceはtemporalを「解決済み」とはしていない。

- moving / animated local fog volumeがtrailを残す
- volume velocityでreprojectする案はあるが、**複数volume交差**ではdeep compositingと同種の問題になる
- fluid-simulationのようなanimated volumeはさらに難しい
- moving lightもtrailを残す
- neighbour colour clamping案だけでは完全解決しない

Notesはこの領域を明示的に**challenging R&D area**としている。

---

## 6. Final integration — “Wrong”からanalytic transmittance integrationへ（slides 27–31）

### slide 27

data-flow図のStage 3強調版。adjacent buildとして統合。

### slide 28 — naive accumulationはWrong

Near→farにscatteringを蓄積しtransmittanceを更新する素朴なcodeが示されるが、slide自身が**Wrong**と明記する。

問題は、slice内でtransmittanceが変化するのに、単一sampleの値として扱ってしまうこと。scatteringを先に足すかtransmittanceを先に更新するか、という順序変更だけでは解決しない。

### slide 29 — analytic integration

Notesは修正理由を詳しく説明する。

- scattered-light sample `S` は高価なのでslice内constant近似を維持
- 一方transmittanceはnear interfaceで1、far interfaceで `exp(-σt D)` へ連続変化する
- したがってslice depth `D` の範囲でtransmittanceに対してlightを**解析積分**する

Sourceが示す形:

`∫₀ᴰ exp(-σt x) S dx = (S - S exp(-σt D)) / σt`

これでsingle extinction sampleという制約の中でもconsistentなscattering resultを得る。

![Analytic integration correction](images/frostbite_vol_pptx__029_ja.svg)

### slide 30 — volumetric shadowとの組み合わせ

Improved integrationは、large depth slice + strongly-scattering mediaで発生していた**light leaking**も軽減する。

### slide 31 — scene application

Final volumeは `{scattered light reaching camera, transmittance}` を持ち、pre-multiplied color/alphaに近い形でsceneへ適用できる。

- opaque: per pixel
- transparent: 当時は**per vertex evaluation → per pixel application**
- Notesではtransparent側を将来per-pixelへ変えたいとしている

---

## 7. Mitsuba validationとPS4 performance（slides 32–36）

### slides 32–34 — validation

Referenceにはphysically-based path tracer **Mitsuba**を使い、single scattering / exposureなど条件を合わせる。

- scene 1: thick non-uniform participating-media layer、light above / inside
- scene 2: HG phase `g=0` と `g=0.9`

Sourceは概ねmatchしたと評価しつつ、thick / non-uniform caseではmaterial representationとvolumetric shadow discretizationに由来する差が残ることもNotesで認める。

### slides 35–36 — Performance: PS4, 900p

条件:

- PS4
- 900p
- 64 depth slices
- sun + shadow cascade
- 14 point lights
- 2 lights with regular & volumetric shadows
- 6 local fog volumes
- all with density textures

| Stage | 8×8 | 16×16 |
|---|---:|---:|
| PM Material voxelization | 0.45 ms | 0.15 ms |
| Light scattering | 2.00 ms | 0.50 ms |
| Final accumulation | 0.40 ms | 0.08 ms |
| Application (Fog pass) | +0.1 ms | +0.1 ms |
| **Total** | **2.95 ms** | **0.83 ms** |

8×8 light-scattering component:

- Local lights: **1.1 ms**
- +Sun scattering: **+0.5 ms**
- +Temporal integration: **+0.4 ms**

![PS4 performance](images/frostbite_vol_pptx__036_ja.svg)

Notesは、この差を「16×16が常に正解」とは扱わず、high/low-frequency media、local lights、emissiveなど**game/scene requirementごとに計画せよ**としている。またstatic sceneではscatteringをbakeしてemissive channelへ入れる案も示すが、これは講演時点のideaである。

---

## 8. Volumetric Shadow Maps（slides 37–41）

### slide 38 — VSM architecture

Volumetric shadowはcamera clip-space volumeだけではout-of-view casterを扱えないため、別のextinction volumeを用意する。

- cameraを追従する**3-level cascaded clip map**
- per-level voxel sizeはtweakable
- world-space snapping
- participating-media entityを再voxelize
- volumetric shadow mapはlightごとの3D textureで**transmittance**を格納
- extinction volumeをray marchしてtransmittanceを生成
- spot / point lightに応じてprojectionを選択
- NotesではVSMをatlas化し、single texture + UV scale/biasでbindしていると説明

### slide 39 — shared shadow system

Volumetric shadow mapは別個のeffectではなく、common light shadow systemの一部。

- opaque
- particles
- participating media

へ同じlight shadow情報として適用する。

### slide 40 — particle volumetric shadows

ParticleをvoxelizeしてVSM casterにする。

- point / blurred pointはnoisyで不採用
- default: **trilinear**
- high quality: particle sphereに含まれる全voxelへwriteするbrute-force寄り方式
- emitterごとにqualityを選択

### slide 41 — PS4 timing

Source表記は `32³ volumetric shadow maps`。

| Work | PS4 cost |
|---|---:|
| Spot-light VSM ray march | **0.04 ms** |
| Point-light VSM ray march | **0.14 ms** |
| 1k particles / default voxelization | **0.03 ms** |
| 1k particles / high-quality voxelization | **0.25 ms** |

Notesではpoint lightがspotより高価なのは、spotがslice-by-slice integrationなのに対しpointは各shadow voxelでfull raytraceしているため、と説明する。

---

## 9. Frostbite内の他Volumetric機能（slides 42–44）

### slide 43 — Particle / Sun interaction

Sunに対しては**Fourier Opacity Maps**を使い、particlesのhigh-quality scattering / self-shadowingを行う。

Notesはこれをunified frameworkの完全な一部とはせず、sun qualityのための**special case**として説明する。既存translucent shadowはopaqueへ影を落とせてもparticle self-shadow / scatteringを扱えなかったため追加された。

### slide 44 — physically-based sky / atmosphere

- Elek 2009を改善した方式
- Bruneton 2008よりsimple / fastというSource framing
- Frostbite / Ghost / DICE collaboration
- production examples: *Mirror’s Edge Catalyst*, *Need for Speed*, *Mass Effect Andromeda*

Notesでは、artistがatmosphere propertyを設定するとsun positionに応じてscattering/skyが適応し、atmosphere変更時のprecomputed lookup-table更新は複数frameへ分散できると説明する。

---

## 10. Conclusion / Future work（slides 45–48）

### slide 45 — conclusion

Sourceの結論:

- physically based volumetric rendering
- participating-media material definition
- lighting / shadowing interaction
- participating media / volumetric shadows / particles / opaque surface等を扱う、よりunifiedなframework

「future Frostbite gamesで使用する」という文言は**2015年講演時点の計画/Source claim**として保持する。

### slide 46 — Future work

列挙された未解決/改善対象:

- phase-function integral w.r.t. area-light solid angle
- reflection viewsへのinclusion
- graph-based material definition
- GPU simulation / streaming
- better temporal integration
- sun volumetric shadow
- transparent surfaceからのtransparent shadow
- V-Buffer packing
- particle voxelization optimization
- VSM generation optimization
- efficient 4K scaling

### slides 47–48 — references / Q&A

ReferencesにはPBR、Wronski14、Karis14、Jansen10、Salvi10、Elek09、Bruneton08などSourceが使用した系譜が並ぶ。Q&A slideはFrostbite rendering teamやgame teamsへのacknowledgementとspeaker contactを含む。

---

## 11. Bonus slides — Volumetric shadow / particle voxelization詳細（slides 49–57）

### slide 49

`Bonus slides`区切り。独立技術内容がないため`omitted-with-reason`だが、50–57は全て保持する。

### slide 50 — VSM debug / voxel traversal

Notesで追加される重要情報:

- VSM debug view examples: **32×32×32 / 48×48×48**
- voxel intersectionには**Amanatides & Woo 1987**のvoxel traversalを使用
- small-step brute-force ray marchよりcleanで安価なdebug viewを得るための実装判断

### slide 51 — volumetric shadowの必要性

- secondary rayを正しくshadowするために必要
- heterogeneous media densityを扱う上でも重要
- VSMがないlightでは、light positionの`σt`をconstantと仮定する近似案をNotesが示すが、over/under-shadowになる

### slides 52–53 — Particle → local-light volumetric shadow

Sun向けtranslucent shadowは既にあったが、local lightsではvolumetric shadow mapを使うためparticle voxelizationが必要。

Particle voxelization pipeline:

1. intermediate UINT cascaded extinction volumeをclear
2. `particleCount` compute threadsでvoxelize
3. `InterlockedAdd`でatomic accumulation
4. UINT extinctionをFloat16 extinction volumeへconvert/add

数値mapping:

- extinction **1.0f → 2048u**
- `[0,2048] UINT → [0,1] float`

### slide 54 — voxelization methods

- point: noisy
- 2×2×2 cube / blurred variants: quality不足
- trilinear: default、softでpoppingが見えにくい
- sphere: high-quality option、particle area内の全voxelへwrite

### slide 55 — limitations

- soft shadows中心、sharp detailは出ない
- high extinction + moving lightでflicker
- high-quality sphere voxelizationはexpensiveかつthread divergenceが大きい
- Notesはhierarchical pre-pass / GPU compute work spawningのような方向をinvestigation candidateとして挙げる

### slide 56 — extinction-conservative normalization

Coarse clip-mapではparticleが同一voxelへより頻繁にwriteし、そのままだとovershadowする。

Sourceの考え方:

- artistはunit cubeに対するextinction probabilityをauthoring
- voxelization時はvoxel count / voxel volumeを考慮してextinctionを配分
- clip-map levelが変わってもshadow strengthをconsistentに保つ

### slide 57 — Results

Particle self-shadowingとopaque surfaceへのshadow castを示すvisual resultで締める。

---

## 12. PPTX Speaker Notesから得られる追加情報

PDF版に比べ、このPPTX Sourceでは特に次の設計理由が明確になる。

1. **Froxel gridを既存light tileへ寄せる理由**は、Frostbiteのforward tile light-list culling結果を再利用するため。
2. Extinctionを保持するのは、linearでtemporal integrationしやすく、final stageでenergy-conservative analytic integrationへ使えるため。
3. Temporal integrationはaliasingを大きく改善する一方、moving volume/light、intersecting volumeというproduction問題を未解決のまま残す。
4. Final integrationの誤りは単なるcode-order bugではなく、slice内transmittanceを1 sampleで扱うモデル化の問題であり、analytic integralで修正する。
5. VSM用clip-mapはout-of-view volumetric casterを扱うため、camera clip-space material volumeとは別に必要。
6. Particle voxelizationのUINT intermediateは、parallel compute threadsのwrite conflictをatomic operationで解決するため。
7. 2015 Source全体の設計思想は、**material / lighting / shadow / particleを共通volume representationと共通light systemへ寄せること**にある。

---

## 13. Source-era制約をそのまま残す

- single scattering
- wavelength-independent extinction
- single averaged HG phase lobe
- local fog indirect lightingは1 diffuse SH probe / volume centre
- temporal trail / moving-light flicker
- VSM generation cost
- high-quality particle voxelization divergence
- transparent applicationは当時per-vertex evaluation
- 4K scalingはfuture-work

これらを後世の実装知識で勝手に補正・削除せず、講演時点の設計境界として保持する。
