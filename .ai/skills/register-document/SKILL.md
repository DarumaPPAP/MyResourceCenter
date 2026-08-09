# register-document

## Purpose
PDF/PPTX等の資料を、原本を保持しながら検索可能な日本語Markdownへ変換してMyResourceCenterへpublishする。

**このSkillの成果物は講演要約ではない。原資料を後から読み返さなくても、主要な技術判断・手順・数値・Data構造・失敗案・制約を追えるKnowledge Noteを作る。**

新規登録は原則 `KNOWLEDGE_ENHANCED_V2` を使用し、詳細規格は `.ai/skills/strengthen-markdown/references/knowledge-note-v2.md` に従う。

## Intake
最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Source coverage policy

- 原則として全ページ / 全スライド / Speaker Notes / 表 / Code / Captionを確認する。
- SourceのAgenda・主要章・設計判断・比較・性能値・失敗案・制約をMarkdown側でも保持する。
- 「3枚の図を作る」「3つの要点にまとめる」等の固定数を本文圧縮の理由にしてはいけない。
- 40ページ以上の講演資料を数段落のOverviewだけへ縮約してpublishしてはいけない。
- 章を統合してもよいが、Sourceの主要Topicを欠落させない。
- 特に `Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → Constraint` のdecision trailを優先して残す。
- SourceにCode / 数式 / Data structure / Buffer format / Tool setting / Performance値がある場合、Knowledgeとして有用なものは本文へ保持する。
- Screenshot / Visual comparison自体に意味がある場合、無理に文章だけへ潰さず、図または具体的な比較説明を残す。
- Source page / slide番号を取得できる場合、重要FactやSectionへsource rangeを残す。

## Anti-summary rule

以下の変換は禁止。

- 1 slide / 1 pageを1行へ機械的に要約し、詳細を落とす
- 全Sourceを3〜5個の要点へ先に圧縮してからMarkdownを書く
- Problem / Solution / Resultだけを残し、中間の設計判断を消す
- 実装資料からCode / Equation / Buffer / Format / Pass順を削る
- 性能表から最良値だけを抜き、GPU / Resolution / Scene条件を削る
- 採用案のみを残し、比較・失敗案・弱点を消す
- Genericな一般論で文字数を増やし、Source coverage不足を隠す

## Source acquisition limitation

- Connectorのsize limit、text layer欠損等で原本全体を読めない場合、**読めたふりをして補完してはいけない**。
- Raw file / page image / alternate representationで取得できるか先に試す。
- それでも取得不能ならDrive原本を正本として保持し、公式Session page・公式Article・信頼できる公開講演Reportで確認できる範囲だけを補完する。
- 外部補完した内容はMarkdown冒頭または末尾の`情報境界`で明記する。
- Source Factと、外部補完・一般化・Project適用案を同じ文体で混ぜない。
- `source_scope: partial` / `coverage_status: partial` を設定し、完全版として扱わない。

## Procedure

1. `未登録` から対象ファイルを取得する。
2. 拡張子/MIMEを判定する。PDFは`Sources/pdf`、PPT/PPTXは`Sources/pptx`を原本保管先とする。
3. 既存 `catalog/originals.json` / `catalog/documents.json` で重複確認する。
4. 全ページ / 全スライド / Speaker Notes / 表 / Code / Captionを確認する。
5. SourceのAgenda / heading / major topicを抽出し、**Source Coverage Map**を作る。
6. Coverage Mapの各Topicについて `Claim / Important numbers / Code or equation / Decision / Failure / Target Section` を記録する。
7. Source Coverage Mapができるまで本文の要約を書き始めない。
8. 英語資料は日本語へ翻訳する。ただしAPI、class、function、variable、Shader keyword、algorithm名等、翻訳すると検索性が下がるidentifierは英語のまま残す。
9. `strengthen-markdown` Skillを適用し、Knowledge Note V2へ構造化する。
10. Sourceに応じ、Architecture / Pipeline / Data / Buffer / Algorithm / Implementation / Alternatives / Performance / Failure / Constraints / Reproductionを深掘りする。
11. 重要なPipeline図、比較図、性能表、構造図を選定する。図数は固定しない。まず文章・表より図が有効か判定する。
12. 再構成図が必要な場合は `knowledge-figure-design` Skillを適用する。27 Diagram Typeから適切なTypeを選び、Source Fact → Diagram Model → SVG → Figure Reviewの順で生成し `sources/markdown/images/` へ保存する。
13. Screenshot / 写真 / Visual comparison等、原像保持が重要なfigureは無理にSVG化しない。英語Label中心・余白過多など再構成価値が高い図だけ日本語SVGへ変換する。
14. Markdownの該当説明直下へ相対Pathで画像を埋め込む。再構成図は「原資料の技術内容を基に日本語で再構成」、外部補完図はそのSource境界を明記する。
15. **Coverage review**を行い、Source Coverage Mapの主要Topicが本文Sectionへ反映されているか確認する。
16. **Decision review**を行い、採用理由・捨てた案・性能条件・Failure / ConstraintがSourceにあるのに欠落していないか確認する。
17. **Implementation review**を行い、SourceにあるCode / Equation / Buffer / Format / Pass / Data flowを過度に要約していないか確認する。
18. 完成Markdownを `sources/markdown/` へpublishし `catalog/documents.json` / `catalog/originals.json` / Resource Catalogを更新する。
19. Human Portal更新が必要な場合は、公開可能なDocument metadataだけを `MyResourceCenter-Portal` へ同期する。Markdown本文・図版・原資料・private metadataをPortalへ複製しない。
20. `tools/validate_library.py`を実行し、画像参照・Catalog整合・Knowledge Note depth・Knowledge Figure Skill構成を確認する。
21. `tools/audit_knowledge_depth.py`を実行し、V1/V2状態と不足Sectionを確認する。
22. 原本をDriveの規格別フォルダへ移動し、`未登録`から取り除くのはGitHub側ValidationとMergeが完了した後に行う。

## Source Coverage Map

内部作業では最低限以下を持つ。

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

Source Coverage Mapは「各slideを1行要約する表」ではない。**Knowledge化で落としてはいけないFactを先に捕捉するための作業表**として使う。

## Content depth profiles

### Rendering / Graphics

Sourceに存在する場合は以下を探索・保持する。

- Pipeline / Pass ordering
- Render target / Buffer / Texture format
- Coordinate / Depth convention
- Culling / Visibility / LOD
- Shader stage / Quad / Wave / Derivative
- Compute dispatch / Atomic / Barrier
- Temporal history / Reprojection / Jitter
- Memory / Bandwidth / Occupancy / Register pressure
- Quality artifact / Failure mode
- Platform / Resolution / GPU条件

### Tool / Architecture

- Component / Responsibility
- Data ownership
- Input / Output
- State transition
- Extension point
- Serialization / Schema
- Error handling
- Runtime / Build boundary
- Migration / Compatibility
- Operational failure

### AI / LLM

- Input context
- Prompt / Tool boundary
- Structured Output
- Agent responsibility
- Evaluation
- Human review
- Failure / hallucination boundary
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
- Scale / count / file size
- Failure handling
- Reproducibility

## Figure acceptance

- 図は装飾ではなく、本文理解を短縮する目的を持つ。
- 1枚1メッセージを基本とし、複雑ならOverview + Detailへ分割する。
- Sourceにないnode / edge / 数値 / ranking / causalityを追加しない。
- Diagram Type固有のvisual grammarを使い、すべてを同じ箱矢印図へ潰さない。
- GitHub Markdownの縮小表示でtitle / focal / main flowが判別できる。
- connector貫通・線重複・label衝突を残さない。
- `knowledge-figure-design/references/figure-review.md` を通過する。

## Content depth acceptance

完成Markdownは少なくとも次を満たす。

- `この資料で分かること`だけで終わらず、Sourceの主要章を本文Sectionとして展開している。
- `原資料カバレッジ`で主要TopicとKnowledge Note Sectionの対応が確認できる。
- Problemだけでなく、採用案へ至る理由と、可能なら捨てた案 / 課題を残す。
- Sourceに存在する実装詳細を、抽象的な説明だけへ潰していない。
- Tool資料ではFlow、設定項目、Input / Output、運用方法を残す。
- Architecture資料ではComponent / Data flow / Responsibility / Trade-offを残す。
- Rendering資料ではPipeline、Buffer / Data、Quality / Performance条件、Failure modeを残す。
- AI資料ではInput context、Structured Output、Evaluation、Human review、Operationを残す。
- Game Design資料ではConcept → Design Pillar → Concrete Rule → Iteration / Validationの流れを残す。
- 「要約すれば同じ意味」という理由で具体的な数値・事例・失敗理由を削除しない。
- `情報境界`でSource coverageと外部補完有無が分かる。

## Public boundary

- `MyResourceCenter` がMarkdown本文・図版・原資料追跡情報の正本。
- `MyResourceCenter-Portal` はHuman向けUIとpublic-safe metadataのみを保持する。
- MyResourceCenterへ `index.html` / `documents.html` / `websites.html` / Portal assetsを生成しない。

## Acceptance

- Markdownが日本語で読める。
- Sourceの主要章・主要判断が追える十分な情報密度を持つ。
- V2 documentはSource Coverage Mapを基にSource coverageを確認済みである。
- 重要なtechnical identifierが保持される。
- 画像リンク切れ0。
- 原本名とSource formatが追跡可能。
- Source Factと再構成 / 解釈 / 外部補完が区別される。
- 大容量等でSource全体を取得できなかった場合、その制約が明示される。
- 図数やSection数を固定ノルマとして扱わず、Source coverageを優先している。
- Genericな一般論やChecklistで情報量を水増ししていない。
- Portal同期対象にprivate-only情報が含まれていない。
