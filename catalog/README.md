# Catalog

AIがMyResourceCenterを探索するための機械可読Indexです。

- `resources.json`: Source Registry。Unity固有のAI解釈は含めない。
- `websites.json`: 外部URLのみ。
- `documents.json`: 変換済みMarkdownと画像数・タグ。
- `originals.json`: Google Drive上のPDF/PPTX原本。
- `meta.json`: 件数。

検索は `websites/documents -> 個別Markdown` の順で行い、全Markdownを毎回Contextへ投入しないこと。
