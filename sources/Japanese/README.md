# Japanese Presentation Registry

このフォルダには日本語Originalの**Human閲覧Pointer / Presentation Record**を置きます。元資料本体は `../Original/` が正本です。

## Current index

- Registry: `index.json`
- Classified: **57 documents**
  - PDF: 52
  - PPTX: 5
- Storage: Git LFS

日本語資料は再生成せず、PortalからOriginalを直接開きます。

```text
sources/Original/PDF|pptx/<japanese-original>
        ↓
sources/Japanese/index.json
        ↓
Portal
        ↓
Originalを開く
```

## Completion

```text
SRC → CAT → PTR → DONE_ORIGINAL
```

AIが登録資料を根拠に作業するときはRegistryやPortalではなくOriginalを直接参照します。

ファイル名だけでは主言語を断定できない資料は `sources/Original/unclassified.json` に残し、Original本文を確認できる時点で再分類します。
