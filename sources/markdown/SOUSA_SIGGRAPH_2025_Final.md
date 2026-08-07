# FAST AS HELL — idTech 8 Global Illumination

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: GI, idTech8, RadianceCache, IrradianceVolume, RayTracing, AsyncCompute, DOOM
level: production / implementation
engine: idTech 8
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- idTech 7のlightmap中心GIからidTech 8 real-time GIへ移行した理由
- Cascaded Light Grid / World Radiance Cache / Irradiance Volume / Final Gatherの役割分担
- Series S〜PS5 Pro/PCで60Hzを狙う具体的な性能設計

## 実装・設計へ持ち帰るポイント
- RTを「visibility tool」として使い、shading結果はcacheへ再利用することでray数を抑える
- world-space light gridでRT hit地点からlocal light/decal/probeへアクセスする
- async computeへGI更新を寄せることでserial costより実フレームcostを削減する

## 読むときの注意点
- cache/hash衝突・probe update latency・final gather noiseを個別にdebugできる可視化が必要
- reflection/transparentはdiffuse GIとは別解法を組み合わせている点に注意

## 検索キーワード

`GI`, `idTech8`, `RadianceCache`, `IrradianceVolume`, `RayTracing`, `AsyncCompute`, `DOOM`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。


- **原資料**: `SOUSA_SIGGRAPH_2025_Final.pptx`
- **講演者**: Tiago Sousa / Rendering Technical Director
- **Engine**: idTech 8
- **Production**: *Indiana Jones and the Great Circle*（early iteration）、*DOOM: The Dark Ages*（latest iteration）
- **目標**: Xbox Series S級をlow specとして全platform安定60 Hz以上

## 1. なぜLightmap中心の旧方式を捨てたのか

idTech 8の最優先要件は**Performance > all else**だが、同時にart workflowも高速化する必要があった。

*DOOM: The Dark Ages*はDOOM Eternal比でlevelが4〜10倍規模、single-player base level数も13→22へ増加。全levelのwalkable surface合計は資料上約5000 km²とされる。

従来precompute pipelineをそのまま拡大すると、disk/network/bake turnaroundが成立しない。

## 2. idTech 7のGI

### Static Opaque: Path-Traced Lightmaps

- unique UV unwrap
- BVH generation
- Lightmap LOD
- cloud bake（最大64 machines）
- per-texel raster + path tracing + irradiance cache
- 2-band SH encoding
- platform用に複数encodingをnetwork保存

変更があればre-bake:

- Lighting
- Geometry
- Quality setting
- Walkable area / LOD

### DOOM Eternal規模の実績

- final bake: 約4〜10時間/level
- 全map turnaround: 約4日
- compressed: 約500 MB/level
- uncompressed: 約5 GB/level
- network storage: 約1.4 TB

大規模mapでは40時間級まで伸び、最終的にlightmap resolutionを1/2×1/2へ下げてbake/disk/network/memoryを約4倍削減した。

### Dynamic / Transparent

別system:

- Irradiance Volumes: indirect diffuse
- Reflection Probes: indirect specular

依存関係が多く、「壊れたlightmap/probeの原因がasset変更なのかbake failureなのかcode bugなのか」を追うworkflow問題も大きかった。

## 3. DOOM The Dark Agesへ旧技術をそのまま適用した場合

概算では:

- 4× level: 16〜40 h/level
- 10× level: 40〜100 h/level
- compressed disk: 2〜5 GB/level
- 全体disk: 約44〜110 GB
- network storage: 約9.5〜24 TB
- all-map turnaround: 約27〜68日

cloud machineを増やすだけではiteration problemやmulti-system complexityを解決できない。

## 4. idTech 8の方針

Hardware Ray Tracingを「full path tracer」ではなく**visibility/query tool**として使う。

RTはGIだけでなく:

- material query
- sound/decal query
- particle collision
- streaming
- mesh spawning
- tools

などにも利用。

GIでは少数rayを最大限cache/reuseし、path tracingに近い結果へ寄せる。

参考にした方向:

- DDGI
- Surfels
- Screen-Space Radiance Cache
- ReSTIR GI
- Spatial Hashing

![idTech 8 Frame GI Pipeline overview（slide/page 11）](./images/idtech8_gi__011_ja.svg)

*図: idTech 8 Frame GI Pipeline overview（slide/page 11） — **原資料の技術内容を基に日本語で再構成***

## 5. Frame GI Pipeline

概略:

1. Cascaded Light Grid更新
2. World Visibility Sampling
3. World Radiance Cache更新
4. Irradiance Volumes更新
5. Final Gather
6. Spatial Denoise
7. Upscale + Temporal Filter
8. Transparent向けFroxel Irradiance Volume

特徴は**Final Gatherではshadingをほぼ行わず、cache lookupだけにする**こと。

## 6. Cascaded Light Grid

DOOM Eternal RT updateから導入したworld-space clustered lighting。

- 16×16×16 volume
- 8 cascades、exponential distribution
- first cascade: 32 m bounds → 2 m³/cell
- max 64 IDs/cell
- ID types:
  - Lights 16 bit
  - Reflection Probe 8 bit
  - Decal 16 bit
- particles/glassにも使用
- VRAM: 約30 MB

Frustum-space tile/clusterではRT ray hit world positionから直接引けないためworld-space化している。

### Build

Async Compute 1 dispatch。

Hierarchical gather:

1. CPU bitmaskでcascadeに完全不在のitemを除外
2. Coarse cell vs item OBB culling
3. Group Shared Memoryへflat bit array bucket
4. Fine cellで再culling
5. final IDsを書き出し

Performance:

- consoles: 約0.2 ms
- PC: 約0.1 ms

## 7. Cascaded Irradiance Volumes

- 16×16×16 × 6 cascades
- local volume: 10×10×10
- lower spec cascade: 12×12×12
- frameごとに1 cascade + 1 local volumeをinterleaved update
- probe centerからvisibility rayをtrace
- platform/qualityにより64 / 32 / 16 rays/probe update

ここでは最初に**visibilityだけ**取得し、hit shadingはRadiance Cacheへ分離する。

## 8. Packed Visibility Hit

各ray hitを128 bitsにpacking。

例:

```text
uint packedVbuffer0; // SBT index + primitiveID part
uint packedVbuffer1; // instance index + primitiveID part
uint barycentrics;
float hitDistance;
```

この情報だけで後段にtriangle/material/lightingを再構成する。

Visibility hitはWorld Radiance Cache updateをtriggerする。

## 9. World Radiance Cache

Spatial Hashingベースの1D cache。

- world quantization: 約25 cm³ cell + LOD
- camera distanceでcell sizeをexponentialに拡大
- memory: 約14 MB
- collisionはlinear probeで解決

hash概念:

```text
lod -> quantized xyz -> hash -> 1D cache index
```

active cellをshader/dispatch indexごとにatomic appendし、次段のIndirect Dispatchへ使う。

![World Radiance Cache Update（slide/page 19）](./images/idtech8_gi__019_ja.svg)

*図: World Radiance Cache Update（slide/page 19） — **原資料の技術内容を基に日本語で再構成***

## 10. Radiance Cache Update

各active cache entryをshade。

- Async Indirect Dispatch / shader type
- shader typeは10未満程度
- packed hitからtriangle data / barycentrics / materialを復元
- Cascaded Light Grid / bindless resourcesを使いraster側とほぼ同じlighting loop
- previous-frame Irradiance Volumeを使いmultiple bounceを導入
- 約20k cache entries/frameを更新
- cache resultは複数frame再利用

つまりexpensive material + lightingを「rayごと毎frame」ではなくspatial cacheへ集約している。

![Irradiance Volumes Update（slide/page 20）](./images/idtech8_gi__020_ja.svg)

*図: Irradiance Volumes Update（slide/page 20） — **原資料の技術内容を基に日本語で再構成***

## 11. Irradiance Volume Update

Current frameで対象volumeだけCompute。

- 8×8 thread group ≒ 最大64 ray IDs
- World Radiance Cache resultをload
- missはSky
- Group Sharedへ集約
- irradianceを計算
- previous frameとblend
- Octahedral Environment Mappingでatlas保存

Storage:

- `RGB9E5` color
- `RG16F` visibility
- atlas: 2560×1585
- 8×8 tile（border込み10×10）
- memory: 64 MB / lower spec 30 MB
- cost: 約**0.08 ms**

## 12. Final Gather

- 1 cosine-weighted ray / pixel
- qualityにより1/2×1/2または1/4×1/4 resolution
- blue noiseでdirection variation

Lookup順:

1. Screen-space cache
2. World Radiance Cache
3. Cascaded/Local Irradiance Volume fallback

Final Gather自体ではshadingをほぼ行わず、cache readだけ。

出力は2-band SH:

- 3 × RGBA16F
- R=L0、GBA=L1
- 各pixelを小さなirradiance probeとみなす

Normal map等のdirectional detailを保持する目的。

## 13. Denoise + Upscale

### Spatial Denoise

Final Gather resolutionでseparable bilateral Gaussian。

Weight:

- normal
- depth
- ray hit distance delta

FP16 + Group Shared Memoryを利用。

### Upscale

- 4-tap Poisson bilateral upscale
- normal/depth weight
- Temporal Filter
- valid fragment frame counter

`RGB9E5`を好み、`R11G11B10F`はcolor shift / banding / pure white不足のため避けるplatformがある。

TAA等がframe末尾でさらにtemporal filteringを行う。

## 14. Indirect Specular

### Reflection Probes

旧方式を継続しつつlightmap bake依存を除去。

- BC6H cubemap array
- tile/cluster/light grid適用
- baking toolを再実装して高速化
- Environmentへre-fit

重要な補正:

```text
Reflections = (Reflections / Probe Irradiance) * Frame Irradiance
```

probe capture時のirradianceをruntime frame irradianceへ置換することでlocal lighting consistencyを改善。

### SSR + RT

- SSR優先
- missをRT
- smoothness thresholdで非常にsmoothなsurfaceだけ
- 1/2 or 1/4 res temporal upscale
- consoleではperformance理由でRT specularを最終的にdisableしたcaseあり
- 通常約2 ms程度だったが最適化時間不足

## 15. Transparencies

Volumetric FogのFroxelへ**2-band SH Irradiance Volume**を保存し、particles/glass等で共用。

- 約50 MB
- lower spec: 約25 MB

opaque GI lookupをtransparentごとに再実行しない。

Reflection Probe re-fitでもFroxel Irradianceをruntime replacement termとして利用。

## 16. High-frequency Detail: Directional Occlusion

GI cache/BLASに全high-detail geometryが存在しないため、screen-space directional occlusionで補完。

- POM
- per-light contact shadow
- specular occlusion
- hemisphere ray march
- average unoccluded direction保存
- spatial + temporal filter

![Shipping hotspot performance（slide/page 31）](./images/idtech8_gi__031_ja.svg)

*図: Shipping hotspot performance（slide/page 31） — **原資料の技術内容を基に日本語で再構成***

## 17. Shipping Performance

Hotspotでのshipping値:

| Stage | Series S 900p | Series X 1440p | PS5 1440p | PS5 Pro 1800p | PC 4K |
|---|---:|---:|---:|---:|---:|
| World Sampling | 0.38 | 0.27 | 0.45 | 0.083 | 0.091 ms |
| Radiance Cache | 0.20 | 0.21 | 0.109 | 0.11 | 0.109 |
| Irradiance Volumes | 0.08 | 0.08 | 0.046 | 0.035 | 0.07 |
| Final Gather | 0.60 | 0.535 | 0.489 | 0.385 | 0.50 |
| Denoise | 0.208 | 0.18 | 0.266 | 0.22 | 0.52 |
| Upscale | 0.65 | 0.59 | 0.69 | 0.72 | 0.445 |
| Serial Total | ~2.11 | ~1.90 | ~2.05 | ~1.923 | ~1.70 |
| Async effective | **~1.71** | **~1.40** | **~1.55** | **~1.82** | N/A |

Async ComputeでSeries X/PS5は約0.5 ms、Series Sは約0.4 ms程度を隠せた。

## 18. Production上の成果

旧Lightmap中心pipelineに対し:

- Hours → milliseconds級のiteration
- **0 disk space for baked GI data**
- Artへinstant feedback
- level size restrictionを大幅緩和
- static / dynamic / transparencyでよりconsistentなlighting
- code pathをunify/minimize
- bake failure / stale dataの運用事故を大幅削減

## 19. 主要ポイント

- RT Hardwareは「大量rayを投げる装置」ではなく、**world visibility queryを高速化するtool**として使う。
- Material/LightingはWorld Radiance Cacheへ集約し、ray hitごとに毎回shadeしない。
- Final Gatherはcache hierarchyを読むだけにし、1 ray/pixelでも成立させる。
- World-space Light Grid + Spatial Hash Radiance Cache + Irradiance Volume + Screen Cacheという多段cacheが核心。
- GI qualityだけでなく、**bake turnaround / disk / network / pipeline failure pointを消すこと**がidTech 8移行の大きな価値。
- Series S級でも60 Hzを守るため、qualityをresolution / rays / cascade densityで段階的にscaleする。

## 参考資料

- Majercik et al., DDGI
- Wright et al., Screen-Space Radiance Caching
- Ouyang et al., ReSTIR GI
- Gautron et al., Spatial Hashing AO
- Greger et al., Irradiance Volume
- Wronski, Volumetric Fog
- Drobot, Improved Culling for Tiled and Clustered Rendering

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
