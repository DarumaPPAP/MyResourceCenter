# register-document

## Purpose
PDF/PPTX等の資料を、原本を保持しながら検索可能な日本語Markdownへ変換してMyResourceCenterへpublishする。

**このSkillの成果物は「講演要約」ではなく、原資料を後から読み返さなくても主要な技術判断・手順・数値・失敗案を追えるKnowledge Noteであること。**

## Intake
最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Source coverage policy
- 原則として全ページ / 全スライド / Speaker Notes / 表 / Codeを確認する。
- 原資料のAgenda・主要章・設計判断・比較・性能値・失敗案・制約をMarkdown側でも保持する。
- 「3枚の図を作る」「3つの要点にまとめる」等の固定数を、本文を圧縮する理由にしてはいけない。
- 40ページ以上の講演資料を数段落のOverviewだけへ縮約してpublishしてはいけない。
- 章を統合してもよいが、Sourceの主要Topicを欠落させない。特に「問題 → 試行 → 採用案 → 結果 → 制約」の流れを優先して残す。
- SourceにCode / 数式 / Data structure / Tool setting / Performance値がある場合、Knowledgeとして有用なものは本文へ保持する。
- Screenshot / Visual comparison自体に意味がある場合、無理に文章だけへ潰さず、図または具体的な比較説明を残す。

## Source acquisition limitation
- Connectorのsize limit、text layer欠損等で原本全体を読めない場合、**読めたふりをして補完してはいけない**。
- Raw file / page image / alternate representationで取得できるか先に試す。
- それでも取得不能ならDrive原本を正本として保持し、公式Session page・公式Article・信頼できる公開講演Reportで確認できる範囲だけを補完する。
- 外部補完した内容はMarkdown冒頭で`情報境界`または`Extraction limitation`として明記する。
- Source Factと、外部補完・一般化・Project適用案を同じ文体で混ぜない。

## Procedure
1. `未登録` から対象ファイルを取得する。
2. 拡張子/MIMEを判定する。PDFは`Sources/pdf`、PPT/PPTXは`Sources/pptx`を原本保管先とする。
3. 既存 `catalog/originals.json` / `catalog/documents.json` で重複確認する。
4. 全ページ/全スライドを読み、本文・Speaker Notes・表・コードを保持してMarkdown化する。
5. SourceのAgenda / headingを抽出し、Markdown化後に各主要章がcoverageされているか対応表として確認する。
6. 英語資料は日本語へ翻訳する。ただしAPI、class、function、variable、Shader keyword、algorithm名等、翻訳すると検索性が下がるidentifierは英語のまま残す。
7. `strengthen-markdown` Skillを適用する。
8. 理解に重要なPipeline図、比較図、性能表、構造図を選定する。図数は固定しない。まず文章・表より図が有効か判定する。
9. 再構成図が必要な場合は `knowledge-figure-design` Skillを適用する。27 Diagram Typeから適切なTypeを選び、Source Fact → Diagram Model → SVG → Figure Reviewの順で生成し `sources/markdown/images/` へ保存する。
10. Screenshot / 写真 / Visual comparison等、原像保持が重要なfigureは無理にSVG化しない。英語Label中心・余白過多など再構成価値が高い図だけ日本語SVGへ変換する。
11. Markdownの該当説明直下へ相対Pathで画像を埋め込む。再構成図は「原資料の技術内容を基に日本語で再構成」、外部補完図はそのSource境界を明記する。
12. 完成Markdownを `sources/markdown/` へpublishし `catalog/documents.json` / `catalog/originals.json` / Resource Catalogを更新する。
13. Human Portal更新が必要な場合は、公開可能なDocument metadataだけを `MyResourceCenter-Portal` へ同期する。Markdown本文・図版・原資料・private metadataをPortalへ複製しない。
14. `tools/validate_library.py`を実行し、画像参照・Catalog整合だけでなくKnowledge Noteの最低CoverageとKnowledge Figure Skill構成を確認する。
15. 原本をDriveの規格別フォルダへ移動し、`未登録`から取り除くのはGitHub側ValidationとMergeが完了した後に行う。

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
- 問題設定だけでなく、採用案へ至る理由と、可能なら捨てた案 / 課題を残す。
- Tool資料ではFlow、設定項目、Input / Output、運用方法を残す。
- Architecture資料ではComponent / Data flow / Responsibility / Trade-offを残す。
- Rendering資料ではPipeline、Buffer / Data、Quality / Performance条件、Failure modeを残す。
- AI資料ではInput context、Structured Output、Evaluation、Human review、Operationを残す。
- Game Design資料ではConcept → Design Pillar → Concrete Rule → Iteration / Validationの流れを残す。
- 「要約すれば同じ意味」という理由で具体的な数値・事例・失敗理由を削除しない。

## Public boundary
- `MyResourceCenter` がMarkdown本文・図版・原資料追跡情報の正本。
- `MyResourceCenter-Portal` はHuman向けUIとpublic-safe metadataのみを保持する。
- MyResourceCenterへ `index.html` / `documents.html` / `websites.html` / Portal assetsを生成しない。

## Acceptance
- Markdownが日本語で読める。
- Sourceの主要章・主要判断が追える十分な情報密度を持つ。
- 重要なtechnical identifierが保持される。
- 画像リンク切れ0。
- 原本名とSource formatが追跡可能。
- Source Factと再構成 / 解釈 / 外部補完が区別される。
- 大容量等でSource全体を取得できなかった場合、その制約が明示される。
- 図数やSection数を固定ノルマとして扱わず、Source coverageを優先している。
- Portal同期対象にprivate-only情報が含まれていない。
