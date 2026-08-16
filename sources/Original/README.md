# Original Sources

このディレクトリは、過去にGitへ直接登録したOriginal Sourceの**Legacy mirror**です。

## Canonical Original Storage

MyResourceCenterのPDF / PPTX / DOCX等のOriginal Sourceは、ファイルサイズに関係なくGoogle Driveの同一Storageへ保存します。

- Root: `Google Drive / Sources`
- PDF: `Google Drive / Sources / pdf`
- PPTX: `Google Drive / Sources / pptx`
- Intake: `Google Drive / Sources / 未登録`
- Canonical identity: Google Drive file ID + Original filename
- Catalog routing: `catalog/original-storage.json`

GitHub上のこのディレクトリに同名ファイルが存在していても、**一次Evidenceとしての正本はCatalogに登録されたGoogle Drive Original**です。

## Rule

- Original Sourceの保存先をファイルサイズで分岐しない。
- Japanese / EnglishでOriginalの保存先を分けない。
- OriginalをMarkdown / HTML / Summaryへ変換したものをOriginalの代替Evidenceにしない。
- AIが登録資料を根拠に回答・分析・設計・実装・問題作成等を行う場合、CatalogからGoogle Drive Originalを解決して直接参照する。
- Portal HTML / Japanese Pointer / Generated Skill / Catalog SummaryはNavigation / Human Presentationであり、Originalの代替Evidenceではない。
- Originalが取得不能な場合は、取得済みと主張せず明示的に失敗として扱う。

## Human presentation routing

```text
Google Drive Original
  ├─ Japanese source
  │    └─ Portal → Drive Originalを直接開く
  │
  └─ English source
       ├─ Portal → Japanese Source-faithful HTML
       └─ Portal → Drive Originalを直接開く
```

## Legacy files

このディレクトリに既存のPDF等が残っている場合、移行完了確認前にAIが勝手に削除・改名・再圧縮・再エンコードしてはいけません。

新規OriginalのCanonical登録先はGoogle Driveです。
