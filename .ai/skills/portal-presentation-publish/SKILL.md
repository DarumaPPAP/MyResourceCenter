---
name: portal-presentation-publish
description: English Originalから再構築した日本語Source-faithful contentをStatic HTMLへ組み上げ、QA・Deploy・read-backまで完了する。
---

# portal-presentation-publish

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

共通Identity / document presentation / public projectionの契約は `.ai/skills/resource-center-governance/references/knowledge-brain-contract.md` を適用する。

Canonical OriginalはGoogle Drive `KnowledgeLibrary/Sources` に残す。DriveはSTRICT READ ONLY。Rename / Move / Delete / Upload / Overwrite / Permission change / Sharing changeを行わない。Portal HTMLはHuman Presentation LayerでありSource of Truthではない。

## Inputs

- Canonical Google Drive English Original
- `sources/evidence/<DOC-ID>/` のcoverage / QA
- Source-faithful Japanese content (temporary workspace可)
- `generated/figures/` の必要なvisual

## Output

`MyResourceCenter-Portal/documents/English/<slug>/index.html`

HTMLにはCanonical Drive Originalへの導線を常設する。

## Presentation / projection boundary

`catalog/document-presentation.json` はprivate full index。Portalには `python tools/build_public_projection.py --output /tmp/public-catalog` で生成したallowlist版だけを同期する。
Public版はraw driveId / filename / provenance / internal source/thumbnail stateを除外し、approved Canonical URLとsafe static thumbnailだけを公開する。Evidence detail / Logs / Restricted / Drive topologyを公開しない。
Thumbnailは実OriginalのPage 1 / Slide 1由来のpresentation artifact。contain / no crop / lazy loading / neutral background / missing fallbackを適用する。Titleは共有Title resolverのdisplayTitleを使う。
Original取得不能・thumbnail renderer不在は明示pending / fallbackとし、thumbnailやAI summaryでSource coverage完了を代替しない。
`python tools/validate_knowledge_brain.py` と `python tools/validate_safe_pipeline.py` を通し、生成済みPublic metadataと実Portal assetの参照整合性を確認する。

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

Language未確認は `LANGUAGE_UNVERIFIED`、Original取得不能は `BLOCKED_ORIGINAL_UNREADABLE`、English rebuild未完了は `PENDING_JAPANESE_PRESENTATION`。Control-file / metadata更新だけでSource accessやPortal Deploy / read-back完了を主張しない。既存Validator / testsを弱めない。
