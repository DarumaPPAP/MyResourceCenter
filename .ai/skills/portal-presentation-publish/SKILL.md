---
name: portal-presentation-publish
description: English Originalから再構築した日本語Source-faithful contentをStatic HTMLへ組み上げ、QA・Deploy・read-backまで完了する。
---

# portal-presentation-publish

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

Canonical OriginalはGoogle Drive `/Sources` に残す。Portal HTMLはHuman Presentation LayerでありSource of Truthではない。

## Inputs

- Canonical Google Drive English Original
- `sources/evidence/<DOC-ID>/` のcoverage / QA
- Source-faithful Japanese content (temporary workspace可)
- `generated/figures/` の必要なvisual

## Output

`MyResourceCenter-Portal/documents/English/<slug>/index.html`

HTMLにはCanonical Drive Originalへの導線を常設する。

## QA / Deploy

- 全Source Unit accounted
- 数値 / Code / Equation / Notes / Figure provenance確認
- Generated Figure review
- link / image / responsive確認
- PortalへDeploy
- Registry同期
- 公開URLをread-back

HTML生成のみ・Deploy未確認なら `PENDING_DEPLOY`。すべて閉じた後だけ `DONE_JAPANESE_PRESENTATION`。

RepositoryへDocument全文Markdown copyを保存しない。
