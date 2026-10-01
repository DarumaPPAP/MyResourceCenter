# Contributing / Library Operations

## Web resource

register-website Skillに従う。

## Document resource

Google Drive KnowledgeLibrary/Sources/未登録 → format別Original保管 → Source-faithful processing → figure/evidence → Catalog更新 → Validation → PR → Merge の順。

Document Originalは KnowledgeLibrary/Sources に残し、GitHubへOriginal binaryやpersisted全文Markdownを複製しない。

## Asset resource

.ai/skills/asset-library-intake/SKILL.md に従う。

- 実物Artifactの正本: Google Drive KnowledgeLibrary/Assets
- Intake: KnowledgeLibrary/Assets/00_Inbox
- Unity packageは主用途で UnityPackages/{Tools,Shaders,Other} へ分類
- 1 Artifact = 1 Primary placement。分類目的の二重Copyは禁止
- Repository Asset/ はlicense / ownership / AI policy確認後の任意解析Snapshot
- Drive ArtifactをGitへ自動Mirrorしない

## Operational / improvement log

.ai/skills/improvement-log/SKILL.md に従う。

- 通常Evidence: KnowledgeLibrary/Logs/{UnityAgent,Codex,Other}/{Runs,Failures,Evals,Improvements}
- 機密情報を含む可能性がある場合: KnowledgeLibrary_Restricted/Logs
- LogはEvidenceでありPolicy正本ではない
- 改善はIssue/PR + Validationを経由し、Logから直接自己変更しない

## Separation contract

- MyResourceCenter: private Catalog / Knowledge / Evidence / Skills / Validation / optional analyzable snapshots
- MyResourceCenter-Portal: Human向けPublic Portal。HTML / CSS / JS / public-safe metadataのみ
- MyResourceCenter `docs/unity-implementation-context/`: Unity implementation context

同じ成果物を複数repoへ無条件に二重管理しない。

- Portal UIは MyResourceCenter-Portal のみで管理する。
- Sources由来の公開情報はallowlist projectionだけPortalへ渡す。
- KnowledgeLibrary/Assets、KnowledgeLibrary/Logs、KnowledgeLibrary_Restricted はPortalへ同期しない。
- Unity向け派生Knowledgeは `docs/unity-implementation-context/` で管理し、Resource ID / URL / Catalog pathをSource provenanceとして参照する。Source本文そのものを複製しない。
