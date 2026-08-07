# Strand-based Hair and Fur in *Indiana Jones and the Great Circle*

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Hair, Fur, SoftwareRasterization, VisibilityBuffer, Marschner, LOD, IndianaJones
level: production / implementation
engine: MOTOR / idTech-derived
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- strand hairをSeries S含む60fps targetへ載せるpipeline
- software conservative rasterizer、layered visibility buffer、wave/LDS最適化
- precomputed self-shadowingとLODのtrade-off
- async computeでhair workloadを隠す方法

## 実装・設計へ持ち帰るポイント
- hair workloadはstrand countだけでなくscreen-space segment密度で上限を設ける
- wave divergenceが高い処理はrequest stack/LDSで重いglobal memory opをwave-coherent化する
- rasterization用とshading用で最適なsegment orderが違うためsorting戦略を分ける

## 読むときの注意点
- precomputed visibilityは強いdeformation/long hairで破綻しやすい
- 32-bit visibility payloadのためのdepth quantizationにはz-fightingリスクがある
- hairとglass/particleのsortingは完全OITでないためheuristicが残る

## 検索キーワード

`Hair`, `Fur`, `SoftwareRasterization`, `VisibilityBuffer`, `Marschner`, `LOD`, `IndianaJones`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元のWebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


- **原資料**: `Strand Hair in IJGC - Final Slides (Post-Conference).pptx`
- **講演者**: Sergei Kulikov / MachineGames
- **講演**: SIGGRAPH 2025 Advances in Real-Time Rendering in Games
- **対象タイトル**: *Indiana Jones and the Great Circle*
- **Engine**: MOTOR（idTech 7由来）
- **主題**: Strand Hairを60 FPSのゲームへ載せるためのRasterization / Shading / Composition最適化

> このMarkdownはスライド本文とspeaker notesを日本語で再構成した技術ノートです。`Marschner`, `LDS`, `Wave`, `Visibility Buffer`, `SH`, API/変数名などは検索性と可読性を優先して英語表記を残しています。

## 1. 目標と制約

MachineGamesがStrand Hairを採用した理由は、ゲーム中に顔のclose-upが非常に多く、1st person combatでも敵キャラクターを至近距離で見るためである。

要求はかなり厳しい。

- Xbox Series X/S、PS5、RT-capable PCで**60 FPS**
- worst caseのHair Simulation + Rendering budget: **約2 ms**
- Hair CardとStrandの二重authoringを避ける
- Strandを使うassetは原則strandのまま全platformで使う
- visual qualityを最大化しつつ、必要ならphysical correctnessを少し崩してperformanceを取る

Hair Card workflowではatlas作成、card配置、normal調整など技術的な工程が多い。一方StrandではxGen Interactive Groom / Houdini / xGen上で直接splineを調整でき、iterationが大幅に短縮される。

実際にStrandは以下へ利用された。

- character groom
- beard / eyebrow / facial hair
- 衣装のfur
- 一部animal fur
- spider / monkey / cat
- hand / finger hair

犬など一部assetはHair Cardを継続使用した。

![Strand Hair shipping rendering pipeline](./images/hair__pipeline_reconstructed_ja.svg)

*図: Strand Hair shipping rendering pipeline — **原資料の記載内容・数値を基に再構成***

## 2. Rendering Pipeline

MOTORはidTech 7由来で、主に以下の特徴を持つ。

- Clustered Forward Lighting
- Real-time Ray-Traced Diffuse GI
- GPU resourceは大半をstatic-sized bufferとして確保
- artist-driven Shader Graphなし
- graphics engineerがshaderを直接記述
- Async Computeを積極利用

Hair pipeline:

1. CPUでvisible hair modelを収集しLODを決定
2. Simulation
3. Skinning / Transform
4. Culling
5. Software Rasterization → Layered Visibility Buffer
6. Per-vertex Shading
7. Composition

Simulationはgraphics queue、Rasterization/Shadingは主にAsync Computeへ移し、opaque forward lightingやDiffuse GIとoverlapさせる。

![Shipping performance / LOD budget](./images/hair__performance_reconstructed_ja.svg)

*図: Shipping performance / LOD budget — **原資料の記載内容・数値を基に再構成***

## 3. 実測Performance

Async Computeを無効化した平均shotの例:

| Pass | Series S 1080p | Series X 1800p | PS5 1800p | PS5 Pro 2160p |
|---|---:|---:|---:|---:|
| Simulation | 0.49 ms | 0.36 ms | 0.36 ms | 0.29 ms |
| Skinning | 0.17 ms | 0.14 ms | 0.14 ms | 0.14 ms |
| Culling | 0.10 ms | 0.09 ms | 0.08 ms | 0.07 ms |
| Rasterization | 0.61 ms | 0.55 ms | 0.55 ms | 0.45 ms |
| Shading | 0.62 ms | 0.40 ms | 0.39 ms | 0.26 ms |
| Composition | 0.40 ms | 0.40 ms | 0.42 ms | 0.43 ms |
| **Total** | **2.39 ms** | **1.94 ms** | **1.95 ms** | **1.64 ms** |

Async Computeで平均**約0.5 ms**を隠せるため、Series Sでも目標budgetへ近づけている。

初期prototypeでは2 hair modelsだけでもSeries Xで:

- Culling + Rasterization: **8.4 ms**
- Shading + Composition: **2.6 ms**

だったため、shipping版では大規模なGPU最適化が行われた。

## 4. LOD戦略

### 4.1 Strand数を直接減らす

Strand orderをrandomizeし、buffer後半を切り捨てる方式を採用。Strand数を減らした分だけthicknessを増やし、silhouetteを維持する。

上限:

- High / Series X / PS5: **65k strands / asset**
- Low / Series S / Steam Deck: **32k strands / asset**

### 4.2 Screen-space budget

各frameでbounding boxのscreen areaを見てstrand数を調整。

- 64×64 tileあたり最大約**2000 segments**
- 全hair model合計で最大**2 million segments/frame**

さらにfar modelではevery other vertexをskipし、vertex shading costを半減させる。ただしpixel coverageは変わらないためRasterization costには効かない。

## 5. Simulation

PBD solverを使い、Müllerらの *Fast Simulation of Inextensible Hair and Fur* をベースにしている。

- strand / vertexすべてをsimulation
- output: position / velocity / density voxel grid
- head jointへskin
- head collisionにはprebuilt SDF
- SDF: 約**0.25 MB / head**
- body geometryとのcollisionは行わない
- artistがasset単位でenable

Density voxel gridはcollisionだけでなくhair shadowにも再利用する。

## 6. SkinningとVertex Cache

各strand rootをparent mesh triangleへ直接skinする。

保存情報の例:

```cpp
struct hairRootSkinningInfo_t
{
    uint32 idxTriangle;
    uint32 barycentrics;
    uint32 triangleNormal;
    uint32 triangleTangent;
};
```

- barycentricsでtriangle上の位置を保持
- normal/tangentはoctahedral encoding
- parent mesh LODごとにroot skinning dataを持つ
- 5 LODの場合 **80 bytes / strand**

Runtimeではhead meshをpre-skinし、hair vertexをclip-spaceへ変換してglobal cacheに保存する。

- 2M vertices: 約**32 MB**
- low spec 1M vertices
- Series S: 平均**0.17 ms**
- memory-bandwidth bound

Rasterization、Shading、Composition、Motion Vectorで再利用するため、VRAMを払ってもcacheする価値がある。

## 7. Culling

3種類を組み合わせる。

- Frustum Culling
- Occlusion Culling: 1/16 downscaled depth
- Fedora Culling

Fedora CullingはIndiana Jonesの帽子とのclipを防ぐ専用heuristic。

- exclusion boxで帽子上のstrandを除去
- inclusion sphereで帽子直下の必要なhairを残す

visible segmentはwave intrinsicを利用してatomic数を削減しながらbitを書き込む。

## 8. Software Rasterization

Hair segmentはpixelより細いことが多く、hardware rasterizationは効率が悪い。そのためAsync Computeで動くconservative software rasterizerを採用。

各segmentをtrapezoidとして扱い:

1. coverage計算
2. scene depth test
3. Layered Visibility Bufferへatomic write

を行う。

初期実装はnested loop、dependent read、atomic、lane divergenceが多く非常に遅かった。

## 9. Layered Visibility Buffer

1 pixelにつき:

- front側3 fragment layers
- total additive coverage layer

を保持。

初期64-bit payloadでは1080pで約**56 MB**を消費したため32-bitへ圧縮。

### 32-bit payload

```text
31                         22          0
+---------------------------+-----------+
| 10-bit normalized depth   | segmentId |
+---------------------------+-----------+
```

- segment index: 22 bit
- depth: 10 bit
- depthはmodel bounds内でlinearize + normalize
- 10 bitはscene depthには不足するがmodel local sortingには十分
- model indexを格納する余裕はない

そのため異なるhair modelを同じvisibility regionへ書き込まない設計にする。

![Tiled Layered Visibility Atlas とWave-level optimization](./images/hair__visibility_wave_reconstructed_ja.svg)

*図: Tiled Layered Visibility Atlas とWave-level optimization — **原資料の記載内容・数値を基に再構成***

## 10. Tiled Visibility Atlas

Full-screen bufferではなく**64×64 pixel tile atlas**を使用。

- hair modelごとにscreen boundsからtileをallocate
- 全segmentがculledならallocation不要
- modelごとに独立した領域
- atlas capacity: 約**2M pixels / 32 MB**

atlasが不足した場合はresolutionをdownscaleする。

- x2 downscaleは実際に使用
- x4以降はshipping中ほぼ不要
- stochastic resolve + Poisson diskでpixelationを隠す

これによりrasterizeする最大pixel数にも上限を設けられる。

## 11. Coverageの近似

front 3 fragmentsだけではhairを十分opaqueにできないため、すべてのfragment coverageを`atomicAdd`で蓄積する。

Composition時にalpha-blended coverageを近似復元する。

Shipping版:

```hlsl
float x = additiveCoverage / 1024.0f;
float totalCoverage = saturate(
    x - 0.5f * x * saturate(0.5f * x)
);
```

5th-degree polynomialの方が数値的には正確だったが、quadraticの方が安く、見た目も少しvolume感が増すため採用した。

## 12. Last-layer Early Cull

Visibility Bufferの最後のlayerをnon-atomic loadし、それより後ろのfragmentならfront 3 layersへのatomic writeをskipする。

- additive coverageだけは更新
- atomic writeとnon-atomic readを同じlocationへ混在させるため仕様上やや「grey area」
- 実運用では問題を確認していない
- dense groomでRasterizationを最大**約50%高速化**

## 13. Wave Divergence最適化

### 問題

初期実装では平均active laneが約45%。

原因:

- segment length差
- slope差
- thickness差
- nested loop bounds差
- depth test結果差
- atomic write待ち

### 13.1 Loop Flattening

2重loopを1つにflattenし、laneごとに異なるcolumnを進められるようにする。

結果:

- divergence 約55% → 45%

### 13.2 Pixel Request Stack

expensive operationを即時実行せず、wave内LDSへrequestをqueueする。

- depth test用stack
- visibility write用stack

requestがwave sizeぶん溜まったら全laneでまとめて処理する。

これにより「一部laneだけglobal memory operationを待つ」状態を減らす。

結果:

- divergence 約45% → 20%
- 平均active lanes ≈ **80%**
- heavy operationはほぼfull-wave実行
- raster shaderは概ね**約2倍高速化**

LDS使用量はoccupancyへ直結するためpayload packingが重要。

## 14. L2 Cache最適化

StrandはLODのためrandomizedされており、自然順序ではscreen-space localityが悪い。

### Rasterization用sort

- screenをbucketへ分割
- global counting sort
- culling passでbucket count作成
- prefix sum
- spatially近いsegmentをまとめる
- 多くのhardwareで**100 µs未満**

必要ならworkgroup内でもMorton orderで追加sortする。

### Shading用sort

Shadingはstrand-spaceで連続したvertex dataを読むため、Rasterization用screen sortとは逆にnatural orderへ戻す。

GPU schedulerとwave atomic appendを利用した軽量compactionを使う。

## 15. Hair Shading

Per-vertex shading。

- Marschner model
- `R`, `TT`, `TRT` lobes
- Karis / Tafuriのreal-time approximation
- glintなし
- artist control用に各pathへnon-PBR scalarを追加

Per-pixelではなくper-vertexにすることでsmoothnessとcostを両立する。

## 16. Self-shadowing

Hairではself-shadowingが特に重要。MarschnerのR/TTは非常にenergyが強く、shadowなしだと不自然に明るくなる。

検討した方式:

### Deep Opacity Maps

- qualityは良い
- lightごとにhairを再rasterize
- high-resolution/multi-channel memoryが必要
- costが高すぎて不採用

### Density Volume Raymarch per Light

- simulation density volumeを再利用
- memory追加ほぼなし
- light数にlinear scaling
- groomによっては256³ gridが必要
- high-frequency shadowが失われる

### Stochastic Spherical Visibility

全方向へraymarchしSH/SG visibility probeを生成。

- light数から独立
- shading pointからdecouple可能
- 1 probe / 4 vertices程度でも可能
- Series Sでhair piece 1個あたり**約6 ms**となり不採用

## 17. Shipping版: Precomputed Ray-Traced Visibility

最終的には**offline ray tracingで各hair vertex周辺のvisibilityを焼く**方式を採用。

成立した理由:

- ゲーム内hairは比較的short
- local neighborhoodはwindでも大きく変化しない
- dynamic deformationに対する誤差が許容範囲

Head geometryもraytrace対象なのでear/headによるshadowも自然に入る。

Runtime costはほぼlookupだけでlight数にも依存しない。

## 18. Visibility FunctionのL1 SH圧縮

単純なvisibilityをlow-order SHへ入れるとhigh-frequency angular detailが失われる。

そこで「visibility」そのものではなく**平均scatter event数**をL1 SHへencodingする。

さらにray missをnegative eventとしてbiasする。

```hlsl
float numScatterEvents = CastRay(rayOrigin, rayDirection);
float zeroEventBias = -HAIR_MAX_SCATTER_EVENTS;

if (numScatterEvents == 0)
    numScatterEvents = zeroEventBias;

visSH += EvaluateSHBasisL1(rayDirection) * numScatterEvents;
```

Runtime:

```hlsl
float numScatterEvents = max(
    0,
    ProjectL1SH(visSH, lightDirection)
);

float visibility = exp(-absorption * numScatterEvents);
```

Shipping設定:

- `HAIR_MAX_SCATTER_EVENTS = 5`

このbiasでbacklit hair contourのenergy lossを抑え、low-order SHでもsharpなtransitionを作れる。

### LODとの問題

Visibilityはfull strand setでbakeされるため、LODでstrandを消した後も「ghost strand」がoccluderとして残る。

理想はLODごとにbakeすることだがmemoryが増えすぎるため、shipping版ではartifactが小さいとして許容した。

## 19. Hair → Skin Shadow

Skin pixelからdensity volumeをraymarch。

- 6 steps / light
- 48×48×48 density grid
- AO: 1 ray / 2 steps
- Series S cutsceneでAO + direct shadow合計 **約0.3 ms**

利点:

- hair shadow mapをrasterizeしない
- softで自然なshadow
- screen resolution scaling
- asset単位で選択可能

欠点:

- simulation densityがhead-joint skinning前提
- animal furに向かない
- wall/floorなどworld geometryへshadowを落とせない

Player characterのworld shadowだけは、sculpted shadow proxy meshを用意し、faceをinvertしてskin上のdouble shadowを避ける。

## 20. Composition / Transparency

Hair modelごとにcamera-facing quadをdrawし、Visibility Atlasを解決してfinal imageへcompositeする。

通常のtransparent geometryと同じback-to-front streamへ統合。

output:

- Lighting
- Depth
- Motion Vector

Sorting heuristic:

- facial hairをmain groomより前にdraw
- hair全体へ約0.5 mのsort biasを入れ、近いsmoke particleより先に描く
- hair depthを書き、particle soft intersectionへ利用

Glass + smoke + hairが多重に重なるcutsceneではmanual biasやglass front/back splitが必要になる場合がある。

## 21. 重要な最適化パターン

この発表で特に再利用性が高い考え方は以下。

1. **最大workloadを明示的にboundする**
   - 2M segments
   - fixed atlas capacity
   - strand cap
2. **Async Computeに向くuniform workloadを移す**
3. **Atomic payloadを32-bitへ圧縮**
4. **Wave divergenceをalgorithm構造から減らす**
5. **expensive divergent operationをLDS queueへ集めてfull-wave化する**
6. **処理ごとに最適なsort orderを変える**
7. **runtimeで高価なvisibilityはoffline bakeへ逃がす**
8. **low-order representationへ入れるsignal自体を変える**

## 22. まとめ

MachineGamesのStrand Hairは、単に「細いlineを速く描く」技術ではない。

- LODでvertex/segment budgetを固定
- async software rasterizer
- tiled layered Visibility Atlas
- 32-bit atomic payload
- wave-aware LDS queue
- spatial sortingによるL2 cache改善
- per-vertex Marschner shading
- precomputed ray-traced self visibility
- density volume shadow
- conventional transparency pipelineへのcomposition

を組み合わせ、Series Sを含む60 FPS titleへstrand hairをshippingした事例である。

特に重要なのは、**GPUの実行単位を「1 strand / 1 pixel」ではなくwave全体として設計し直したこと**と、**memory・segment・pixel数へhard upper boundを設けたこと**である。

## References mentioned in the talk

- Müller et al. — *Fast Simulation of Inextensible Hair and Fur*
- Marschner et al. — Hair scattering model
- Karis — real-time hair BRDF approximation
- Tafuri — real-time hair rendering work
- Taillandier et al. — strand LOD / rasterization related work
- Yuksel et al. — Deep Opacity Maps
- Jansson et al. — density-volume hair visibility related work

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
