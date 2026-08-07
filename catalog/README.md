# Catalog

AIがMyResourceCenterを探索するための機械可読Indexです。

- `resources.json`: Source Registry shard manifest。`resources-*.json`に81件を分割。Unity固有のAI解釈は含めない。
- `websites.json`: Website registry shard manifest。`websites-*.json`に63件を分割。
- `documents.json`: 変換済みMarkdown、表示用図版、元図、タグなどのdocument metadata。
- `originals.json`: Google Drive上のPDF/PPTX原本。
- `meta.json`: Resource / Website / Document / Figure件数。

## Figure metadata

`documents.json`では図版を次のように区別します。

- `images`: Markdownで実際に表示する図版。日本語再構成SVGを作成した場合はこちらを指す。
- `imageCount`: `images`の件数。
- `localizedImageCount`: `images`のうち`*_ja.svg`である日本語再構成図の件数。
- `sourceImages`: 比較・出典確認用に保持する元WebP/PNG/既存再構成図。
- `sourceImageCount`: `sourceImages`の件数。

`meta.json`ではunique path単位で次を集計します。

- `imageCount`: 現在Markdownで表示しているunique figure数。
- `localizedImageCount`: 日本語再構成SVGのunique数。
- `sourceImageCount`: 元図のunique数。
- `imageAssetCount`: 表示用図版と元図を合わせたunique image asset数。

Markdownの画像参照と`documents.json.images`は一致させ、Validationで不一致・欠損を検出します。

検索は `websites/documents -> 個別Markdown` の順で行い、全Markdownを毎回Contextへ投入しないこと。Shard manifestを読んで対象範囲だけロードする。
