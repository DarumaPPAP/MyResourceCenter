# register-document

## Purpose
PDF/PPTX等の資料を、原本を保持しながら検索可能な日本語Markdownへ変換してMyResourceCenterへpublishする。

## Intake
最初にGoogle Drive `KnowledgeLibrary/Sources/未登録` を検索する。対象資料が無ければ処理を開始しない。

## Procedure
1. `未登録` から対象ファイルを取得する。
2. 拡張子/MIMEを判定する。PDFは`Sources/pdf`、PPT/PPTXは`Sources/pptx`を原本保管先とする。
3. 既存 `catalog/originals.json` / `catalog/documents.json` で重複確認する。
4. 全ページ/全スライドを読み、本文・Speaker Notes・表・コードを保持してMarkdown化する。
5. 英語資料は日本語へ翻訳する。ただしAPI、class、function、variable、Shader keyword、algorithm名等、翻訳すると検索性が下がるidentifierは英語のまま残す。
6. `strengthen-markdown` Skillを適用する。
7. 理解に重要なPipeline図、比較図、性能表、構造図だけを画像抽出し `sources/markdown/images/` へ保存する。
8. Markdownの該当説明直下へ相対パスで画像を埋め込む。再構成図の場合は「原資料の記載内容・数値を基に再構成」と明示する。
9. 完成Markdownを `sources/markdown/` へpublishし `catalog/documents.json` / `catalog/originals.json` / `documents.html` を更新する。
10. 原本をDriveの規格別フォルダへ移動し、`未登録`から取り除く。

## Acceptance
- Markdownが日本語で読める
- 重要なtechnical identifierが保持される
- 画像リンク切れ0
- 原本名とSource formatが追跡可能
- Source Factと再構成/解釈が区別される
