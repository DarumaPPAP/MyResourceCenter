---
name: document-language-routing
description: Canonical Google Drive Original本文から主言語を確認し、Japanese direct-openまたはEnglish→Japanese HTMLへRoutingする。
---

# document-language-routing

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

Originalの保管先を言語で分けない。すべてGoogle Drive `/Sources` に置き、Language差はHuman Presentationだけに反映する。

Filename/title/event名だけで言語を確定しない。Original本文を取得できなければ `LANGUAGE_UNVERIFIED`。

## Japanese

Canonical Drive OriginalをPortalから直接開く。Defaultで全文Markdown/HTMLを生成しない。

## English

Canonical Drive Originalを直接解析し、日本語Source-faithful HTMLへ再構築する。Evidenceは `sources/evidence/`、再構築図は `generated/figures/`、Final Human artifactはPortal HTML。

未完成は `PENDING_JAPANESE_PRESENTATION`。Deploy/read-back後のみ `DONE_JAPANESE_PRESENTATION`。

RepositoryへOriginal binaryまたはpersisted document Markdownを保存しない。
