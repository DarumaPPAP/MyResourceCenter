---
name: knowledge-figure-design
description: MyResourceCenterのKnowledge Note向けに、Source Factを保持した日本語SVG技術図を設計・生成・検証する。27種類のDiagram Typeを扱う。
---

# knowledge-figure-design

## Purpose
PDF / PPTX / Web資料からKnowledge Noteを作る際、文章だけでは理解しにくい構造・流れ・比較・時系列・性能値を、GitHub Markdownで直接読める日本語SVGへ再構成する。

このSkillは図を「装飾」として増やすためのものではない。**読者が文章より速く正確に理解できる場合だけ図を作る。**

## Source contract
- Source Factを最優先する。原資料にない数値・関係・性能差・因果を追加しない。
- Source Fact / 外部補完 / 解釈 / 再構成を混同しない。
- API、class、function、variable、Shader keyword、algorithm、GPU名など検索性が重要なidentifierは英語を維持する。
- Screenshot / 写真 / Visual comparisonそのものに意味がある場合は無理にSVG化しない。
- 再構成図のcaptionは原則 `原資料の技術内容を基に日本語で再構成` とする。
- 元図はprovenance確認用として保持し、再構成SVGで置き換えて削除しない。

## Core philosophy
1. **最高品質の改善は削除であることが多い。** 各node / arrow / labelは意味を持つこと。
2. 1枚1メッセージ。1枚で全章を説明しない。
3. focal elementは原則1〜2個。すべてを強調しない。
4. 文章・表の方が速く理解できるなら図を作らない。
5. 複雑すぎる図はOverview + Detailへ分割する。
6. Diagram Typeの文法を混ぜない。dominant axisを1つ選ぶ。

## Output contract
- Primary format: standalone SVG。
- 基準Canvas: `1600 x 900`。内容に応じてviewBoxは変更可能だが16:9を優先する。
- GitHub Markdown上の縮小表示で主題が読めること。
- 外部画像・外部JavaScriptへ依存しない。
- Fontはsystem fallbackを優先し、外部Web Font必須にしない。
- 黒基調のMyResourceCenter Figure Styleを使う。詳細は `references/style-guide.md`。
- SVG connector / z-order / spacingは `references/svg-grammar.md` に従う。

## Workflow
1. Sourceの該当章・図・表・数値からFigure Factを抽出する。
2. `Would a visual teach this faster than prose/table?` を判定する。Noなら図を作らない。
3. 下記27種類からDiagram Typeを1つ選ぶ。
4. Source FactをDiagram Modelへ変換する。いきなりSVGを書かない。
5. 不要node / duplicate conceptを削除し、主メッセージを1つ決める。
6. 対応するReferenceを読む。
7. `style-guide.md` と `svg-grammar.md` に従ってSVGを生成する。
8. `figure-review.md` のVisual QAを実施する。
9. Markdownへ相対Pathで配置し、Catalog `images` と同期する。

## Diagram Model
生成前に最低限この中間表現を作る。

```yaml
type: architecture
message: "この図で読者に理解させる1文"
source_scope:
  pages: "12-18"
  section: "Runtime Pipeline"
nodes:
  - id: input
    label: "入力"
    role: input
  - id: core
    label: "Core Pass"
    role: focal
edges:
  - from: input
    to: core
    label: "Upload"
    kind: primary
facts:
  - "Sourceで確認した事実"
constraints:
  - "図へ追加してはいけない未確認事項"
```

Chart系は`series / values / units / conditions`を明示する。Timeline / Ganttはdate/timeのSourceを明示する。

## 27 Diagram Types

### System / structure — `references/types-system.md`
1. Architecture
2. IT current-state
3. High-Level
4. Layer stack
5. Nested
6. Tree
7. Org chart

### Flow / behavior — `references/types-flow.md`
8. Flowchart
9. Sequence
10. State machine
11. Swimlane
12. Process
13. Data flow
14. DP integration

### Data / policy — `references/types-data.md`
15. ER / data model
16. Medallion
17. DP security matrix

### Time / cycle — `references/types-time.md`
18. Timeline
19. Gantt
20. Loop / flywheel

### Compare / hierarchy — `references/types-compare.md`
21. Quadrant
22. Radar / Spider
23. Venn
24. Pyramid / funnel

### Quantitative chart — `references/types-chart.md`
25. Bar chart
26. Line chart
27. Scatter plot

## Type selection rules
- Components + connections → Architecture
- Legacy landscape / modernization before-state → IT current-state
- End-to-end stack → High-Level
- Abstraction levels → Layers
- Containment / scope → Nested
- Parent-child → Tree
- Ownership / routing / Agent responsibility → Org chart
- Decision branching → Flowchart
- Time-ordered messages → Sequence
- State + transition + guard → State machine
- Roles + handoffs → Swimlane
- Sequential multi-actor workflow → Process
- Typed payload movement across roles → Data flow
- Sources → core → consumers topology → DP integration
- Entities + fields + relations → ER
- Multi-tier data quality/storage → Medallion
- Role/component permissions → DP security matrix
- Events on time axis → Timeline
- Task phases and duration → Gantt
- Reinforcing cycle → Loop
- Two-axis positioning → Quadrant
- 3〜5 quantitative criteria comparison → Radar
- Set overlap → Venn
- Ranked hierarchy / drop-off → Pyramid
- Category values → Bar
- Trend over continuous axis → Line
- Distribution / correlation → Scatter

## Hard limits
- 9 nodeを超えたら分割をまず検討する。専門図で必要な場合のみ超過可。
- accentは原則1〜2要素。
- 斜めconnectorは原則禁止。orthogonal routingを使う。
- connectorがnodeを貫通しない。
- arrow labelを線へ重ねない。
- 同じattach pointへ複数connectorを集中させない。
- Shadow / glow / rainbow palette / 意味のない巨大rounded boxを使わない。

## Required review
`references/figure-review.md`を必ず最後に実施する。Source integrity failureは見た目が良くても不合格。

## Attribution
Visual grammarと27-type taxonomyはMIT licensed `cathrynlavery/diagram-design` を参考にMyResourceCenter用途へ再設計している。詳細は `references/THIRD_PARTY_NOTICE.md`。
