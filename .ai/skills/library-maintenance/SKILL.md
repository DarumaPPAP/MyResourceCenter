# library-maintenance

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Responsibility boundary

- Google Drive `/Sources`: Original binary Source of Truth
- `catalog/`: identity / routing / taxonomy
- `sources/evidence/`: structured QA / traceability
- `sources/Japanese/`: Japanese routing
- `sources/English/`: English deployment state
- `generated/figures/`: Derived visuals
- `generated/skills/`: Derived Agent aids
- MyResourceCenter-Portal: Human HTML

## Rules

1. GitHubへOriginal binaryを保存しない。
2. Document全文MarkdownをRepositoryへ永続保存しない。
3. Temporary text/MarkdownはRepository外で破棄可能なBuild intermediateとしてのみ使う。
4. Source Fact / coverage / QAはEvidence workspaceへ構造化する。
5. Generated FigureはprovenanceをEvidenceから追えるようにする。
6. AI factual groundingはCanonical Drive Originalへ戻る。
7. Portal HTML / Generated Skill / legacy metadataをOriginal代替にしない。
8. Storage/Routing変更はユーザー自身の明示指示を必要とする。

## Validation

- `tools/validate_skill_contracts.py`
- `tools/validate_library.py`
- `tools/validate_evidence_index.py`
- `tools/validate_search_index.py`
