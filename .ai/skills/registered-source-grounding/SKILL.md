---
name: registered-source-grounding
description: MyResourceCenter登録資料を根拠に作業するとき、Catalogから解決したCanonical Google Drive Originalを一次Evidenceとして直接参照する。
---

# registered-source-grounding

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Procedure

1. Catalog / Registry / title / filenameからDocumentを特定する。
2. Drive file ID / canonical URLを解決する。
3. Google DriveからOriginal実体を直接取得する。
4. Relevant page / slide / section / Speaker Notes / Figure / Table / CodeをOriginal上で確認する。
5. `sources/evidence/`、Portal HTML、Generated SkillはNavigation / verification aidにのみ使う。
6. 最終成果物ではOriginalが支える内容だけをSource-derivedとして扱う。

Originalを取得できない場合は `BLOCKED_ORIGINAL_UNREADABLE`。Derived ArtifactだけでOriginal-grounded完了にしない。

GitHubへOriginal binaryや全文Markdown copyを作成して回避しない。
