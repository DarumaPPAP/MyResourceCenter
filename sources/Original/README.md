# Original Sources

このディレクトリはMyResourceCenterのDocument Original Sourceの**Canonical Source of Truth**です。

## Canonical Original Storage

PDF / PPTX / DOCX等のOriginal Sourceは、言語に関係なく `sources/Original/` で管理します。

- PDF: `sources/Original/PDF/`
- PPTX: `sources/Original/pptx/`
- Language unresolved: `sources/Original/unclassified.json`
- Storage contract: `catalog/original-storage.json`

Large binaryはGit LFSで管理して構いません。

```text
Git LFS object      = Original binary
Git blob LFS pointer = locator / metadata only
```

LFS pointerをOriginal本文として扱いません。

## Rules

- Original Sourceの保存先をJapanese / Englishで分けない。
- OriginalをMarkdown / HTML / Summaryへ変換したものをOriginalの代替Evidenceにしない。
- AIが登録資料を根拠に回答・分析・設計・実装・問題作成等を行う場合、`sources/Original/` の実体Original binaryを直接参照する。
- Tool / ConnectorがLFS objectを取得できない場合は `BLOCKED_ORIGINAL_UNREADABLE` とし、Canonical Storageを変更しない。
- Original本文を確認できないLanguageは `LANGUAGE_UNVERIFIED` とし、Filenameだけで推測分類しない。
- Portal HTML / Japanese Pointer / Generated Skill / Catalog SummaryはNavigation / Human PresentationでありOriginalの代替Evidenceではない。
- ユーザーが追加したOriginalをAIが勝手に削除・移動・改名・再圧縮・再エンコードしない。

Google Drive等の既存外部URL / IDはLegacy provenanceとして保持してもよいですが、Tool都合だけでCanonicalへ昇格させません。

## Human presentation routing

```text
GitHub Original
  ├─ Japanese source
  │    └─ Portal → Originalを直接開く
  │
  └─ English source
       ├─ Primary: Portal → Japanese Source-faithful HTML
       └─ Secondary: Portal → Originalを直接開く
```

Englishは日本語HTMLのQA / Deploy / read-backが完了するまで `DONE_JAPANESE_PRESENTATION` にしません。

## Canonical policy

- `.ai/skills/resource-center-governance/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/registered-source-grounding/SKILL.md`
