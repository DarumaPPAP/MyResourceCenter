# compile-knowledge-skill

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

Generated Skillは高速Lookup用のDerived AidでありSource of Truthではない。

## Source hierarchy

```text
Google Drive Original       ← factual Source of Truth
sources/evidence/           ← structured verification
Catalog / Collection        ← routing / organization
        ↓
generated/skills/<slug>/    ← regenerable compressed aid
```

Generated Skill生成時もOriginalが必要なFactはCanonical Drive Originalで検証する。Document全文Markdown copyを中間正本としてRepositoryへ作らない。

Generated Skillから最低限 documentId / Drive Original identity / relevant source unit or evidence IDへ逆引きできるようにする。

Runtimeで登録資料を根拠に回答するときは `.ai/skills/registered-source-grounding/SKILL.md` を適用する。
