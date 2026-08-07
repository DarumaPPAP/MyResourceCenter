# Catalog

AIがMyResourceCenterを探索するための機械可読Indexです。

- `resources.json`: Source Registry shard manifest。`resources-*.json`に81件を分割。Unity固有のAI解釈は含めない。
- `websites.json`: Website registry shard manifest。`websites-*.json`に63件を分割。
- `documents.json`: 変換済みMarkdownと画像数・タグ。
- `originals.json`: Google Drive上のPDF/PPTX原本。
- `meta.json`: 件数。

検索は `websites/documents -> 個別Markdown` の順で行い、全Markdownを毎回Contextへ投入しないこと。Shard manifestを読んで対象範囲だけロードする。
