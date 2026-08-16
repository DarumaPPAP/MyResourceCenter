# Japanese Sources

日本語で作成された原資料を、そのまま保持するためのフォルダです。

## Policy

- 日本語原資料は **Original SourceをHuman向け正本** とする。
- PDF / PPTX等を、AIが理由なくMarkdownへ再生成しない。
- PDFなどGitHub上で直接Previewできる形式は、Portal / Catalogから原資料を直接開く導線を優先する。
- 原資料のファイル名は、特別な理由がない限り変更しない。
- AIはユーザーが直接追加した原資料を勝手に移動・再圧縮・再エンコードしない。
- 検索性のためのCatalog metadata、短い説明、Tagは追加してよい。
- 日本語原資料のSource-faithful Markdown再構築は、ユーザーが明示的に依頼した場合のみ行う。

## Completion model

通常の日本語資料は次で完了とする。

```text
Original Source
  ↓
SRC — source identity / readability / file integrity
  ↓
CAT — Catalog / Portal metadata / direct source link
  ↓
DONE_ORIGINAL
```

`MAP / TXT / VIS / NOTE / REP / QA` の再構築Gateは通常要求しない。

## Generated notes

日本語原資料から明示的に派生Noteを作る場合も、Original Sourceの代替や正本にはしない。派生成果物は `sources/markdown/` に置き、Originalとの関係をCatalogで追跡する。
