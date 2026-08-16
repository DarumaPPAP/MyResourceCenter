# Japanese Presentation Registry

このフォルダには日本語Originalの**Human閲覧Pointer / Presentation Record**を置きます。

元資料本体は置きません。Originalは常に `../Original/` が正本です。

## Purpose

日本語資料はそのまま読めるため、再生成コストをかけずPortalからOriginalを直接開けるようにする。

```text
sources/Original/<japanese-original>
        ↓
sources/Japanese/<record>
        ↓
Portal
        ↓
Originalを開く
```

## Record minimum

推奨:

```json
{
  "documentId": "DOC-...",
  "sourceLanguage": "ja",
  "originalPath": "sources/Original/example.pdf",
  "presentationMode": "original",
  "portalAction": "open-original"
}
```

## Do not place here

- PDF / PPTX等の元資料本体
- 再生成Markdown
- 再生成HTML
- 再構築Figure

## Completion

```text
SRC → CAT → PTR → DONE_ORIGINAL
```

AIがこの資料を根拠に作業するときはPointerの内容ではなく `originalPath` のOriginalを直接参照します。
