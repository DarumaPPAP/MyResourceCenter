# strengthen-markdown

## Purpose

単純な文字起こし / 翻訳 / 講演要約を、**原資料を毎回開き直さなくても主要な技術判断・実装構造・性能条件・失敗理由・制約を追えるKnowledge Note**へ強化する。

原資料の内容は削らない。情報量を増やすための一般論や推測で水増しもしない。

Knowledge Note V2 の詳細規格は `references/knowledge-note-v2.md` を正本とする。

## Output marker

新規作成または全面再強化したDocumentは原則として以下を使用する。

```md
<!-- KNOWLEDGE_ENHANCED_V2 -->
```

既存 `KNOWLEDGE_ENHANCED_V1` はlegacyとして読み取り可能だが、V2へ移行する対象とする。

## Core rule — SummaryではなくSource-complete note

完成物は「この講演は何の話か」が分かるだけでは不足。

最低でもSourceに存在する範囲で、次の問いを追えること。

1. 何が問題だったか。
2. どんなRequirement / Constraintがあったか。
3. どんな方式を試したか。
4. 何を捨て、なぜ捨てたか。
5. 最終方式はどう動くか。
6. どんなData / Buffer / Resourceが流れるか。
7. Code / Equation / Algorithmはどうなっているか。
8. 性能値はどのPlatform / GPU / Resolution / Quality / Scene条件で得られたか。
9. どんなArtifact / Failure Mode / Edge Caseがあるか。
10. 再検証するなら何を再現すべきか。

Sourceに存在しない項目は無理に生成しない。

## Before writing — Source Coverage Map

本文を書く前に、原則として全ページ / 全スライド / Speaker Notes / 表 / Code / Captionを確認し、内部作業としてSource Coverage Mapを作る。

各主要Topicについて次を記録する。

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

長いSourceを最初に3〜5個の要点へ要約し、その要約だけを膨らませる手順は禁止。

## Add to the beginning

- tags
- level
- engine / target context（原資料側の対象。Unityへの適用解釈ではない）
- source_format
- `source_scope: full | partial`
- `coverage_status: complete | partial`
- この資料で分かること
- 原資料カバレッジ
- 読むときの注意点
- 検索キーワード

`原資料カバレッジ` では主要なSource範囲とMarkdown Sectionを対応付ける。page / slide番号が取得できる場合は保持する。

## Body depth rules

### Preserve the source structure

- 原資料のAgenda・主要章・設計判断・比較・性能値・コード・数式・失敗案・制約を保持する。
- 章は読みやすさのため再構成してよいが、主要Topicを欠落させない。
- 40+ page/slideの講演を数段落のOverviewへ縮約してpublishしない。
- 同じ意味の言い換えで文字量を増やさない。

### Preserve decision trail

可能な限り以下の流れを残す。

`Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → Constraint`

「採用した方式」だけでなく、Sourceにある捨てた案と理由をKnowledgeとして扱う。

### Preserve implementation detail

Sourceに存在する場合、次を削らない。

- Pipeline / Pass ordering
- Component responsibility
- Input / Output
- Buffer / Texture format
- Data structure / Memory layout
- Bit packing
- Tile / Cluster / Slice / Thread count
- Shader stage
- Compute dispatch
- Atomic / Barrier / Synchronization
- Coordinate space / Depth convention
- Culling / Visibility / LOD
- Temporal history / Reprojection / Jitter
- Code / Pseudocode
- Equation
- Tool setting / Authoring flow
- Debug view / Validation procedure

### Preserve performance conditions

数値は単独で残さない。可能な限り以下とセットにする。

- Platform / GPU
- Resolution
- Quality preset
- Scene / content condition
- Pass / stage
- GPU / CPU time
- Memory / Bandwidth
- Before / After condition

Sourceに条件が書かれていない場合は「条件不明」とし、勝手に補完しない。

### Preserve failure modes

Sourceに存在する場合、次のようなFailureを独立したKnowledgeとして残す。

- Artifact
- Overflow / Precision issue
- Ghosting / Temporal instability
- Aliasing
- Divergence
- Cache / Bandwidth issue
- Register / Occupancy issue
- Authoring difficulty
- Maintenance cost
- Platform incompatibility
- Worst-case behavior

## Recommended sections

Sourceに応じて以下から必要なSectionを作る。固定テンプレートとして全部を埋める必要はない。

- 背景・問題設定
- Requirements / Constraints
- Architecture / Pipeline
- Data / Buffer / Resource設計
- Algorithm / Math
- 実装詳細
- 採用案に至るまで
- 性能・品質評価
- Failure Modes / 制約
- Production運用 / Scalability
- 再現・検証方法
- 用語・識別子
- 情報境界

詳細は `references/knowledge-note-v2.md` を参照する。

## Topic-specific depth

### Rendering / Graphics

Sourceに存在する範囲で特に以下を優先する。

- Render pipeline / Pass order
- Render target / Buffer / Texture format
- Shader / Compute stage
- Wave / Quad / Helper lane / Derivative
- Tile / Cluster / Visibility / Culling
- Temporal dependency
- Memory / Bandwidth / Occupancy
- Quality artifact
- Platform / Resolution / GPU条件

### Architecture / Tooling

- Component responsibility
- Data ownership
- Extension point
- Serialization / Schema
- Error handling
- Runtime / Build boundary
- Migration / Compatibility
- Operational failure

### AI / LLM

- Input context
- Prompt / Tool boundary
- Structured Output schema
- Agent responsibility
- Evaluation
- Human review
- Hallucination / Failure boundary
- Observability
- Cost / Latency
- Production operation

### Dataset / Pipeline

- Source format
- Conversion step
- Schema
- Validation
- Lossy / lossless boundary
- Versioning
- Scale / count / size
- Failure handling
- Reproducibility

## Evidence / source range

重要Factには、可能な範囲でSource範囲を保持する。

例:

```md
### Overflow-Min Depth trick（slide 72-79）
```

Source page / slide番号を取得できない場合は推測しない。

## Interpretation boundary

- Sourceから直接言える内容: 通常本文
- Sourceからの一般化: `解釈`
- Source不足を含む推定: `推測`
- Figureの再構築: `再構成`
- 外部Sourceによる補完: Source名と補完範囲を明記

Unity固有APIへの移植、URP/HDRP固有設計、特定Projectへの適用判断はMyResourceCenterで深掘りせず、必要ならUnity-Knowledge-Productsへ派生させる。

## Figure policy

- GitHub Markdown上で直接理解できることを優先する。
- まず「文章・表より図の方が速く正確に理解できるか」を判定する。Noなら装飾目的の図を増やさない。
- 英語ラベル中心の技術図、余白が大きいスライド図、複数要素の関係を説明する図は、原資料の内容を保持した日本語SVGへ再構成する。
- **再構成SVGを作る場合は `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。**
- 27 Diagram Typeから主題に合うTypeを選び、Diagram Model → Layout → SVG → Visual QAの順で作る。
- 日本語SVGは原則1600×900を基準とし、余白を抑え、`knowledge-figure-design/references/style-guide.md` のFigure Styleへ揃える。
- Architecture / Flow / Sequence / State / ER / Timeline / Chart等を同じ箱矢印図へ潰さない。
- 1枚1メッセージを基本とし、複雑ならOverview + Detailへ分割する。
- API名、Algorithm名、Shader/HLSL識別子、GPU用語等は英語を維持してよい。
- 原資料で確認できない数値、関係、性能差を図へ追加しない。
- 再構成図のcaptionには「原資料の技術内容を基に日本語で再構成」と明記する。
- Screenshot、visual comparison、写真等、原像保持が重要なfigureは無理にSVG化しない。
- `catalog/documents.json` の `images` はMarkdownで実際に表示する図、`sourceImages` は元図を指す。
- Markdownの画像参照とCatalogの `images` は一致させる。
- SVG採用前に `knowledge-figure-design/references/figure-review.md` を実施する。

## Anti-summary acceptance

次の状態ではV2としてpublishしない。

- `この資料で分かること` と数個の箇条書きで本文を代用している
- Architecture / Pipelineが1段落だけ
- Sourceにある性能値の大半が消えている
- 採用案だけが残り、失敗案や比較理由が消えている
- SourceにCode / Equation / Data structureがあるのに全削除している
- 長い講演を「概要 / メリット / まとめ」程度へ圧縮している
- Generic checklist、画像caption、metadataで文字数を稼いでいる

## Density guidance

文字数はquotaではない。ただし長いSourceが要約へ潰れる事故を検出する参考値として扱う。

- 〜20 pages/slides: 数千〜1万字程度になることが多い
- 20〜60 pages/slides: 8,000〜20,000字程度になることが多い
- 60+ pages/slides: 12,000〜30,000字以上になることもある

Sourceが短いなら短くてよい。Sourceが濃い場合は上限を設けて圧縮しない。

## Add to the end

### 情報境界

- `source_scope: full | partial`
- Speaker Notes取得可否
- 外部補完の有無
- 読めなかった範囲
- Sourceにないため断定できない点

### Knowledge Notes / 検証チェック

Sourceにある範囲で以下を再確認する。

- 採用理由
- 捨てた案
- 性能条件
- 制約
- Failure mode
- 再現方法

## Completion definition

V2の完成条件は「長いこと」ではない。

**Source Coverage Mapにある主要Topicが本文へ入り、技術判断・実装詳細・性能条件・失敗理由・制約をMarkdown単体で再利用できること。**
