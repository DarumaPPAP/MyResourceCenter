---
name: knowledge-figure-design
description: Representation DecisionでVisual RequiredになったKnowledge Clusterを、Source Factを保持した日本語SVG技術図へ設計・生成・検証する。27種類のDiagram Typeを扱う。
---

# knowledge-figure-design

## Purpose

PDF / PPTX / Web資料からKnowledge Noteを作る際、**Representation Decisionですでに図・Chartが最適と判定されたKnowledge Cluster**を、GitHub Markdownで直接読める日本語SVGへ再構成する。

このSkillはFigure Candidateを適当に探すためのものでも、装飾として図を増やすためのものでもない。

## Responsibility boundary

### Upstream — `representation-decision`

次を決める責務を持つ。

- 何をProse / Table / Code / Original Figure / Diagram / Chartで表現するか
- Visual Requiredか
- Figureを作らない理由
- Figure数の最終結果

### This skill — `knowledge-figure-design`

次を決める。

- Visual Required ClusterのDiagram Type
- Diagram Model
- Information reduction
- Layout / connector routing
- Typography / visual hierarchy
- Source integrity
- SVG生成とVisual QA

**Figure枚数をこのSkillで先に決めてはいけない。**

## Source contract

- Source Factを最優先する。原資料にない数値・関係・性能差・因果を追加しない。
- Source Fact / 外部補完 / 解釈 / 再構成を混同しない。
- API、class、function、variable、Shader keyword、algorithm、GPU名など検索性が重要なidentifierは英語を維持する。
- Screenshot / 写真 / Visual comparisonそのものに意味がある場合は無理にSVG化しない。Upstreamで`original-figure`を選ぶ。
- 再構成図のcaptionは原則 `原資料の技術内容を基に日本語で再構成` とする。
- 元図はprovenance確認用として保持し、再構成SVGで置き換えて削除しない。

## Core philosophy

1. **最高品質の改善は削除であることが多い。** 各node / arrow / labelは意味を持つこと。
2. 1枚1メッセージ。1枚で全章を説明しない。
3. focal elementは原則1〜2個。すべてを強調しない。
4. Upstream Decisionに疑義があり、文章・表の方が明らかに良いと判明したら無理に生成せずRepresentation Decisionへ差し戻す。
5. 複雑すぎる図はOverview + Detailへ分割し、分割によりFigure数が変わる場合はRepresentation Decisionも更新する。
6. Diagram Typeの文法を混ぜない。dominant axisを1つ選ぶ。
7. **Diagram Typeはmetadataではなく構造で表現する。** markerだけ変更した旧layout流用は禁止。

## Output contract

- Primary format: standalone SVG。
- 基準Canvas: `1600 x 900`。意味上有利ならviewBox変更可。
- GitHub Markdown上の縮小表示で主題が読めること。
- 外部画像・外部JavaScriptへ依存しない。
- Fontはsystem fallbackを優先し、外部Web Font必須にしない。
- 黒基調のMyResourceCenter Figure Styleを使う。詳細は `references/style-guide.md`。
- SVG connector / z-order / spacingは `references/svg-grammar.md` に従う。

## Generation contract

```xml
<!-- knowledge-figure-design type: Architecture -->
<!-- knowledge-figure-design generation: full-redesign-v2 -->
```

- `type` は27種類の正式名のいずれかで、実layout grammarと一致させる。
- `generation: full-redesign-v2` は旧図のskin置換ではなくDiagram Modelから再構成したcontract version。
- 枠内text groupには `data-fit="text"` / `data-box` を付ける。
- canvas外へ出てはいけない主要frame / textには `data-bounds="strict"` を付ける。
- 通常本文は17px基準、fit後も原則13.5px未満にしない。
- `python tools/check_knowledge_figure_overflow.py --fix` → `python tools/check_knowledge_figure_overflow.py` を通し、issue 0まで完了扱いにしない。
- Overflow解消のために全体をtiny text化しない。wrap / layout / card size / information reductionを先に直す。

## Workflow

1. `representation.json`の対象Decisionを読む。
2. Decisionが`reconstructed-diagram` / `chart` / visualを含む`mixed`であることを確認する。
3. Evidence IDsとSource rangeからFigure Factを抽出する。
4. 27種類からDiagram Typeを1つ選ぶ。Upstream指定Typeが不適切ならDecisionを更新する。
5. Source FactをDiagram Modelへ変換する。いきなりSVGを書かない。
6. 不要node / duplicate conceptを削除し、主メッセージを1つ決める。
7. 対応Reference、`style-guide.md`、`svg-grammar.md`に従ってType固有構造で生成。
8. `figure-review.md` のSource / Type / Layout / Visual QAを実施。
9. Overflow / readability checkerを0件にする。
10. Markdownの説明直下へ相対Pathで配置。
11. `representation.json.artifact`と同期する。
12. Catalog正式登録時は`images`とも同期する。
13. `tools/validate_representation_decisions.py` / `tools/validate_library.py`を通す。

## Diagram Model

```yaml
type: architecture
message: "この図で読者に理解させる1文"
source_scope:
  pages: "12-18"
  section: "Runtime Pipeline"
evidence_ids:
  - E000123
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

Chart系は`series / values / units / conditions`、Timeline / Ganttはdate/time Sourceを明示する。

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
- Abstraction levels → Layer stack
- Containment / scope → Nested
- Parent-child → Tree
- Ownership / routing / Agent responsibility → Org chart
- Decision branching → Flowchart
- Time-ordered messages → Sequence
- State + transition + guard → State machine
- Roles + handoffs → Swimlane
- Sequential multi-actor workflow → Process
- Typed payload movement → Data flow
- Sources → core → consumers topology → DP integration
- Entities + fields + relations → ER / data model
- Multi-tier data quality/storage → Medallion
- Role/component permissions → DP security matrix
- Events on time axis → Timeline
- Task phases and duration → Gantt
- Reinforcing cycle → Loop / flywheel
- Two-axis positioning → Quadrant
- 3〜5 quantitative criteria comparison → Radar / Spider
- Set overlap → Venn
- Ranked hierarchy / drop-off → Pyramid / funnel
- Category values → Bar chart
- Trend over continuous axis → Line chart
- Distribution / correlation → Scatter plot

## Hard limits

- 9 nodeを超えたら分割をまず検討。専門図で必要な場合のみ超過可。
- accentは原則1〜2要素。
- 斜めconnectorは原則禁止。orthogonal routingを使う。
- connectorがnodeを貫通しない。
- arrow labelを線へ重ねない。
- 同じattach pointへ複数connectorを集中させない。
- Shadow / glow / rainbow palette / 意味のない巨大rounded boxを使わない。
- markerだけ付けた旧layout流用は禁止。
- overflow/readability checkerが1件以上ならpublishしない。

## Required review

`references/figure-review.md`を最後に実施する。Source integrity failureは見た目が良くても不合格。

## Attribution

Visual grammarと27-type taxonomyはMIT licensed `cathrynlavery/diagram-design` を参考にMyResourceCenter用途へ再設計している。詳細は `references/THIRD_PARTY_NOTICE.md`。
