# Original Sources

MyResourceCenterへ登録する**元資料本体のCanonical folder**です。

## Rule

- PDF / PPTX / DOCX等のOriginal Sourceは言語に関係なくここへ置く。
- Japanese / Englishで元資料の保存先を分けない。
- ユーザーが直接commitしたOriginalをAIが勝手に移動・改名・再圧縮・再エンコードしない。
- AIが登録資料を根拠に回答・分析・設計・実装・問題作成等を行う場合、必ずここのOriginalを直接参照する。
- Portal HTML / Japanese Pointer / Generated Skill / Catalog SummaryはOriginalの代替Evidenceではない。

## Human presentation routing

```text
Original
  ├─ Japanese source
  │    └─ sources/Japanese/ pointer record
  │         └─ Portal → Originalを直接開く
  │
  └─ English source
       └─ Japanese HTML rebuild
            └─ MyResourceCenter-Portal/documents/English/<slug>/index.html
                 └─ sources/English/ deployment record
```

## Large files

GitHubの単一ファイル制約等でcommitできないOriginalだけは、Canonical external locationをCatalogに保持する。

外部保管の場合もAI grounding先はそのCanonical Originalであり、Derived Artifactではない。
