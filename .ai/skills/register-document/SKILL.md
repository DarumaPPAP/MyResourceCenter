---
name: register-document
description: Google Drive KnowledgeLibrary/Sources のOriginalをCatalogへ登録し、Original本文の言語に応じてJapanese direct-openまたはEnglish→Japanese Portal HTMLへRoutingする。
---

# register-document

## Required policy

最初に .ai/skills/resource-center-governance/SKILL.md を適用する。

## Intake

1. Google Drive KnowledgeLibrary/Sources/未登録 のOriginalを特定する。
2. Drive file ID / filename / MIME / size / duplicateを確認する。
3. PDFは KnowledgeLibrary/Sources/pdf、PPTXは KnowledgeLibrary/Sources/pptx へ移動する。
4. Drive ID / canonical URL / filename / metadataをCatalogへ登録する。
5. Canonical Drive Original本文から主要説明言語を確認する。
6. 判定不能なら LANGUAGE_UNVERIFIED。
7. document-language-routing を適用する。
8. Source Fact/coverageが必要な処理は sources/evidence/<DOC-ID>/ に構造化して残す。

GitHubへOriginal binaryを追加しない。Document全文MarkdownをRepositoryへ保存しない。

## Japanese

SRC → LANG → CAT → PTR → DONE_ORIGINAL

PortalからCanonical Drive Originalを直接開けることを確認する。Defaultでは全文Markdown/再編集HTMLを生成しない。

## English

SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT → DONE_JAPANESE_PRESENTATION

Canonical Drive Originalを直接解析し、日本語Source-faithful HTMLへ再構築する。Build中の一時テキストはRepository外で扱い、Evidenceと必要なGenerated FigureだけGitHubへ残す。

## Catalog boundary

- KnowledgeLibrary topology: catalog/knowledge-library.json
- Original identity: Drive ID / URL / filename
- Evidence: sources/evidence/<DOC-ID>/
- Generated figures: generated/figures/
- Human HTML: MyResourceCenter-Portal
- Assets / Logs / Restricted: Document registrationの対象外かつPortal公開対象外
- Legacy tag/figure metadata: catalog/legacy-document-metadata.json (本文Sourceではない)
