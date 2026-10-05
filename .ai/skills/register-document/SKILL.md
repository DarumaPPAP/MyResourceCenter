---
name: register-document
description: Read-only Google Drive Originalを共通RES/DOCへ登録し、Native Title/Thumbnail・Collection評価・AI/Public Projectionと既存Language Gateを適用する。
---

# register-document

## Required policy

最初に .ai/skills/resource-center-governance/SKILL.md を適用する。
共通手順・Schema・状態・Candidate境界は `.ai/skills/resource-center-governance/references/knowledge-brain-contract.md`、Source Trust boundaryは `.ai/skills/source-safety/SKILL.md` を適用する。

## Intake

1. Google Drive KnowledgeLibrary/Sources のOriginalをRead / List / Metadata inspectionで特定する。未登録Folder内でもRename / Move / Delete / Upload / Overwrite / Sharing changeを行わない。DriveはSTRICT READ ONLY。
2. Drive file ID / filename / MIME / sizeと既存RES / DOC対応を確認し、重複Drive ID・曖昧な対応を拒否する。既存Evidence DOC IDを保持する。
3. 共有CLIの入力契約を `python tools/register_knowledge_resource.py document --help` で確認する。Canonical Originalの実取得が必要ならRepository外の一時workspaceで扱う。
4. Native first-page / first-slide main headingからTitleを抽出し、manual override / native heading / filename fallbackの順で解決する。Provenanceを保持し創作Titleを付けない。
5. 実OriginalのPDF Page 1 / PPTX Slide 1からstatic thumbnailを生成する。Renderer不在・取得失敗はpending / fallbackを記録する。
6. DOC ↔ RES ↔ Driveを `catalog/document-identities.json` へ保存し、normalized metadataを同期する。Document `domains` はIdentityへ保存せず、approved Presentationの明示分類として `catalog/document-presentation.json` で管理する。Summaryは実Source確認範囲だけの `source-grounded-derived` とする。
7. 全ResourceにCollection evaluationを行う。Highはprecision優先でassignment、Mediumはcandidate、Lowはreason付き正常unassigned。Relation / 新Collectionはcandidate queueまで。
8. `python tools/build_knowledge_brain.py` でAI compact / private presentationを再生成し、Presentationの既存canonical domainsを維持したことを確認して `python tools/validate_knowledge_brain.py` を実行する。`domains` は0件以上の配列を許容し、値がある場合だけTaxonomy registry内のunique domainであることを検証する。根拠が不足する場合は `[]` を維持する。
9. Canonical Drive Original本文から主要説明言語を確認し、document-language-routing を適用する。本文未取得なら `BLOCKED_ORIGINAL_UNREADABLE`、言語確認不能なら `LANGUAGE_UNVERIFIED`。Metadata登録だけでLanguage / Original inspection完了にしない。
10. Source Fact / coverageが必要な処理は `sources/evidence/<DOC-ID>/` へ構造化して残す。
11. Portal同期が必要な場合は `python tools/build_public_projection.py --output /tmp/public-catalog` と `python tools/validate_safe_pipeline.py` を通し、Public版だけを同期する。

GitHubへOriginal binaryを追加しない。Document全文MarkdownをRepositoryへ保存しない。Original本文・一時抽出は破棄可能なRepository外workspaceで扱う。
Collection evaluation未実施やSource依存Gate未完了をRegistration Completeにしない。

## Japanese

SRC → LANG → CAT → PTR → DONE_ORIGINAL

PortalからCanonical Drive Originalを直接開けることを確認する。Defaultでは全文Markdown/再編集HTMLを生成しない。Display Title / thumbnail / fallbackはshared presentation契約を使用する。

## English

SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT → DONE_JAPANESE_PRESENTATION

Canonical Drive Originalを直接解析し、日本語Source-faithful HTMLへ再構築する。Build中の一時テキストはRepository外で扱い、Evidenceと必要なGenerated FigureだけGitHubへ残す。
English rebuild未完了は `PENDING_JAPANESE_PRESENTATION`、Deploy / read-back未完了は `PENDING_DEPLOY`。Title / thumbnail / AI index生成でこのGateを代替しない。

## Catalog boundary

- KnowledgeLibrary topology: `catalog/knowledge-library.json`
- Private DOC / RES / Drive identity: `catalog/document-identities.json`
- Private full document presentation: `catalog/document-presentation.json`
- Evidence: `sources/evidence/<DOC-ID>/`
- Generated figures: `generated/figures/`
- AI compact: `generated/ai/resource-index.json` (Derived retrieval aid)
- Human HTML / public-safe presentation: MyResourceCenter-Portal
- Assets / Logs / Restricted: Document registrationの対象外かつPortal公開対象外
- Legacy tag/figure metadata: `catalog/legacy-document-metadata.json` (本文Sourceではない)

Public版からraw driveId / filename / provenance / internal stateを除き、approved Canonical URLとsafe thumbnailだけを公開する。Metadata migration完了とOriginal取得 / English deploy完了は別々に報告する。
