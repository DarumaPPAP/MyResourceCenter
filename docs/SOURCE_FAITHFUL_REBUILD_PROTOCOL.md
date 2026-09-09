# English Source → Japanese Portal Presentation Protocol

## Architecture

```text
Google Drive English Original          ← Canonical
        ↓ direct analysis
sources/evidence/<DOC-ID>/             ← coverage / facts / QA
        ↓
Temporary Japanese content             ← repository外
        ├─ generated/figures/          ← reusable derived visuals
        └─ Portal Static HTML           ← Human presentation
```

RepositoryへOriginal binaryまたはDocument全文Markdownを保存しない。

## Retention contract

原則保持: title/context、section progression、body/bullets、definitions、examples、code/pseudocode、equations、numeric conditions、comparisons、failed alternatives、trade-offs、limitations、Relevant Notes、visual-only facts、conclusion。

全Source UnitをEvidence workspaceで accounted / unreadable / omitted-with-reason 等の状態へ割り当てる。

## English completion gates

`SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT → DONE_JAPANESE_PRESENTATION`

- SRC: Canonical Drive Original取得
- LANG: English確認
- MAP/TXT/VIS/NOTE: Evidence workspaceでcoverage
- REP: Presentation決定
- HTML: Static HTML生成
- QA: Source-vs-output / figure / link review
- DEPLOY: Portal deploy + read-back
- CAT: Registry同期

未完成は `PENDING_JAPANESE_PRESENTATION`、Deploy/read-back未完了は `PENDING_DEPLOY`。

Japanese OriginalはDefault再生成せずPortalからDrive Originalを直接開く。
