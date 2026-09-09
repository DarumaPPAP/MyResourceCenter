# Legacy Original Mirror

このディレクトリは、過去にGitHubへ直接登録したOriginal Sourceの**Legacy mirror**です。

## Canonical Original Storage

MyResourceCenterのPDF / PPTX / DOCX等のOriginal Sourceは、ファイルサイズ・言語に関係なくGoogle Drive `/Sources` をCanonical Source of Truthとして管理します。

- Root: Google Drive `/Sources`
- PDF: Google Drive `/Sources/pdf`
- PPTX: Google Drive `/Sources/pptx`
- Intake: Google Drive `/Sources/未登録`
- Canonical identity: Drive file ID + Original filename
- Storage contract: `catalog/original-storage.json`

GitHub上のこのディレクトリに同名ファイルが存在していても、一次Evidenceとしての正本はCatalogから解決したCanonical Google Drive Originalです。

## Rules

- `sources/Original/` をCanonicalへ昇格しない。
- Originalの保存先をファイルサイズやJapanese / Englishで分けない。
- Markdown / HTML / Summary / Generated SkillをOriginal代替Evidenceにしない。
- AIが登録資料を根拠に作業するときはCanonical Drive Originalを直接参照する。
- Original取得不能時は `BLOCKED_ORIGINAL_UNREADABLE` とし、Legacy mirrorで完了扱いにしない。
- Original本文を確認できないLanguageは `LANGUAGE_UNVERIFIED`。
- このLegacy mirrorの削除・整理は、Drive側の存在・Catalog対応を確認した別Migrationで実施する。

## Human presentation routing

```text
Google Drive Original
  ├─ Japanese source
  │    └─ Portal → Drive Originalを直接開く
  └─ English source
       ├─ Primary: Portal → Japanese Source-faithful HTML
       └─ Secondary: Portal → Drive Originalを直接開く
```

## Canonical policy

- `.ai/skills/resource-center-governance/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/registered-source-grounding/SKILL.md`
