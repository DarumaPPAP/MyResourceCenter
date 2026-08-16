---
name: strengthen-markdown
description: PDF / PPTX / Web資料を、原資料の情報量・順序・具体例・数値・図表を可能な限り保持したSource-faithful Markdownへ変換し、その上に理解補助の解説・図を追加する。
---

# strengthen-markdown

## Purpose

このSkillの第一目的は**講演要約やKnowledge記事の新規執筆ではなく、原資料をMarkdownへ高忠実度で移植すること**である。

基本方針は:

**Source-faithful Markdown Conversion + Additive Explanation + Additive Visuals**

とする。

原資料の情報をAIが重要度で選別して減らし、別構成の解説記事へ置き換えてはいけない。

`KNOWLEDGE_ENHANCED_V2`は「要約済み」の意味ではない。**原資料の意味・具体例・説明段階を保持したうえで、Markdownとして読みやすく強化された資料**を意味する。

## Non-negotiable source preservation contract

Human MarkdownはEvidence WorkspaceのSummaryではない。

**原資料に存在する固有の意味情報は、原則としてHuman Markdown側にも残す。**

Importanceは「何を消してよいか」を決めるために使わない。
Importanceは以下だけに使う。

- どこを詳しく補足するか
- どこにFigureを追加するか
- どこをTable / Code / Diagramで読みやすくするか
- QAでどこを重点確認するか

### 必ず保持するもの

Sourceに存在する場合、原則として次をMarkdownへ残す。

- Chapter / Section / Slideの主要Heading
- 本文・Bullet・Sub-bullet
- 定義・用語説明
- Presenter / Project / Session context
- Architecture / Pipeline / Workflow
- Algorithmの段階説明
- Tutorial的な途中説明・初心者向け例
- Code / Pseudocode / API / Command
- Equation / Formula / Parameter
- Table / Comparison
- Performance / Memory / Quality数値と条件
- Failure / Rejected Alternative / Limitation / Caveat
- 実装理由・採用理由・Trade-off
- Production上の具体例・ケーススタディ
- Device / Tool / Middleware / Protocol / Featureの列挙
- Speaker Notesにしか無い固有情報
- Figure / Screenshot / Graph / Captionにしか無い固有情報
- 質疑・注釈・補足で技術的意味があるもの

「重要Knowledge Clusterに含まれない」という理由で削除してはいけない。

## Source order is the canonical spine

原則として**原資料の章・ページ・スライド順をMarkdownの背骨として維持する。**

読みやすさのために隣接Slideをまとめてもよいが、次を守る。

- 前後関係を逆転させない
- Problem → Explanation → Attempt → Resultの教育的な積み上げを潰さない
- 複数Slideの具体例を1行Summaryへ畳まない
- 同じHeadingの連続Slideを統合する場合も、各Slideの固有情報を残す
- 大規模なテーマ別再編成は、Source-faithful本体では行わない

AIによるテーマ再編・設計解釈は、必要なら**追加の理解補助Section**として行う。

## Three layers

### 1. Source-faithful Layer — 正本

原資料の内容を、Markdownとして読みやすく正規化した本体。

- Source順を基本維持
- Unique Factを保持
- 表はMarkdown Tableへ
- CodeはCode Blockへ
- Equationは可能な範囲で数式表現へ
- Visual情報はOriginal Figureまたは忠実な再構成へ

### 2. Explanation Layer — 追加

Source本文だけでは理解しづらい箇所へ、Sourceが支える範囲で説明を足す。

必ずSource本文を残した後に追加する。

表示例:

- `補足`
- `読み解き`
- `設計上の意味`
- `この比較から分かること`

Source FactとAI解釈を混ぜない。

### 3. Visual Layer — 追加

Original Figure / Reconstructed Diagram / Chartを使い理解を速くする。

**FigureはSource本文を削る理由にならない。**

## Allowed normalization

次は情報を失わない範囲でMarkdown向けに正規化してよい。

- 改行・段落・Bulletの修正
- OCR / Text Layer由来の不自然な改行修正
- 見出しLevelの整理
- 同一表現の表記揺れの最小限修正
- TableのMarkdown化
- CodeのFence化
- ページ番号の除去
- 同一Footer / Copyright / Event名の反復を1回へ整理
- 完全なBlank page / Decorative-only pageの省略
- 完全に同一内容を繰り返すAgenda / Title slideの重複整理

ただし、**固有情報が1つでもある場合は「重複」とみなさない。**

Presenter Bio、Project Context、Agenda、宣伝Slide等も、固有情報がある場合は原則残す。長大な広告だけ別Appendixへ移すことは可だが、勝手に消さない。

## Omission rule

Unique semantic contentの無断削除は禁止。

省略できるのは原則:

- page number only
- repeated footer only
- exact duplicate only
- blank / decorative-only
- extraction artifact only

それ以外を省略する場合、Evidence Workspaceに`omitted-with-reason`として明示する。

**Evidence側に残っているからHuman Markdownから消してよい、という考え方は禁止。**

## Coverage definition

`coverage_status: complete`の意味を次へ固定する。

> 全Source Unitを見た、ではなく、**全Source Unitを確認し、Unique semantic contentがHuman Markdown / Figure / Table / Codeのいずれかへ保持されたか、省略理由が明示された状態。**

単に`completedUnits: [1..N]`であるだけではCompleteにしない。

Source Unitごとに最低限:

- `preserved`
- `normalized`
- `visual-preserved`
- `merged-with-adjacent`
- `omitted-with-reason`
- `unreadable`

のいずれかを追跡できることが望ましい。

`unreadable`が固有情報を含み得る場合は`partial / blocked`。

## Evidence policy

EvidenceはSourceを圧縮するSummaryではなく、**Preservation Audit**として使う。

Critical / Importantだけでなく、Source-faithful変換ではSupporting / ReferenceのUnique FactもHuman Markdown側に残す。

Evidence Ledgerは:

- 重要Factの検証
- 数値・条件の照合
- Source rangeの追跡
- Omission理由
- Figure provenance

のために使う。

## Prose depth policy

本文はSourceより短くすることを目的にしない。

Sourceが段階的に説明している場合、その段階を残す。

例えば:

```text
概念紹介
→ 簡単な例
→ 問題発生
→ 解決方法A
→ 解決方法B
→ 比較
→ 採用理由
→ 実測
```

というSourceを、

```text
問題 / 採用案 / 結果
```

の3項目へ圧縮してはいけない。

Critical / ImportantにはSource-backedな追加説明をしてよいが、**追加説明は原資料内容の代替ではない。**

## Preserve lists and examples

Sourceに列挙がある場合、代表例だけへ減らさない。

例:

```text
Audio Codec Support
Random Parameter Control
Random Audio Playback
Blend Playback
Branch Playback
...
```

というFeature ListがSourceにあるなら、原則として全項目を残す。

同様に、Research Observation、Failure Case、Tool Setting、Platform List、Command List、Comparison項目も、固有情報を持つものは残す。

## Figures

`.ai/skills/representation-decision/SKILL.md`を使うが、Representation Decisionは**情報を残すかどうかを決めるものではなく、どう見せるかを決めるもの**とする。

### Mandatory figure-generation routing

`reconstructed-diagram` / `chart` / `supplemental visual` を生成する場合は、**必ず `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。**

簡易SVGをその場で手書きしてFigureとして採用することは禁止する。既存SVGを色・角丸・fontだけ変更して再利用することも禁止する。

Figure生成は必ず次の順序で行う。

```text
Source Fact / Evidence
→ Representation Decision
→ Diagram Model
→ knowledge-figure-design
→ Figure Review
→ Overflow / Readability Audit
→ Markdownへ統合
```

`knowledge-figure-design` が要求する以下を満たさないFigureはPublish不可。

- 実内容に一致するDiagram Typeを選択
- `knowledge-figure-design generation: full-redesign-v2`
- 原則 `1600×900` canvas
- framed textに `data-fit="text"` / `data-box`
- strict geometry / textに `data-bounds="strict"`
- SourceにないNode / Edge / Value / Causalityを追加しない
- Chartではunit / hardware / resolution / quality / scene等の測定条件を混同しない
- 通常本文の実表示を13.5px未満へ潰さない
- `.ai/skills/knowledge-figure-design/references/figure-review.md` を通す
- `python tools/check_knowledge_figure_overflow.py --fix`
- 続けて `python tools/check_knowledge_figure_overflow.py`
- **overflow/readability issues = 0** を確認

Checkerで問題が出た場合、tiny text化で逃げず、wrap / card size / layout / Diagram Type / Figure分割 / information reductionの順で修正する。

GitHub Markdown縮小表示でtitle / focal / main flowが読めない場合も不合格とする。

- Source Figureに固有情報がある → Original Figureまたは忠実な再構成で保持
- Source Figureが本文の重複で、視覚的価値も低い →省略可。ただしSource Factは本文に残す
- 新規Diagramが理解をかなり助ける →積極的に追加
- Figure追加による本文削減 →禁止

再構成Figureには原則:

`原資料の内容を基に日本語で再構成`

を明示する。

AIが複数Source Factを新しく1枚へ統合した場合は:

`理解補助のため再構成`

とし、原図そのものと誤認させない。

## Supplementary synthesis

Knowledge Cluster / Decision Trail / Production Lesson等の再整理は有用なので禁止しない。

ただしSource-faithful本体の後、または各Sectionの`補足`として**追加**する。

推奨:

```md
# 原資料に沿ったMarkdown本文
...

# 理解補助・設計解説
## Decision Trail
## Architectureの読み解き
## Productionで持ち帰れる点
```

Source本体をこの追加解説へ置き換えてはいけない。

## Interpretation boundary

- Source Fact: 通常本文
- Sourceを読みやすく言い換え: `再記述`
- Source複数箇所の統合: `再構成`
- AIによる意味づけ: `解釈`
- Source不足の推定: `推測`
- 外部情報: `外部補完`

`解釈 / 推測 / 外部補完`でSource内容を上書きしない。

## Anti-summary acceptance

次はPublish禁止。

- 原資料のページ数に対して、主要Topicだけを抜いたSummaryになっている
- Unique Bullet / Example / Feature List / Failure Caseが大量に消えている
- Evidenceにある情報がHuman Markdownへ出ていない
- Source順の教育的な説明段階が大きく圧縮されている
- Figureを作った代わりにSource本文を削っている
- `coverage_status: complete`なのにSource Unitごとの保持確認が無い
- Presenter / Project Contextを一律不要情報として削っている
- 数値だけ残し、そこへ至る比較・失敗・理由を消している
- 110 slideを10 Evidenceへ圧縮し、その10項目だけで本文を作るような構成
- 元資料を読まなくても同等以上の情報へアクセスできる、という水準に達していない
- reconstructed-diagram / chart / supplemental visualが`knowledge-figure-design`を通っていない
- Figure ReviewまたはOverflow / Readability Auditに未解決issueがある

## Completion

Complete条件:

- Source Unit全体を確認済み
- Unique semantic contentが保持されている
- Source順またはSource構造を追跡できる
- Table / Code / Equation / List / Examplesが必要範囲で保持されている
- Meaningful Visualが保持または再構成されている
- Omissionがある場合は理由を追跡可能
- Figureは本文へ追加されているだけで、本文削減の原因になっていない
- 追加解説とSource Factが区別されている
- Human Markdownだけで原資料の内容を十分に再利用できる
- 全reconstructed-diagram / chart / supplemental visualが`knowledge-figure-design`を通過済み
- Figure Review完了済み
- Overflow / Readability Audit = **0 issues**

**短くて賢いSummaryより、長くてもSourceに忠実で検索・再利用できるMarkdownを優先する。**
