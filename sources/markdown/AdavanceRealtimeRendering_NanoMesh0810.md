# モバイル向け Seamless Rendering / Adaptive NanoMesh

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: NanoMesh, Mobile, ClusterRendering, LOD, GPUDriven, Geometry
level: algorithm / implementation
engine: Mobile rendering
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- mobile制約下でcluster-based geometryを扱うadaptive NanoMeshの考え方
- LOD seamを抑えつつdetailを維持するデータ構造
- GPU-driven geometry pipelineの構成

## 実装・設計へ持ち帰るポイント
- geometryをcluster単位へ分解し、visibility/LOD/streamingの共通単位にするとGPU駆動しやすい
- triangle数だけでなくcluster metadataとindirect dispatch overheadも測る
- LOD境界のcrack/seam対策を設計初期から組み込む

## 読むときの注意点
- mobileではbuffer indirectionとrandom memory accessがボトルネックになりうる
- cluster sizeはculling精度とmetadata量のtrade-off

## 検索キーワード

`NanoMesh`, `Mobile`, `ClusterRendering`, `LOD`, `GPUDriven`, `Geometry`

---


> **原資料**: `AdavanceRealtimeRendering_NanoMesh0810.pdf`  
> **登壇者**: Shun, Tencent Games  
> **テーマ**: Mobile 上での cluster-based seamless rendering、Visibility Buffer、Streaming、Dynamic GI  
> **変換方針**: 技術用語、構造体名、変数名、アルゴリズム名は原則英語のまま保持し、説明部分を日本語化しています。

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出WebPは比較・出典確認用に残しています。

## 1. 目的

このレンダリングパイプラインの目的は、Platform ごとに Mesh Resource を人手で作り分ける負担を減らし、特に Mobile でも高密度 Geometry を自然に描画できるようにすることです。

狙いは次の通りです。

- Platform ごとの Mesh 最適化・LOD 作成を簡略化する。
- 手動 Resource 調整によるミスを減らす。
- プレイヤーが注目する領域には高い描画品質を維持する。
- Dynamic Streaming による pop / jump / stall を見せない。
- 高精度 Asset は 1 種類だけ制作し、Runtime で必要な粒度を決定する。

デモでは Mobile 上で **80 million triangles** の Scene を描画しています。

## 2. Mobile での制約

Desktop / Console と比較すると Mobile では以下が問題になります。

- Rendering Pipeline の制約
- `Mesh Shader` のサポート不足
- `Bindless` のサポート不足
- Memory Bandwidth の制約
- IO / Streaming Cost
- Tile-based GPU Architecture

そのため、Desktop 向け virtualized geometry をそのまま移植するのではなく、Hardware 依存性と Bandwidth を極力減らした構成を採用します。

## 3. Cluster-based Rendering

大きな Mesh を object 単位で Culling すると、一部分しか見えていない場合でも Object 全体を描画することがあります。

そこで Mesh を小さな **Cluster** に分割し、Cluster 単位で Culling します。

### 利点

- Occluded triangle を早期に除外できる。
- Cluster 内の Triangle 数を制限することで Index 精度を下げられる。
- Bounding Box を基準に Cluster を必要時だけ Streaming できる。
- GPU Memory を必要な Geometry に集中できる。

各 Cluster は最大 **128 triangles** とし、Index は 8 bit で保持できます。

![Cluster-based Rendering と Visibility Buffer の背景図](./images/nanomesh__cluster_visibility_overview_ja.svg)

*図: Cluster-based Rendering と Visibility Buffer の背景図 — **原資料の技術内容を基に日本語で再構成***

## 4. Visibility Buffer

細かい Triangle を大量に描画すると Forward / Deferred では Quad Utilization が悪化します。

本方式では中間結果を **32-bit Visibility Buffer (VisBuffer)** に保持します。

Visibility Buffer に保存する情報の中心は、

- Cluster ID
- Triangle ID

です。

Material の完全な GBuffer を先に出力しないことで、中間 Bandwidth を削減します。

## 5. Offline Pipeline

Offline では Mesh Storage Structure を作り直します。

単純な複数段 LOD ではなく、

1. 原 Mesh を多数の Cluster に分割
2. Cluster を再結合してより粗い Cluster を生成
3. これを反復して Hierarchy を作成

という方式です。

UE5 Nanite に近い考え方ですが、**merge coefficient function** を追加し、既存の手動 Mesh LOD と Asset 制御も行えるようにしています。

Cluster ごとに保持する主な情報:

- Bounding Box
- Normal Cone
- Triangle / Vertex Data
- Non-leaf node の Merge Error

これらは Runtime の Culling / Streaming に利用されます。

## 6. Runtime Streaming

Streaming は最も粗い Cluster から開始します。

GPU Culling の結果に応じて、必要な finer cluster を Dynamic Load します。

```text
Coarse Cluster
    ↓
GPU Culling
    ↓
必要な Cluster を判定
    ↓
Streaming Request
    ↓
Fine Cluster を追加
```

![Offline / Runtime を含む全体Render Pipeline](./images/nanomesh__render_pipeline_ja.svg)

*図: Offline / Runtime を含む全体Render Pipeline — **原資料の技術内容を基に日本語で再構成***

## 7. GPU Culling

主な Buffer:

- `Instance Buffer`
- `Cluster Buffer`
- `Visible Cluster Buffer`

基本 Flow:

1. Instance 単位で HZB を利用した高速 Culling
2. Frustum Culling
3. Occlusion Culling
4. Normal Cone を利用した Backface Culling
5. Cluster LOD Culling

LOD 判定には Nanite と同様に Error を利用しますが、近距離では十分な Geometry 精度、遠距離では粗い Geometry となるよう **distance curve** から `LodFactor` を選択します。

これは従来の手動 Mesh LOD Factor に近い制御感を維持するためです。

## 8. Rasterization

Cluster を VisBuffer に Rasterize します。

理想的には Cluster 群を 1 Draw Call で処理します。

Object は概ね 3 種類に分類されます。

### Type 1: Static / standard

Vertex Shader から Cluster / Triangle ID を VisBuffer に出力し、Pixel Shader の処理量を最小化します。

### Type 2: Skinned Mesh

Bone 情報を使って Vertex Position を再計算します。

### Type 3: Masked Vegetation

Masked Texture を Pixel Shader で評価し、VisBuffer へ書き込む Pixel を選別します。

### Software Rasterization を採用しなかった理由

- Scene Depth の追加 Pass が必要
- `atomic64` が Mobile で利用しにくい
- 64-bit VisBuffer による Bandwidth 増加

Cluster は最大 128 triangles なので Triangle Index は 7 bit で足り、残り Bit を Cluster 情報へ利用できます。

## 9. Bindless 非対応環境での Material Shading

Mobile では Bindless が利用できないため、Material ごとに Draw Call を分けます。

ただし各 Material を Screen 全体に描画するのは無駄です。

そこで Screen を小 Tile に分割し、**Material ごとの Tile List** を作ります。

Shading 時には VisBuffer の Cluster 情報から `materialID` を取得し、現在描画中の `materialID` と一致する場合のみ Material Shading を実行します。

```text
VisBuffer
   ↓ materialID
Tile Classification
   ↓
Material Tile List
   ↓
対象 Tile のみ Shading
```

## 10. Deformable / Skinned Mesh

Animation 中は Cluster Bounds が変化するため、Offline で計算した通常 Bounds をそのまま Culling に使用できません。

Vertex ごとに Runtime Bounds を生成するのは高コストなので、**Main Bone Space** を利用します。

Offline で各 Cluster に対して計算するもの:

- Main Bone
- Normal Cone
- Conservative Bounding Box in Main Bone Space

Main Bone は Cluster 内で最も Vertex Weight が大きい Bone とします。

Bounding Box は全 Animation を通して Cluster が到達しうる範囲を包含します。

Runtime:

1. CPU から Bone Transform を GPU へ送信
2. Cluster Culling 時に Main Bone Transform を取得
3. Conservative Bounds を Mesh Space へ変換
4. 通常の Cluster Culling を実行
5. Rasterization では標準 Skinning を実行

![Skinned Mesh のMain Bone Space対応](./images/nanomesh__skinned_mesh_main_bone_space_ja.svg)

*図: Skinned Mesh のMain Bone Space対応 — **原資料の技術内容を基に日本語で再構成***

## 11. Seamless Rendering と Global Illumination

Pixel-level に近い微細 Geometry では、従来の Lightmap をそのまま利用すると Memory / Storage Cost が大きくなります。

そのため、この Pipeline では **Fully Dynamic GI** を採用しています。

![LightmapとDynamic GIの採用判断](./images/nanomesh__gi_lightmap_vs_dynamic_ja.svg)

*図: LightmapとDynamic GIの採用判断 — **原資料の技術内容を基に日本語で再構成***

### Hierarchical Voxel GI

Scene を Block に分割し、それぞれを Voxelize します。

主な Data Structure:

- `BrickTexture`
- `BrickMappingAtlas`
- `VisFaceAtlas`
- `BrickGroupBitMask`
- `BrickBitMask`

概念 Flow:

```text
Scene
 ↓
Block
 ↓
Brick / Voxel
 ↓
BrickTexture
 ↓
BrickMappingAtlas
 ↓
VisFaceAtlas
 ↓
LightingData
```

![Hierarchical Voxel / Brick GIのデータ構造](./images/nanomesh__hierarchical_voxel_brick_gi_ja.svg)

*図: Hierarchical Voxel / Brick GIのデータ構造 — **原資料の技術内容を基に日本語で再構成***

## 12. Brick GI Lookup

Ray Marching では、まず `brickGroupBitMask` を 1 回の `uint64` Sampling で読みます。

- Mask = 0 → Group 内に有効 Brick なし
- Mask != 0 → Set Bit から有効 Brick を特定

その後、

1. `brickIndex` を求める
2. `brickTexCoord` に変換
3. `BrickTexture` の Bias を取得
4. `brickBitMask` と `samplePosition` で Brick 内を高速 Ray March
5. 有効 `voxelCoord` を特定
6. `BrickMappingAtlas` から `VisFaceAtlas` Offset を取得
7. Lighting Data を取得

という流れです。

## 13. Brick GI と Lightmap の比較

Test 条件:

- Scene Area: **512 × 512 m**
- Object: 100+ 個
- 各 Object の Lightmap: 1024 × 1024

結果:

| 項目 | Lightmap | Brick GI |
|---|---:|---:|
| Memory | 160 MB 以上 | 約 30 MB |
| GPU Cost | より低い | 約 3 ms |

Brick GI は Lightmap より GPU Cost が若干増えますが、Mobile で約 3 ms は許容範囲と評価しています。

また Voxelization では最高精度 Cluster は不要です。Voxel 自体の精度が有限なので、Coarse Cluster の方が Rasterization による Voxelize を行いやすいという利点もあります。

## 14. Direct Lighting / Shadow Optimization

Shadow Depth を生成するときも High Precision Cluster は必須ではありません。

Coarse Geometry を使っても Visual Difference は小さく、Draw Call を大きく削減できます。

原資料例:

- Detailed Shadow: 200+ Draw Calls
- Coarse Shadow: 約 100 Draw Calls

見た目の差はほとんどないとされています。

さらに有効な最適化として **Shadow Caching** を挙げています。

![Coarse Clusterを使ったShadow最適化](./images/nanomesh__shadow_coarse_cluster_comparison_ja.svg)

*図: Coarse Clusterを使ったShadow最適化 — **原資料の技術内容を基に日本語で再構成***

## 15. Performance

High-end Mobile の例:

| Stage | GPU Time |
|---|---:|
| Instance Culling | 0.11 ms |
| Cluster Culling | 0.07 ms |
| Binning Pass | 0.20 ms |
| Rasterization | 0.72 ms |
| Material Classify | 0.92 ms |
| Material Shading | 0.87 ms |

Culling Cost は非常に小さく、主な Cost は Rasterization と Material Shading です。

### Device 別

- High-end Mobile: 約 **3 ms GPU**
- 約 5 年前の Low-end Mobile: 約 **20 ms GPU**

Low-end では特に Material Shading の比率が大きくなります。

![Mobile GPU Performance まとめ](./images/nanomesh__mobile_performance_ja.svg)

*図: Mobile GPU Performance まとめ — **原資料の技術内容を基に日本語で再構成***

## 16. Power Consumption

10 分間の Mobile Test では、Seamless Rendering の方が Traditional Mesh Rendering より Power Consumption が大幅に低い結果となりました。

これは、必要な Cluster だけを Streaming / Rasterize し、無駄な Geometry Processing を避けていることが寄与しています。

## 17. Production 上の効果

- Mobile で 80 million triangles 規模の表示が可能
- Stable Framerate
- 許容可能な Power Consumption
- Package Size 削減
- 手動 LOD 制作が不要
- Production では基本的に `LOD0` Asset のみを制作可能

## 18. 今後の改善

今後の対象として以下が挙げられています。

- Memory Usage
- Software VRS / Buffer 技術
- IO Optimization
- GI Cost の削減
- Ray Tracing 対応
- Mobile Hardware の進化に合わせた `Mesh Shader`
- `Bindless Material Shading`

現時点では Ray Tracing は未対応です。

## Knowledge Library 向け要点

1. **Virtualized Geometry は Mobile でも成立しうるが、Desktop の Nanite をそのまま移植するのではなく Bandwidth / Tile-based GPU / Bindless 非対応を前提に再設計する必要がある。**
2. 128-triangle Cluster、8-bit Index、Visibility Buffer を組み合わせ、中間 Data と Rasterization Cost を抑えている。
3. GPU Culling は非常に安く、実測では Material Classification / Material Shading が支配的。
4. Skinned Mesh は Main Bone Space の Conservative Bounds で Cluster Culling を成立させる。
5. Lightmap は超高密度 Geometry と相性が悪く、Hierarchical Voxel / Brick GI によって Memory を 160MB+ → 約30MBまで削減した例がある。
6. Shadow 用 Geometry は Main Rendering と同じ精度を使う必要はなく、Coarse Cluster と Shadow Cache が有効。
7. Mobile では **ALU だけでなく Bandwidth、IO、Tile Memory、Power** を同時に設計対象にする必要がある。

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
