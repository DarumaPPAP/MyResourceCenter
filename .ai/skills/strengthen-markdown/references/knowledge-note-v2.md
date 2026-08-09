# Knowledge Note V2 — Depth Contract

## Goal

Knowledge Note V2 は「講演要約」ではなく、**原資料を毎回開き直さなくても、主要な技術判断・実装構造・性能条件・失敗理由・制約を再利用できる技術資料**を作るための出力規格です。

情報量を増やすこと自体を目的にしません。Sourceに存在する技術情報を落とさず、検索・理解・比較・再検証できる形へ再構成します。

## Core principles

1. **Source coverage first**
   - 先に全ページ / 全スライド / Speaker Notes / 表 / Code / Caption を確認する。
   - 要約を先に作ってから肉付けしない。
   - Sourceの主要Topicを列挙し、MarkdownのSectionと対応付けてから本文を書く。

2. **Decision trailを残す**
   - Problemだけでなく、Requirement → Attempts → Rejected alternatives → Adopted design → Result → Constraint を追えるようにする。
   - 「何をしたか」だけでなく「なぜそうしたか」を残す。

3. **Implementation detailを保持する**
   - Buffer / Texture format / Data structure / Pass順 / Thread group / Shader stage / Synchronization / Memory layout / Pseudocode / Equation / Tool setting 等、Sourceにある具体情報を削らない。

4. **Performanceは条件付きFactとして残す**
   - ms / FPS / Memory / Bandwidth / Resolution / GPU / Platform / Preset / Scene condition を分離しない。
   - 数字だけを抜き出して一般性能として扱わない。

5. **Failure modeをKnowledgeとして扱う**
   - Artifact、Overflow、Ghosting、Aliasing、Divergence、Cache miss、Maintenance cost、Authoring difficulty 等、採用案の弱点も保持する。

6. **Source Factと解釈を混ぜない**
   - Sourceに直接ある内容は通常本文。
   - 一般化は `解釈`、Source不足の推定は `推測`、図の再構築は `再構成` と明記する。
   - Unity固有の移植案は原則 `Unity-Knowledge-Products` へ派生させる。

7. **水増し禁止**
   - Sourceにない背景説明、一般論、常識的なTipsを大量に追加して文字数を満たさない。
   - 同じ意味の言い換えを繰り返さない。

## Required metadata

V2 documentは冒頭に次を持つ。

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: ...
level: ...
engine: ...
source_format: PDF | PPTX | ...
source_scope: full | partial
coverage_status: complete | partial
language: ja (technical identifiers preserved in English)
-->
```

`partial` の場合は `情報境界` で取得不能範囲を説明する。

## Recommended document structure

以下は固定テンプレートではなく、**Sourceに存在する情報を十分な深度で保持するための標準構造**です。該当しないSectionは無理に作らなくてよい。

```md
# Title

## この資料で分かること
- 3〜8個程度のNavigation summary

## 原資料カバレッジ
| Source範囲 | 主題 | Knowledge Note Section | Coverage |
|---|---|---|---|
| slides 1-12 | Problem / requirements | 問題設定 | Full |
| slides 13-34 | Architecture | Pipeline | Full |

## 背景・問題設定
- 既存方式
- 制約
- Requirements
- Production上の困りごと

## Architecture / Pipeline
- Component
- Responsibility
- Pass order
- Data flow
- Input / Output

## Data / Buffer / Resource設計
- Format
- Size
- Lifetime
- Ownership
- Update timing
- Memory trade-off

## Algorithm / Math
- Step-by-step
- Equation
- Pseudocode / Code
- Numerical assumptions

## 実装詳細
- Shader stage / Compute dispatch
- API / Tool / Setting
- Synchronization
- Edge cases
- Authoring / Runtime flow

## 採用案に至るまで
### Attempt A
### Attempt B
### Adopted design
- 捨てた理由
- 採用理由

## 性能・品質評価
| Platform / GPU | Resolution | Condition | Metric | Result |
|---|---|---|---|---|

- Visual quality
- GPU / CPU / Memory / Bandwidth
- Best / worst case

## Failure Modes / 制約
- 何が壊れるか
- 発生条件
- 回避策
- 残る制約

## Production運用 / Scalability
- Content rule
- Debug view
- Authoring limitation
- Platform fallback
- Scalability strategy

## 再現・検証方法
1. Test scene / input
2. Capture point
3. Metrics
4. A/B comparison
5. Expected failure signature

## 用語・識別子
| Term | Meaning in this source |
|---|---|

## 情報境界
- Full / partial extraction
- Speaker Notes availability
- 外部補完の有無
- Sourceに存在しないため断定できないこと

## Knowledge Notes — 検証チェック
- 採用理由
- 捨てた案
- 性能条件
- 制約
- 再現方法
```

## Topic-specific depth profiles

### Rendering / Graphics
最低でもSourceに存在する範囲で以下を探索する。

- Render pipeline / Pass ordering
- Render target / Buffer / Texture format
- Coordinate space / Depth convention
- Culling / Visibility / LOD
- Shader stage / Wave / Quad / Derivative
- Compute dispatch / Atomic / Barrier / Synchronization
- Temporal history / Reprojection / Jitter
- Memory / Bandwidth / Occupancy / Register pressure
- Quality artifact / Failure mode
- Platform / Resolution / GPU条件

### Architecture / Tooling

- Component responsibilities
- Data ownership
- Input / Output
- State transition
- Extension point
- Serialization / Schema
- Error handling
- Build / Runtime boundary
- Migration / Compatibility
- Operational failure

### AI / LLM

- Input context
- Prompt / Tool boundary
- Structured Output schema
- Agent responsibility
- Evaluation metric
- Failure mode / hallucination boundary
- Human review
- Observability
- Cost / latency
- Production operation

### Dataset / Pipeline

- Source format
- Conversion step
- Schema
- Validation
- Lossy / lossless boundary
- Versioning
- Scale / count / file size
- Failure handling
- Reproducibility

## Source coverage procedure

Markdownを書き始める前に、内部作業としてSource Coverage Mapを作る。

各主要Topicについて最低限次を記録する。

```text
Source range:
Topic:
Claim / technique:
Important numbers:
Code / equation / structure:
Decision / reason:
Failure / limitation:
Target Markdown section:
```

Source Coverage Mapにある主要Topicが本文へ入っていない場合、publishしない。

## Detail preservation rules

次の情報は「細かいから」という理由で削除しない。

- 数値とその測定条件
- Buffer / Texture format
- Bit packing
- Thread / Tile / Cluster / Slice count
- Resolution
- Platform / GPU
- Pass順
- API / Shader identifier
- Equation
- Pseudocode
- Algorithm step
- Rejected approach
- Artifact発生条件
- Memory / Bandwidth cost
- Content authoring constraint
- Debug / Validation procedure

## Evidence style

重要Factには、可能な範囲でSource範囲を併記する。

例:

```md
### Overflow-Min Depth trick（slide 72-79）
```

または表の `Source` 列に `slide 72` / `page 35` を付ける。

Source page/slide番号が取得できない資料では無理に推測しない。

## Density guidance

文字数は品質そのものではないが、長い原資料が数段落へ潰れる事故を防ぐための目安として使う。

- 〜20 pages/slides: Source量に応じて数千〜1万字程度になることが多い
- 20〜60 pages/slides: 8,000〜20,000字程度になることが多い
- 60+ pages/slides: 12,000〜30,000字以上になることもある

これはquotaではない。Sourceが短い場合は短くてよく、Sourceが濃い場合は上限を設けて圧縮しない。

## Anti-summary acceptance

次の状態ではV2としてpublishしない。

- `この資料で分かること` と数個の箇条書きだけで主要内容を代用している
- Architecture/Pipelineが1段落で済まされている
- Sourceにある性能値の大半が消えている
- 採用案だけが残り、失敗案や比較理由が消えている
- Code / Equation / Data structureがSourceにあるのに全削除されている
- 長い講演を「概念」「メリット」「まとめ」の3章程度へ圧縮している
- Generic checklistや図captionで本文量を稼いでいる

## Completion definition

V2の完成条件は「長い」ではなく、次の質問へMarkdown単体で答えられること。

1. 何が問題だったのか。
2. どんな制約があったのか。
3. 何を試したのか。
4. 最終的に何を採用したのか。
5. どう実装されているのか。
6. どんなData / Resourceが流れるのか。
7. 性能はどの条件でどうだったのか。
8. 何が壊れうるのか。
9. 何が未解決 / Source外なのか。
10. 自分で検証するなら何を再現すればよいのか。
