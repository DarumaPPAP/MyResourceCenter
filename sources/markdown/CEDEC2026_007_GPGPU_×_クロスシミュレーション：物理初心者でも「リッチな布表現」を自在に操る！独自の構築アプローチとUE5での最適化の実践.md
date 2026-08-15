# GPGPU × クロスシミュレーション
## 物理初心者でも「リッチな布表現」を自在に操る！独自の構築アプローチとUE5での最適化の実践

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_and_visual_review_110_pages
coverage_status: complete
conversion_mode: source-faithful
language: ja
source_id: 14T_tNrdLaMUYXHRW8OepFA-cbAxSqvQw
document_id: DOC-548602632A1C
-->

> **変換方針**: このMarkdownは講演内容を重要項目だけへ圧縮した要約ではなく、原資料110ページの説明順・具体例・失敗例・コード・数値・比較を可能な限り維持してMarkdownへ移植したSource-faithful版です。補足図や読み解きは追加しますが、原資料本文の代わりにはしていません。

- **登壇者**: 株式会社スパーク / エンジニア R&D 小林 新汰
- **原資料**: `GPGPU × クロスシミュレーション：物理初心者でも「リッチな布表現」を自在に操る！独自の構築アプローチとUE5での最適化の実践.pdf`
- **原資料ページ数**: 110
- **主題**: PBDベースのRealtime Clothを自作し、GPGPU化・UE5 Plugin化・GPU最適化まで進める実装過程

## この資料で分かること

- Bone PhysicsとCloth Physicsをどう比較し、なぜ自作Clothへ進んだか。
- Gravity / Mass / PBD / ConstraintというRealtime Clothの基礎。
- Structure / Shear / Bending Constraintの役割とUVを使ったSetup方法。
- GPU並列化で起きるRace Conditionと、Gauss-Seidel + Coloring / Jacobi + Atomicの違い。
- Simulation MeshからRender MeshへのSimple Offset / TBN Offset。
- UE5 PluginとしてVertexFactory / Deformer Graphへ深く依存せず、WPO + Textureを境界にした理由。
- AoS→SoA、Branch削減、`rcp` / `rsqrt`、Scatter→Gather試行、LDS、Solver統合、Fetch Timing、超統合Solverまでの最適化過程。
- うまくいかなかったGather化・Morton Sort・PIX計測崩れも含む実験結果。

## 情報境界

本文中の性能値は講演者の検証環境・Mesh・Parameter・GPU・計測方法に依存するSource Factです。一般的なUE5 Clothの性能保証やPS5実機値として扱いません。特にRTX 3050を用いた「PS5を幻覚する」比較は、講演自身がTFLOPSの近さを使った近似検証として提示しているものです。

---

# 1. タイトル・登壇者・講演の導入

### Slide 1 — タイトル

`GPGPU × クロスシミュレーション`。副題は「物理初心者でも『リッチな布表現』を自在に操る！独自の構築アプローチとUE5での最適化の実践」。

### Slide 2 — 自己紹介

- 株式会社スパーク
- エンジニア R&D
- 小林 新汰（こばやし あらた）

### Slides 3-6 — SPARK GEAR2 の宣伝・紹介

原資料ではSPARK GEAR2のEditor画面、Particle Effect例、複数EffectのVisual Sampleが掲載される。ここは講演本題前のProduct紹介で、技術本文とは分けて保持する。

- Slide 3: Effect EditorとParticle例。
- Slide 4: 複数Particle Effectの作例。
- Slide 5: Particle EffectのVisual montage中心のSlide。
- Slide 6: Editor / Preview画面の紹介。

### Slide 7 — 「こんな感じ」

ClothのSkirt VisualとProfiler表示を提示し、この後扱う自作Cloth Simulationの完成イメージを先に見せる。

### Slide 8 — 目次

原資料の順序は次の通り。

1. 導入
2. クロスシミュレーションとは？
3. クロスシミュレーションの流れ
4. 制約構築方法
5. GPUと相性抜群なクロスシミュレーション
6. 埋め込み
7. プラグイン設計
8. 最適化

---

# 2. 導入 — なぜ自作したのか

### Slide 9 — 導入

Section title。

### Slide 10 — 作った理由

講演者が挙げる理由はかなり率直。

- 当時、物理と`ComputeShader`にハマっていた。
- ついでにクロスシミュレーションも作ってみたかった。
- `ChaosCloth`の使い方を勉強するのが面倒だった。
- **だったら作った方が早い。**

この「既存機能を否定したから」ではなく「自分で作って理解したかった」というMotivationは後半の締めまで一貫する。

### Slide 11 — はじめに

- 基本的なところがメイン。
- 凝ったことはしない。
- 慣れている人には退屈かもしれない。
- 箸休め程度に。

講演は高度なCloth論文の再現ではなく、物理初心者向けにRealtime Clothの基本とGPU最適化の実践を順に説明する構成。

---

# 3. クロスシミュレーションとは？

### Slide 12 — Section title

`クロスシミュレーションとは？`

### Slide 13 — 定義

スカートやカーテンなどの**布揺れ表現をシミュレーションする技術**。

方法は大きく:

- 事前にBakeして再生する方法
- Realtimeに計算する方法

があるが、この講演では**Realtimeのみ**を扱う。

### Slide 14 — Realtime布揺れは大きく2種類

1. **Bone / 骨物理**
2. **Cloth / 布物理**

### Slide 15 — Bone / 骨物理

「選択肢として現実的な布揺れの代表的な手法」として紹介。

**利点**

- 骨単位で揺らすため負荷が軽い。
- 骨を増やせば揺れ方を自然にできる。

**欠点**

- Weight Paintの調整が必要。
- 骨を増やすとAnimation負荷が高くなる。

原SlideではSkirtへBone構造を重ねたVisual Exampleも示される。

### Slide 16 — Cloth / 布物理

「コスト度外視リッチな布揺れの代表的な手法」。

**利点**

- リッチな揺れ方を実現できる。

**欠点**

- 基本的には負荷が高い。

### Slide 17 — ゲームではBone Physicsの採用が基本

講演者は「実際のゲーム開発では骨物理が主流」と説明する。原Slideは既存Bone Physics Solutionの例もVisualで提示し、Productionでは軽量なBone方式が現実的な選択肢であることを示す。

---

# 4. クロスシミュレーションの流れ

### Slide 18 — Section title

`クロスシミュレーションの流れ`

### Slide 19 — 片手に収まる手順

Simulationは「片手に収まる手順で完結」すると説明し、以降は1枚の布Meshを例に進める。

### Slide 20 — Gravity

各頂点へ**重力の影響**を与える。

### Slide 21 — Mass

布を構成する各頂点へ質点`Mass`を与える。

- 各頂点にMassを持たせる。
- **Massを0にすると落下しなくなる。**

これは固定点を作る直感的な例として説明される。

### Slide 22 — Position Based Dynamics (PBD)

各頂点へ`Position Based Dynamics (PBD)`を適用する。

### Slide 23 — PBDを大雑把に説明すると

講演では正確性をあえて削いだ初心者向け説明として、PBDを**「2点間の距離を保つ処理」**と説明する。

- ちょうどいい
- 離れすぎ
- 近すぎ

という3状態のVisual Comparisonを使い、2点間距離を目標へ戻す感覚を示す。

### Slide 24 — 全体へ適用すると布になる

この距離維持処理を全体へ適用することで、動きを持たせながら布形状を維持できる。結果として布らしい見た目が生まれる。

### Slide 25 — 正確には「頂点」ではなく「Constraint」

直前の説明を修正し、正しくは:

> 「すべての頂点」ではなく「すべての制約」に対して処理を行う。

2点間を結んだもの、つまり辺・Edgeを**Constraint**と呼ぶ。

### Slide 26 — Constraintの種類

- Structure
- Shear
- Bending

![PBD Constraint overview — 原資料の技術内容を基に再構成](./images/cedec2026_007_pbd_constraints_ja.svg)

### Slide 27 — Structure

`Structure`は**縦横の距離を維持するConstraint**。

- 布の骨格を作る。
- 最も基本的なConstraint。

### Slide 28 — Shear

`Shear`は**斜めの距離を維持するConstraint**。

- 単体では少しクシャっとした表情が出る。
- 原資料では「単体だと謎な見た目」とコメントしている。

### Slide 29 — Bending

`Bending`は**ひとつ飛ばした隣との距離を維持するConstraint**。

- 少しクルっと丸みを帯びる。
- 原資料では「布らしさにかなり寄与」と説明。

### Slide 30 — Constraintの相互作用

3つのConstraintが相互作用することで布っぽい挙動が生まれる。

ここでは1種類だけを「Cloth」と見るのではなく、Structure / Shear / Bendingの組み合わせが見た目を決めるという流れになっている。

---

# 5. Constraint構築方法

### Slide 31 — Section title

`制約構築方法`

### Slide 32 — Setupが必要

Constraintを作るにはSetup処理が必要。

- 単純な布切れは簡単。
- Skirtのような形は難しい。

### Slide 33 — 「愚直な方法」で解く

講演者は「Algorithmでスマートに解決したいが、そんな頭はない」としたうえで、**愚直な方法で解決する**ことにしたと説明する。

### Slide 34 — UV座標を利用

Constraint SetupへUV座標を利用。

- 格子状にできる。
- 上下左右の基準も明確になる。

原SlideではMeshとUV Layoutを並べている。

### Slide 35 — 複雑な形状も作れる

格子状の構造を担保しつつ、穴を開けたり結合したりすることで複雑な形状も作れる。

### Slide 36 — 数ClickでSetup

Editor上で「数ポチ」で簡単にSetupできる状態までTool化している。

---

# 6. GPUと相性抜群なクロスシミュレーション

### Slide 37 — Section title

`GPUと相性抜群なクロスシミュレーション`

### Slide 38 — PBD自体より物量が重い

- Cloth Simulationは重い処理。
- PBDの計算自体は軽量。
- Bottleneckは**圧倒的な物量**。

### Slide 39 — CPU側の問題

- 頂点は約数千。
- Constraintはそれ以上。
- CPUは軽量な処理を大量に並列でこなすのが苦手。

### Slide 40 — GPU側の相性

GPUは同じ計算を大量に並列実行するのが得意。

Clothへ当てはめると:

1. すべてのConstraintがPBDという同じAlgorithmを回す。
2. Constraint数が大量にある。

このため「相性がよさそう」という判断になる。

---

# 7. 並列処理とRace Condition

### Slide 41 — 競合問題

並列処理では、同じTimingで同じMemoryへWriteすると結果が壊れたり不定になったりする。

### Slide 42 — TeleportTown / TeleportDungeonの例

講演ではRace ConditionをCharacterの座標更新で説明する。

```cpp
void TeleportTown()
{
    SetWorldLocation(0, 0, 0);
}

void TeleportDungeon()
{
    SetWorldLocation(100, 100, 100);
}
```

これらを同時に呼ぶと「どこにTeleportする？」→**わからない**。

Deviceによって結果が変わったり、壊れたりする可能性がある。

### Slide 43 — Clothでは最大12 Constraintが同じVertexを参照

講演の構成では、最大で**12のConstraintが同じ頂点を参照**して競合する。

### Slide 44 — 2つのConstraint Solve方式

1. **Gauss-Seidel法**
   - Coloringで即時更新。
2. **Jacobi法**
   - Atomicで遅延更新。

![Gauss-Seidel / Jacobi — 原資料の技術内容を基に再構成](./images/cedec2026_007_jacobi_parallelism_ja.svg)

### Slide 45 — Gauss-Seidel: 全Constraintが同時に競合するわけではない

競合するConstraintと競合しないConstraintは分けられる。

### Slide 46 — Coloring

競合しないGroupごとに色を割り振る。この分け方を**Coloring**と呼ぶ。

### Slide 47 — Gauss-Seidelの利点・欠点

**利点**

- 計算結果が即時反映される。
- 安定性・収束が速い。

**欠点**

- ColoringのSetupが必要。
- 収束が速すぎて揺れ感が薄くなる。
- DispatchがGroup数だけ増える。原資料例では**1 → 12回**。

### Slide 48 — Jacobi: 競合を許容する

Gauss-Seidelとは逆に「競合は発生するもの」として扱う。

- WriteのみLock。
- ReadはLock Free。
- Lock CostをWrite側だけに抑える。

### Slide 49 — 2 BufferでLock-free Read

Jacobiでは2つのBufferを用意。

1. **予測座標**
   - Constraintを無視した場合に、頂点が「ここまで移動するだろう」と予測した座標。
2. **移動量Buffer**
   - 計算した移動量を一時的に溜める場所。

Flow:

- 予測座標をReadしてConstraintを解決。
- 必要な移動量をBufferへAtomic加算してWrite。
- Lock CostはWriteのみに抑える。

### Slide 50 — 「荒ぶる」

Jacobiは収束を待たずに一斉に移動するため挙動が荒ぶる。原資料では**減衰で解消**すると説明する。

### Slide 51 — Jacobiの利点・欠点

**利点**

- Setup不要。
- Dispatchが1回で済む。
- 移動が一括で行われるため、局所的に不自然な挙動が発生しにくい。

**欠点**

- 遅延更新・移動量減衰が原因で挙動が荒ぶることがある。
- Atomic演算の処理速度はDevice性能へ大きく依存する。

### Slide 52 — 見た目の比較

原資料の表現をそのまま残すと:

- Gauss-Seidel: 収束が速いので**「スンッ」**という感じ。
- Jacobi: 収束が遅いので**「ふわ〜」**という感じ。

Visualでも2つのSkirt挙動を比較している。

### Slide 53 — 採用した方式

**Jacobiを採用。**

理由は:

- 揺れ方の好き嫌い。
- 負荷懸念。

Algorithmの理論上の収束性だけでなく、見た目とPerformanceを同じDecisionへ入れている。

---

# 8. 埋め込み — Simulation MeshからRender Meshへ

### Slide 54 — Section title

`埋め込み`

### Slide 55 — Embeddingの必要性

Simulation結果（頂点座標）をRender Meshへ反映する必要がある。そのままでは見た目に使えない。

`Simulation Mesh → Render Mesh`という役割分離を最初に置く。

### Slide 56 — Embeddingは大きく2種類

- **Simple Offset**
  - ペラペラな布に適する。
- **TBN Offset**
  - Volumeのある部位（尻尾など）に適する。

### Slide 57 — Simple Offset

Simulation頂点の移動量をOffsetとして加算する。

- Skirt等、薄い布へ適する。

### Slide 58 — TBN Offset

移動量を`Tangent / Bitangent / Normal`の3軸へ分解してから反映する。

- 尻尾等、Volumeを持つ部位へ適する。

### Slide 59 — Simple Offsetの落とし穴

Volumeのある部位へSimple Offsetを使うと破綻する。

原資料のVisual Comparison:

- TBN Offset: **回転しても立体感**を維持。
- Simple Offset: **回転するとぺったんこ**になる。

---

# 9. UE5 Plugin設計 — WPO + Textureを境界にする

### Slide 60 — Section title

`プラグイン設計`

### Slide 61 — Vertex Buffer経由はPluginとして非現実的

Plugin対応を考えると、頂点Bufferを経由した変位は非現実的と判断。

- `VertexFactory`
- `Deformer Graph`

は拡張できるが、保守性・安定性に難がある。

そこで**`WorldPositionOffset (WPO)`を使うApproach**を採用。思想は`VAT`に近いと説明する。

### Slide 62 — Unique UVを付与

EditorでUnique UVを付与する。

- 変位が発生するSectionだけUVを割り当てる。
- Texture Sizeを最小限へ抑えられる。
- VRAMに優しい。

### Slide 63 — Textureへ法線変位 / 頂点変位を保持

原資料ではTextureの上下領域を使い、上側へ法線変位、下側へ頂点変位を格納するVisualを示す。

### Slide 64 — WPO方式の利点・欠点

**利点**

- 高い保守性。
- WPOの仕様変更が起きない限り維持しやすい。

**欠点**

- `WorldPositionOffset`を使うと`VertexOnly` ShaderがAttachされない。
- 原資料では「Character Shaderは基本的にMaskedなことが多いから、あまり気にすることはない」とコメント。

![Embedding / WPO pipeline — 原資料の技術内容を基に再構成](./images/cedec2026_007_embedding_wpo_pipeline_ja.svg)

---

# 10. 最適化 — GPGPUへ移しただけでは重い

### Slide 65 — Section title

`最適化`

### Slide 66 — GPGPUなのに約1.08 ms

GPGPU Clothを組んだ初期結果は**約1.08 ms**。

講演者の評価は「重い…」。

### Slide 67 — CPU実装をそのまま移しても理想結果にはならない

- 理論上GPGPUへ適しているだけでは足りない。
- CPU実装を愚直にGPUへ移植しただけでは理想の結果は得られない。
- GPU設計へ適した実装変更・最適化が必要。

---

# 11. AoS vs SoA

### Slide 68 — Data保持方法を改善

Clothで参照するData Layoutを見直す。

- `Array of Structures (AoS)`
- `Structure of Arrays (SoA)`

### Slide 69 — AoS

要素をStructへまとめ、1つの`StructuredBuffer`で進行。

**利点**

- 保守しやすい。

**欠点**

- GPU設計と相性が悪い。

### Slide 70 — SoA

要素ごとに`StructuredBuffer`を分ける方式。

**利点**

- GPU設計と相性が良い。

**欠点**

- Slotを圧迫する。
- 保守性が悪い。

### Slide 71 — SoAを採用

このClothでは**軽量であることが最重要**としてSoAを採用。

Source計測:

- 約`1.08 ms → 0.99 ms`
- 改善幅: 約`0.09 ms`

---

# 12. PBDの計算量を均一化する

### Slide 72 — 最適化前のCode

原資料のCode ScreenshotをMarkdownへ転記する。

```hlsl
float Weight = GetInvMass(Predict0) + GetInvMass(Predict1);
float Alpha = Compliance * InvDeltaTimeSq;
if (Weight + Alpha <= 0.0)
{
    return;
}

float3 Diff = GetPredict(Predict0) - GetPredict(Predict1);
float Len = length(Diff);
if (Len <= 0.0)
{
    return;
}

float Grad = Len - Constraint.EdgeLength;
if (Grad <= 0.0)
{
    return;
}

Diff /= Len;
float3 Corr = -Grad / (Weight + Alpha);
float3 CorrVec0 =  Corr * Diff * GetInvMass(Predict0);
float3 CorrVec1 = -Corr * Diff * GetInvMass(Predict1);
```

### Slide 73 — 欠点List

1. **割り算・除算をしている**
   - GPUは割り算が苦手。
2. **Return Timingが頂点ごとに異なる**
   - GPUは「みんなが同じことを、同じTimingで、同じ速度で行うこと」が最高効率。
   - Dynamic Branchで足並みが不揃いになる。
3. **`length`を使用している**
   - 計算Costが高い方。

### Slide 74 — 割り算・除算の排除

- 割り算・除算は逆数の掛け算で近似できる。
- HLSLには逆数を高速に求める`rcp`がある。
- 割り算を`rcp`へ置き換えて高速化を図る。

### Slide 75 — Early Returnより足並み

CPUではBranchによるEarly ReturnでCostを抑えるのが原則だが、GPUは考え方が異なる。

原資料の表現:

> みんなが同じことを同じタイミングで同じ速度で行うことが最高効率。

Branchで足並みが乱れるくらいなら、無駄な計算をさせた方が速い場合もある。

PBDでは移動量0のときBranchしていた処理を、**0を乗算する方式**へ変更する。

### Slide 76 — `length`を置き換える

`length`は重く、汎用的な高速化例があると説明。

- 足し算
- 掛け算
- ルート逆数の組み込み関数

へ分解して置き換える。

### Slide 77 — 最適化後のCode

原資料右側に示された最適化後Excerpt:

```hlsl
float Alpha = Compliance * InvDeltaTimeSq;
float InvWeight = (Weight + Alpha > 0.0) ? rcp(Weight + Alpha) : 0.0;

float3 Diff = GetPredict(Predict0) - GetPredict(Predict1);
float DiffSq = SizeSquared(Diff);

float InvLen = rsqrt(DiffSq + 1.0e-9);
float Len = DiffSq * InvLen;
float Grad = Len - Constraint.EdgeLength;

float Corr = -Grad * InvWeight * InvLen;
float3 CorrVec0 =  Corr * Diff * GetInvMass(Predict0);
float3 CorrVec1 = -Corr * Diff * GetInvMass(Predict1);
```

### Slide 78 — 結果

- 約`0.99 ms → 0.95 ms`
- 約`0.04 ms`改善。
- 効果の大半は**Branch削減**。
- 逆数・`length`周りの置換効果は小さいが0ではない。

---

# 13. Scatter vs Gather

### Slide 79 — 2つの処理方式

Constraint Solveには:

1. **Constraint-based Scatter**
   - Thread展開数はConstraint数に依存。
2. **Vertex-based Gather**
   - Thread展開数はVertex数に依存。

がある。

### Slide 80 — Scatter

**利点**

- 実装が簡単。
- 計算重複が発生しない。

**欠点**

- Thread数が肥大化する傾向。

### Slide 81 — Gather

**利点**

- Thread数を抑えられる。

**欠点**

- 事前に頂点ごとのConstraint参照Listを作る必要がある。
- 計算重複が発生する。

### Slide 82 — 「最新GPUはGatherが速いらしい」ので試す

現行はScatter。講演者は「風の噂で最新GPUはGatherが早い“らしい”」と聞き、興味から試す。

### Slide 83 — Gatherは計算量が2倍になる

**Scatter**

- Constraint Aを解決すると、Vertex AとVertex Bの両方を解決できる。
- 1つのConstraintで2つのVertexが解決。

**Gather**

- Vertex A側でもConstraint Aを解く。
- Vertex B側でもConstraint Aを解く。
- 1つのConstraintで1つのVertexしか解決できないため、同じConstraint計算が重複。

### Slide 84 — 単純置換は悪化

Source計測:

| Method | Cost |
|---|---:|
| Scatter | 約0.95 ms |
| Gather | 約1.32 ms |

約`0.37 ms`悪化。

「Atomicを減らす / Thread数を抑える」だけでは勝てず、計算重複が効いたFailure Caseとして残す。

---

# 14. 統合SolverとLDS

### Slide 85 — Vertex-baseならSolverを統合できる

従来:

- `PreSolve` / `PostSolve`: Vertex数でThread数を決定。
- `SolveConstraints`: Constraint数でThread数を決定。

Vertex-baseへ寄せると:

- `PreSolve`
- `SolveConstraints`
- `PostSolve`

すべてVertex数基準にでき、**1 Shaderへ統合できる可能性**が出る。

### Slide 86 — Gather自体は遅かったが統合は試す

Gatherと同じく改善しない可能性はあるが「物は試し」。ただし前提として**LDS**が必要。

### Slide 87 — LDSとは

呼び方:

1. 共有Memory
2. `Local Data Share (LDS)`
3. `Thread Group Shared Memory (TGSM)`

本質は一時Memory領域。共有Memoryへ値を詰めると、他Threadから高速に参照できる。

### Slide 88 — 危険な例

隣接値を自身へ加算する例で、VRAMを直接更新すると隣ThreadのWrite完了保証がない。

```hlsl
for (int i = 1; i < 5; ++i)
{
    // こういう書き方は危険
    // 隣のスレッド(BatchIndex + i)が書き終わった保証がない
    float4 NeighborPos = PositionA_UAV[BatchIndex + i];
    PositionA_UAV[BatchIndex] = PositionA_UAV[BatchIndex] + NeighborPos;
}
```

原資料では「このやり方はダメ、危ない」と説明する。

### Slide 89 — 正しく進めるならDouble Buffer + Dispatch

VRAM上で安全に順序を進めるには、Double Bufferを使い、段階ごとに新しいDispatchを叩く必要がある。

原資料は概念的に:

```hlsl
// 新しくDispatchを叩く
float4 NeighborPos = PositionA_UAV[BatchIndex + 1];
PositionB_UAV[BatchIndex] = PositionA_UAV[BatchIndex] + NeighborPos;

// 新しくDispatchを叩く
float4 NeighborPos = PositionB_UAV[BatchIndex + 2];
PositionA_UAV[BatchIndex] = PositionB_UAV[BatchIndex] + NeighborPos;

// 新しくDispatchを叩く
float4 NeighborPos = PositionA_UAV[BatchIndex + 3];
PositionB_UAV[BatchIndex] = PositionA_UAV[BatchIndex] + NeighborPos;
```

のように段階を分けている。

### Slide 90 — LDSへ置き換えると1 Dispatchにできる

```hlsl
groupshared float4 SharedPosition[1024];

SharedPosition[BatchIndex] = PositionA_UAV[BatchIndex];
GroupMemoryBarrierWithGroupSync();

for (int i = 1; i < 5; ++i)
{
    float4 NeighborPos = SharedPosition[BatchIndex + i];

    GroupMemoryBarrierWithGroupSync();
    SharedPosition[BatchIndex] += NeighborPos;
    GroupMemoryBarrierWithGroupSync();
}
```

LDS + Barrierで同一Dispatch内の同期へ置き換える。

### Slide 91 — LDSの制限

共有Memoryなので容量制限がある。

講演環境ではHardware / API差により最大:

- `float4` 2,048
- または`float4` 1,024

と説明。これがSimulation可能Vertex数へ制限を課す理由になる。

### Slide 92 — 統合Solver Shader試作

結果をLDS `SharedPredict`へ書き、Barrierで同期を待つ。

Source ScreenshotからのExcerpt:

```hlsl
float4 Position = PositionUAV[BatchIndex];
float4 Predict = Position;
float4 Velocity = VelocityUAV[BatchIndex];

if (bIsValid && GetInvMass(Predict) > 0.0)
{
    GetVelocity(Velocity) += DeltaTime * Gravity;

    GetPredict(Predict) = GetPosition(Position);
    GetPredict(Predict) += DeltaTime * Damping * GetVelocity(Velocity);

    SharedPredict[BatchIndex] = Predict;
}
else if (bIsValid)
{
    SharedPredict[BatchIndex] = Predict;
}

GroupMemoryBarrierWithGroupSync();
```

### Slide 93 — 統合Solverの結果

- 約`0.95 ms → 0.81 ms`
- 約`0.14 ms`改善。
- **Dispatchを3 → 1回へ減らしたことが効果的**。
- 原資料の評価は「大成功！！」。

---

# 15. Fetch / Latency / ALU / Stall

### Slide 94 — 用語集

**Fetch**

- MemoryからDataを読み込むこと。

**Memory Latency**

- ざっくり言うとFetchの待ち時間。

**ALU (Arithmetic Logic Unit)**

- 加減乗除・行列計算等を担当する処理Unit。

**Stall**

- 「Memory LatencyでALUが待たされる」状態。
- 原資料では「ALUが待たされる = Stallする」という説明。

### Slide 95 — GPUに不都合な作りを解消する

講演者は細かい説明を省きつつ、先ほどの「割り算を避ける」と同類として、GPUに不都合な作り方を解消すると位置付ける。

### Slide 96 — Fetch Timingがバラバラ

Source CodeではData FetchがShaderの複数箇所へ散っている。

例:

```hlsl
float4 Position = PositionUAV[BatchIndex];
float4 Predict = Position;
float4 Velocity = VelocityUAV[BatchIndex];

// ... 後段 ...
uint Start = OffsetSRV[BatchIndex];
uint End = OffsetSRV[BatchIndex + 1];

// ... さらに後段 ...
float4 Normal = NormalSRV[BatchIndex];
float4 Origin = OriginSRV[BatchIndex];
// InfluenceもここでFetch
```

### Slide 97 — Fetch待ちでALUがStallする

Fetchが終わらないと計算が進まない。

原資料の説明:

> 位置座標のFetch LatencyによってALUがStallする。

### Slide 98 — Fetchを先頭へ集める

Source ScreenshotのExcerpt:

```hlsl
bool bIsValid = BatchIndex < NumPoints;
if (bIsValid)
{
    Position = Predict = PositionUAV[BatchIndex];
    Velocity = VelocityUAV[BatchIndex];
    AnimDelta = AnimDeltaSRV[BatchIndex];

    Start = OffsetSRV[BatchIndex];
    End = OffsetSRV[BatchIndex + 1];
    NeighborCount = End - Start;

    Normal = NormalSRV[BatchIndex];
    Origin = OriginSRV[BatchIndex];
    Influence = InfluenceSRV[BatchIndex];
    InvBoneMatrix = ComputeInvBoneMatrixWithLimitedInfluences(
        Influence.Bones,
        Influence.Weights);
}

UNROLL
for (uint Index = 0u; Index < 12u; ++Index)
{
    uint LocalIndex = Start + Index;
    PackedNeighbor[Index] =
        (bIsValid && LocalIndex < End)
            ? NeighborSRV[LocalIndex]
            : 0xFFFFFFFF;
}
```

### Slide 99 — Fetch Timing改善結果

- 約`0.81 ms → 0.65 ms`
- 約`0.16 ms`改善。
- 原資料は「GPUに寄り添った書き方が重要」とまとめる。

---

# 16. 超統合Solver

### Slide 100 — Cloth全体を1 Dispatchへ

クロスシミュレーション全体が**1回のDispatch**で完結する構成へ進める。

段階値:

1. **Substep統合**
   - 約`0.65 ms → 0.36 ms`
2. **Embedding追加**
   - 約`0.36 ms → 0.37 ms`
   - Threadあたりの計算量が増加して少し悪化。
3. **Normal算出統合**
   - 約`0.37 ms → 0.25 ms`
   - 原資料コメント: `PIXは暴れ狂ってる`

### Slide 101 — 余談: PIXがおかしくなった

1 Dispatchへ統合したところPIX計測が崩れた。

- `stat`は正常。
- `Unreal Insights`は正常。
- `Nsight`は正常。
- PIXだけ「なんか知らんが壊れた」。

このTooling FailureもSourceの一部として残す。

### Slide 102 — Morton Sortは悪化

Simulation MeshへSpatial Sort（Morton Sort）を試す。

結果:

- 約`0.25 ms → 0.27 ms`
- 約`0.02 ms`悪化。

理由として、**UVベースで構築したConstraintのLayoutが既に最適解に近かった**と説明する。

### Slide 103 — 実Parameterでは約0.05 ms

検証用Parameterから実際のParameterへ戻して計測。

- 約`0.05 ms`。

### Slide 104 — 14枚揺らしても約0.05 ms

Clothを14枚揺らしたCaseでも約`0.05 ms`。

原資料は**Overlapの恩恵**と説明する。

### Slide 105 — 960 → 256 Vertexでも見た目は良さそう

- 960 Vertex
- 256 Vertex

をVisual Compareし、「Vertex数は節約した方が良かったかも」と振り返る。

![Optimization journey — 原資料の技術内容を基に再構成](./images/cedec2026_007_optimization_journey_ja.svg)

---

# 17. Chaos Cloth比較とHardware Proxy検証

### Slide 106 — Chaos Clothと比較

原資料自身が「CPUとGPUを比べるのはナンセンスだけど比較」と断ったうえでProfiler値を並べる。

Source Visualから読み取れる主な値:

| Marker | Count | Time |
|---|---:|---:|
| `GpuCloth` | - | 0.05 ms |
| `GpuCloth.SolveIntegrated` | - | 0.05 ms |
| `Chaos Cloth Simulate` | 1 | 0.81 ms |
| `Chaos Cloth Solver Update` | 1 | 0.80 ms |
| `Chaos Cloth Solver Update Solver Step` | 1 | 0.65 ms |
| `Chaos Cloth Solver Update Cloths` | 1 | 0.08 ms |
| `Chaos Cloth Solver Update Post Solver Step` | 1 | 0.04 ms |
| `Chaos Cloth Get Simulation Data` | 1 | 0.02 ms |
| `Chaos Cloth Solver Update Pre Solver Step` | 1 | 0.01 ms |
| `Chaos Cloth Skin Physics Mesh` | 1 | 0.01 ms |
| `Chaos Cloth Update Collider` | 2 | 0.01 ms |
| `Chaos Cloth Solver Calculate Bounds` | 1 | 0.01 ms |
| `Chaos Cloth Solver Particle Pre Substep Kinematic Interpolation` | 5 | 0.01 ms |
| `Chaos Cloth Solver Particle Pre Simulation Transforms` | 1 | 0.01 ms |
| `Chaos Cloth Solver Collision Pre Simulation Transforms` | 1 | 0.00 ms |
| `Chaos Cloth Solver Update Solver Fields` | 1 | 0.00 ms |

このTableはCPU/GPUの同条件Benchmarkではなく、Slide上のProfiler表示を失わないための転記。

### Slide 107 — 「PS5を幻覚する」

PS5実機の代わりに、TFLOPSが近いGPUとしてRTX 3050を用意した検証。

- RTX 5090: 約`104.8 TFLOPS`
- RTX 3050: 約`6.77 TFLOPS`
- PS5: 約`10.3 TFLOPS`

原資料は「理想はRadeon製だった」とし、この環境で負荷を測る。

### Slide 108 — RTX 5090 / RTX 3050比較

原資料の結論は**約2倍ぐらいの負荷増加**。

Source Visualの表示値:

| Marker | RTX 5090 | RTX 3050 |
|---|---:|---:|
| `GpuCloth` | 0.05 | 0.09 |
| `GpuCloth.SolveIntegrated` | 0.05 | 0.09 |
| Unreal Insights `Dispatch (141)` | 0.14 ms | 0.27 ms |
| `UpdateAllPrimitiveSceneInfos` | 0.17 ms | 0.32 ms |
| `GpuCloth` timeline | 0.14 ms | 0.27 ms |
| `GpuCloth.SolveIntegrated` timeline | 0.14 ms | 0.27 ms |

これはPS5実機測定ではなく、RTX 3050をProxyとして用いた講演内検証。

### Slide 109 — 軽いことは「選択肢の多さ」に直結する

超統合SolverならGauss-Seidelの負荷も抑えられるとして、同じ構成で:

- Gauss-Seidel: `GpuCloth 0.09` / `SolveIntegrated 0.09`
- Jacobi: `GpuCloth 0.05` / `SolveIntegrated 0.05`

をVisualで比較。

原資料のまとめ:

- **負荷が低い・軽いことは正義。**
- 取れる「選択肢の多さ」に直結する。
- 負荷の観点だけで採用を見送る判断は、エンジニアとしてもおもしろくない。

---

# 18. 締め

### Slide 110 — おわり!!!

原資料の締めのMessageも保持する。

- 内製するの楽しかった！
- この程度の成果物はAIなら失敗を経験せずに1日で作れる（はず）。
- でも**失敗を踏むことで得られることもある**。
- だから内製開発で遊ぼう！
- ご清聴ありがとうございました。
- 質疑あれば。

---

# 19. 追加の読み解き — Source本文を削らない補助Layer

ここからは原資料のSlide順本文ではなく、上の内容を横断して理解しやすくするための追加整理。

## 19.1 この講演のDecision Trail

```text
Realtime Clothを自作
    ↓
PBD + Structure / Shear / Bending
    ↓
UVをConstraint Setup Dataに利用
    ↓
大量ConstraintをGPUへ
    ↓
Race Condition
    ↓
Gauss-Seidel vs Jacobi
    ↓
Jacobi採用
    ↓
Embedding
    ↓
WPO + TextureでUE5 Plugin境界
    ↓
1.08 msを起点にGPU向け再設計
    ↓
SoA / Branch削減 / Solver統合 / Fetch前倒し
    ↓
失敗: Gather単純置換 / Morton Sort
    ↓
超統合Solver
    ↓
実Parameterで約0.05 msのSource Case
```

## 19.2 最適化の見方

この資料ではOptimization Techniqueを成功例だけ並べていない。

- SoA: 改善。
- Branch削減: 改善。
- Gather単純置換: 悪化。
- Solver統合: 改善。
- Fetch前倒し: 改善。
- Morton Sort: 悪化。
- 1 Dispatch化: PIX計測だけ崩れるFailure。

そのため、中心にあるのは「有名Techniqueを適用する」ことではなく、**仮説を1つ試してProfilerで確認し、悪化も残して次の設計へ進むこと**と読める。

## 19.3 Performance値を単純な累積Speedupとして読まない

各測定PointでShader Scopeや条件が変化するため、`1.08 → 0.99 → 0.95 → 0.81 → 0.65 → 0.25 → 0.05 ms`を同一条件の一本のBenchmark Curveとして扱わない。

原資料の価値は数値そのものより、どの設計変更で何が改善・悪化したかを追える点にある。
