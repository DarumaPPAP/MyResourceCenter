# Concurrent Binary Trees（CBT-V2）による大規模ゲームコンポーネントのスケーラブル描画

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: CBT, LOD, GPUDriven, Terrain, Tessellation, AdaptiveMesh
level: algorithm / implementation
engine: General / research-to-production
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Concurrent Binary Treeを用いた大規模adaptive meshの更新方法
- split/mergeをGPU上で並列処理するためのデータ構造
- LOD crackを抑えつつ巨大な地形・曲面を扱う考え方

## 実装・設計へ持ち帰るポイント
- LOD判定とmesh topology更新を分離し、GPU上でprefix/rank系処理へ落とし込む
- 固定LOD asset列挙より、必要な細分化を動的に表現できる構造は大規模地形で有利
- 評価時はtriangle countだけでなく、更新コスト・memory footprint・draw/dispatch数を見る

## 読むときの注意点
- CBTは万能なmesh形式ではなく、topology制約とauthoring pipelineの整合が必要
- 小規模sceneでは導入複雑度が勝つ可能性がある

## 検索キーワード

`CBT`, `LOD`, `GPUDriven`, `Terrain`, `Tessellation`, `AdaptiveMesh`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `large_scale_cbt_slides_siggraph_advances_2024.pdf`
- **イベント**: SIGGRAPH 2024 Advances in Real-Time Rendering in Games
- **主題**: Concurrent Binary Trees for Large-Scale Game Components / CBT-V2
- **言語**: 日本語訳。API・型名・関数名・論文名は原則英語を維持。

## 概要

本資料は HPG 2024 の論文 **Concurrent Binary Trees for Large-Scale Game Components** のフォローアップで、2021年に提示された Concurrent Binary Trees（CBT）を改良した **CBT-V2** と、そのGPU実装を解説する。

対象となる「large-scale game component」は、Terrain、Ocean、Planet のように画面の大部分を占め、極端に広いスケールを扱う専用描画システムを指す。例として `Red Dead Redemption 2` の Terrain、`Assassin's Creed Origins` の Ocean、`Star Citizen` の Planet が挙げられる。

大規模コンポーネントには大別して次の2課題がある。

1. **Data Generation**: Texture、Sprite、Instance 等の生成
2. **Triangulation / Rendering**: 生成されたデータをどのように適応的に描画するか

CBT-V2 は後者を扱う。

## なぜ通常のLODだけでは難しいか

地球規模の高密度 Mesh をフル解像度で保持しようとすると、必要データ量が **Exabyte 級**になる。したがって、完全な高解像度Meshを入力として保持する方式には適さない。

Nanite のような cluster/DAG ベースの仕組みは非常に強力だが、完全な高解像度入力を前提にするため、極端な procedural / planet-scale surface では別の表現が必要になる。近距離用・遠距離用を分ける hybrid representation も可能だが、free-flight camera では遷移境界の管理が難しい。

CBT-V2 の利点は **単一表現で極端なスケール差を扱えること**にある。

資料のデモでは PS5 相当ハードウェア、Full HD で **250+ FPS** を示している。

![Concurrent Binary Tree の基本構造（page 33）](./images/cbt__033_ja.svg)

*図: Concurrent Binary Tree の基本構造（page 33） — **原資料の技術内容を基に日本語で再構成***

## Concurrent Binary Tree の基本

CBT は full binary tree で、概念的に2部分から構成される。

- **Bitfield**: leaf が 0/1 を保持
- **Sum-Reduction Tree**: 各 node が subtree 内の `1` の数を保持

Root は現在有効な bit 数を表す。Sum-Reduction Tree により、bitfield 内で離散している active bit を効率的に列挙できる。

この性質を利用し、CBT を GPU 上の **Memory Pool Manager** として使う。

```cpp
uint32_t available_memory();
uint32_t allocated_memory();
uint32_t atomic_allocation();
uint32_t atomic_deallocation();
```

Allocation では bit を `1`、deallocation では `0` に変更し、sum-reduction tree を更新する。

![CBTをTriangulationへ適用するデータ表現（page 41）](./images/cbt__041_ja.svg)

*図: CBTをTriangulationへ適用するデータ表現（page 41） — **原資料の技術内容を基に日本語で再構成***

## Triangulation への適用

入力は half-edge mesh。各 half-edge から triangle を生成し、その3頂点を圧縮した整数値を `heapID` として Memory Pool に格納する。

各 triangle はさらに neighbor pointer を保持する。これは単純な triangle bisection によって発生する **T-junction / crack** を避けるために重要で、必要に応じて bisection を隣接 triangle へ伝播して crack-free surface を保証する。

デモの Memory Pool は **128K entries**、システム全体で約 **7 MB**。

![CBT-V2のcompact GPU memory representation（page 56）](./images/cbt__056_ja.svg)

*図: CBT-V2のcompact GPU memory representation（page 56） — **原資料の技術内容を基に日本語で再構成***

## CBT-V2 のGPUメモリ表現

128K CBT を `uint32_t` で愚直に完全保持すると約 1 MB となり、DX12 の `groupshared` 上限 32 KB に収まらない。

そこで tree を複数の領域に分割する。

### 1. Atomic-friendly Sub-tree

上位 level は複数 thread から同時更新されるため `uint32_t` に揃え、atomic intrinsic を利用する。

- Level 0: 1 node、最大 131072 → 18 bit 必要、32 bit に丸める
- Level 1: 2 nodes、最大 65536 → 17 bit → 32 bit
- ...
- Level 6: 64 nodes、最大 2048 → 12 bit → 32 bit

### 2. Thread Sub-trees

下位側は1つの subtree を1 thread が担当できるため、node の実際の必要bit数に合わせて 16 bit / 8 bit などへ圧縮する。

- Level 7: 16 bit
- Level 8: 16 bit
- Level 9: 16 bit
- Level 10: 8 bit

### 3. Virtual Tree

さらに下位の level は明示的に保存せず、最後に保持する level / bitfield から導出する。

### 4. Raw Bitfield Buffer

最下層 bitfield は `uint64_t` の `StructuredBuffer` として groupshared 外に置く。

```hlsl
RWStructuredBuffer<uint32_t> _TreeBufferRW;
RWStructuredBuffer<uint64_t> _BitfieldBufferRW;
RWStructuredBuffer<uint32_t> _AllocationBufferRW;
```

この圧縮により 128K CBT の groupshared 使用量は約 **3 KB** に収まる。

## フレームごとのMemory Management

基本フローは次の通り。

1. `cbt_new_frame()`
2. worst-case の必要領域を `book_memory_space()`
3. subdivision に応じて slot を allocation
4. 未使用予約分を `cancel_memory_booking()`
5. allocation された bit の位置を decode
6. bitfield を atomic 更新
7. sum reduction で CBT を再構築

代表API:

```cpp
void cbt_new_frame();
void book_memory_space(uint32_t numSlots);
void cancel_memory_booking(uint32_t numSlots);
uint32_t allocate_next_available_slot(uint32_t bisectorID);
void load_buffer_to_shared_memory(uint32_t groupIndex);
uint32_t decode_bit_complement(uint32_t index);
void set_bit_atomic(uint32_t bitID, bool state);
```

## 高速化の本質

CBT-V2 では、GPU上で頻繁に必要になる

- active element の列挙
- sparse allocation / release
- adaptive subdivision
- crack-free neighbor update

を、汎用的な大規模 dynamic data structure としてまとめて扱える。

単純な「LOD Mesh の切替」ではなく、**必要な細分化要素そのものをGPU上で動的に生成・破棄し続けるための基盤**として見ると理解しやすい。

## Knowledge Library 向け要点

- CBT = `Bitfield + Sum-Reduction Tree`。
- Root から active count を取得し、tree descent で n-th active/inactive bit を高速検索できる。
- Memory Pool と組み合わせ、GPU上の allocation / deallocation を実現。
- Triangle neighbor を保持し、bisection propagation で crack-free adaptive triangulation。
- 128K pool のデモは約7MB、CBT tree の groupshared 部分は圧縮後約3KB。
- Planet-scale のような「完全高解像度データをそもそも保持できない」ケースに向く。
- Procedural terrain / ocean / planet / massive adaptive surface の設計で特に参考になる。

## 関連資料

- Concurrent Binary Trees for Large-Scale Game Components, HPG 2024
- Concurrent Binary Trees for Large-scale Terrain Rendering, SIGGRAPH 2021
- Rendering Water in Horizon Forbidden West, SIGGRAPH 2022
- Large Scale Terrain Rendering in Call of Duty, SIGGRAPH 2023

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
