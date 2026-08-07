# Caldera — Call of Duty: Warzone OpenUSD データセット

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: OpenUSD, Dataset, Warzone, AssetPipeline, Validation
level: reference / dataset
engine: Call of Duty / OpenUSD
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- Caldera OpenUSD datasetの構成と公開目的
- production規模のscene dataを研究・検証へ利用する際の観点
- OpenUSDを介したasset hierarchy・material・transform情報の扱い

## 実装・設計へ持ち帰るポイント
- rendering algorithm検証ではtoy sceneだけでなく、production級datasetを用意する
- datasetのversion/units/coordinate system/material bindingを最初に固定する
- 自動benchmarkではcamera pathとquality settingもセットで管理する

## 読むときの注意点
- 公開datasetはゲーム本体のruntime構成と完全一致するとは限らない
- ライセンス・再配布条件は利用前に原典を確認する

## 検索キーワード

`OpenUSD`, `Dataset`, `Warzone`, `AssetPipeline`, `Validation`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。

> **図版補足**: 元PPTXがGoogle Driveのraw-download上限（100 MB）を超えるため、本文・speaker notes・数値を保持して抽出した情報から、重要構造を図として再構成しています。図中の技術内容は原資料に基づきます。


> **原資料**: `Advances_2024_Caldera_Atvi_new_template.pptx`  
> **講演**: Advances in Real-Time Rendering, SIGGRAPH 2024  
> **登壇者**: Michael Vance (SVP / Technical Fellow, Activision)  
> **変換方針**: 原資料のスライド本文と発表ノートを日本語で再構成。`OpenUSD`、`usdview`、`LOD`、`DCC`、`XForm` など固有の技術用語は英語表記を維持しています。

## 概要

**Caldera** は、`Call of Duty: Warzone` の同名マップに含まれるジオメトリの大部分を、**OpenUSD** 形式へ変換して公開した大規模データセットです。

- 非商用利用向けに公開。
- 実際のプロダクションデータそのものではなく、プロダクションデータの一部をオープンな USD 形式へ変換したもの。
- Caldera マップの幾何学的表現をほぼ完全に収録。
- 複数段階の proxy geometry、高詳細 geometry、cover node、lighting volume などのメタデータを含む。
- 配布サイズは約 **3 GB**。
- Activision は、公開されたゲーム由来の production data set として最大級のものだと説明している。

ライセンス上は研究、デモ、ベンチマークなどの**非商用用途**を想定しているため、利用時はリポジトリ内の `LICENSE` を確認すること。

## 公開の目的

このデータセットで重視されているのは、最終画面の見た目を完全再現することではなく、**空間要素間の関係や Scene Graph の構造を研究可能にすること**です。

研究分野では、画像生成、Mesh 生成、LOD 自動生成などは非常に活発です。一方で、次の領域は比較的データが不足しています。

- 大規模な Scene 全体の生成
- Object hierarchy を含む semantically rich な環境生成
- 既存の大規模 Scene を解析・編集する技術
- Scene を一度作って終わりではなく、継続的に変更・改善するための技術

Caldera は、こうした**環境ジオメトリの構築・解析・変更**に関する研究を促進することを狙っています。

![Caldera dataset scale / node type statistics](./images/caldera__statistics_reconstructed_ja.svg)

*図: Caldera dataset scale / node type statistics — **原資料の技術内容を基に日本語で再構成***

## データセット規模

座標系・単位は以下です。

| 項目 | 値 |
|---|---:|
| Up axis | `Z` |
| Unit | inch |
| 論理的なマップ範囲 | 約 2 mile × 2 mile |
| Primitive | 約 17.5 million |
| Point | 2 billion 超 |

主要な object / node type の内訳:

| Type | 数量 |
|---|---:|
| Mesh | 5.47 M |
| Cubes | 373.11 K |
| Geom Subset | 5.89 M |
| Instances | 2.8 M |
| Point Instancer | 14 |
| Scope | 1.61 M |
| Skeleton | 167.6 K |
| XForm | 3.99 M |

ゲーム世界として非常に大きく、特に Scene Graph の複雑さが特徴です。

## usdview で確認できる内容

原資料では `usdview` によるデータセットのウォークスルーが紹介されています。

確認できる代表例:

- Scene hierarchy の構造
- hierarchy を辿って個別 asset へ到達する方法
- proxy geometry と high-detail geometry の切り替え
- camera scene 間の移動
- Player data の可視化
- Player death location を密度 Heat Map として表示

![Production data からOpenUSDへのConstruction / Conversion](./images/caldera__conversion_reconstructed_ja.svg)

*図: Production data からOpenUSDへのConstruction / Conversion — **原資料の技術内容を基に日本語で再構成***

## Construction — データセット構成

この公開版には、**Texture と Material は含めていません**。

理由:

- データ容量が非常に大きくなる。
- Material translation に別の複雑さが発生する。
- 今回の研究対象は visual fidelity よりも geometry / object relationships にある。

データ量を抑えながら大規模 Scene を表現するため、主に以下を利用しています。

- **Proxy variants**
- **Point instancing**
- **Sub-maps**

### 映画向けデータセットとの違い

映画向けデータセットでは、1 Shot 当たりのモデル品質は極めて高い一方、Scene Graph の複雑度は比較的低い傾向があります。

Caldera はその逆に近く、

- Model fidelity は十分高い
- Scene Graph complexity が非常に高い

という性質を持ちます。これは大規模ゲーム環境の典型的な特徴です。

## Conversion — OpenUSD への変換

Call of Duty のマップは、複数の独自 File Format を参照する**深くネストした Graph**として構成されています。

社内では従来から、次のような用途のために各形式から外部ツール向けの変換処理が存在していました。

- 3rd-party application での Scene 読み込み
- Animation reference
- Cinematics
- Outsourcing workflow
- 社内で Fork された Technology 間のデータ交換

今回の変換では、元のファイル構成と**ほぼ 1:1**になるよう USD Scene を構築しています。

変換時に一部のデータは破棄されていますが、ゲーム固有の重要な構造は残されています。

- Skeletons
- Instancing
- Scene annotations

社内では独自形式として `map files`、`xmodels`、`GDTs` などが使用されています。

## 新しい USD Toolchain への持ち込み

Call of Duty では、Project content と Tool が複数 Branch を持つ単一 Depot に密接に結合されています。

Caldera が制作された時点より後に、多くの社内 USD Tool が開発されました。そのため公開データ生成時には、古い Caldera source data を最新 Depot 側へ移して、現在の USD Toolchain を利用しています。

Branch 間では概ね backward compatibility が維持されていたため、必要な修正は限定的でした。

### 動作確認環境

主に Windows 上の `usdview` を中心に確認しつつ、複数 OS / DCC Tool でもテストしています。

例:

- Houdini
- NVIDIA Omniverse
- Blender
- Mac Studio 128 GB memory 構成

ただしデータセット全体が巨大なため、現行 Hardware では完全な Scene を表示するだけでも難しい Application があります。

この公開によって、DCC Tool 側の large-scale data handling 改善も進むことが期待されています。

![GeometryとPlayer telemetryの統合](./images/caldera__player_data_reconstructed_ja.svg)

*図: GeometryとPlayer telemetryの統合 — **原資料の技術内容を基に日本語で再構成***

## Player Data

Geometry に加えて、2 種類の Player data が Point Cloud として収録されています。

1. **36 match 分の animated player positions**
2. **100 万件の player death positions**

これらは DCC Tool から直接読み込むか、`OpenUSD API` を使った Script から解析できます。

### 想定される研究・分析例

- プレイヤーがマップ内をどのように移動したか
- どこで戦闘が集中したか
- どの Geometry / 空間構造が死亡率と関連するか
- Level Design と Player behavior の相関
- Heat Map 生成

公開チーム自身の初期予想では、死亡地点の多くは open space に集中すると考えていました。しかし実データでは、**死亡地点の大部分が建物内部に存在した**と紹介されています。

Geometry と Player telemetry を同時に利用できる点は、このデータセットの重要な特徴です。

## Credits / Acknowledgements

Caldera マップの主要な制作:

- Raven Software
- Beenox
- High Moon Studios
- Activision / Call of Duty 各チーム

データセット公開作業:

- Koen Vroeijenstijn
- Mathew Varghese
- Xav de Matos
- Senwhaa Lim
- Michael Vance
- Natasha Tatarchuk

Early feedback:

- Pixar
- NVIDIA
- SideFX
- Stanford の staff / faculty

## Release

公開先:

- https://github.com/activision/caldera

Git repository として Clone できますが、大容量 USD Blob は容量管理のため binary として格納されています。通常は Git clone よりも GitHub Release の tarball / zip を取得する方が扱いやすいと説明されています。

Issue やデータ上の問題については GitHub Issue Tracker でフィードバックを受け付けており、データセットは今後も改善・更新する方針です。

## Knowledge Library 向け要点

- **Caldera は「完成画像」ではなく、「実ゲーム規模の Scene Graph」を研究するための OpenUSD dataset。**
- 約 17.5M primitives / 2B+ points という規模に加え、非常に複雑な object hierarchy を持つ。
- Proxy、instancing、sub-map を使い、大規模ゲームワールドを管理している。
- Film/VFX dataset と比較して、Model 単体より **Scene Graph complexity** が高いことがゲームデータの特徴。
- Player position / death telemetry が含まれるため、Level Design と Player behavior を組み合わせた分析が可能。
- 大規模 Unity / Unreal / 独自 Engine の World Streaming、LOD、Scene Graph、AI Scene Understanding の検証用データとして参考価値が高い。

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
