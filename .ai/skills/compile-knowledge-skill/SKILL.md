# compile-knowledge-skill

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

Generated Skill生成はCanonical Storage / Language Routing / Completion Gateを変更しない。

## Purpose

MyResourceCenterのOriginal / Evidence / Collectionから、Agentが必要な知識だけon-demandで読む派生Knowledge Skillを生成する。

Generated Skillは高速Lookup用であり、Source of Truthではない。

## Source of Truth

```text
Canonical Google Drive Original  ← factual Source of Truth
      ↓
Evidence / Collection / Generated Skill
```

GitHub `sources/Original/` のLegacy mirror、Japanese Pointer、English Portal HTMLをGenerated Skillの一次Sourceにはしない。

Original binaryを取得できない場合はGenerated SkillだけからOriginal-grounded更新を完了しない。

## Runtime grounding rule

ユーザーが特定登録資料を根拠として依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を適用する。

```text
Generated Skill
   ↓ locate document / relevant range
Canonical Google Drive Original
   ↓ mandatory verification
Answer / Design / Code / Quiz / Summary
```

Generated SkillとOriginalが矛盾する場合はOriginalを優先する。

## Output

```text
generated/skills/<slug>/
├─ SKILL.md
├─ chapters/
├─ glossary.md
├─ patterns.md
└─ cheatsheet.md
```

## Generation modes

### Single document

Canonical Drive Original + Evidenceを基に生成する。English資料にPortal HTMLが存在しても、それをfactual sourceとして再圧縮しない。

### Collection

複数Original / Relations / Collectionを統合する。Source間で条件が異なる場合は差を潰さない。

### Update / Fold-in

OriginalまたはEvidence更新時に影響Chapterだけ再生成してよい。Generated Skillの手編集をOriginalへ逆流させない。

## Traceability

Generated Skillから最低限:

- `documentId`
- `driveId`
- `canonicalOriginalUrl`
- relevant source range / evidence ID

へ戻れるようにする。

## Compression policy

Compressionは許可する。Distortionは許可しない。

- 同義説明を統合してよい
- Supporting detailを省略してよい
- Critical exception / Failure / Conditionを落とさない
- 測定条件を消して一般性能化しない
- SourceにないRecommendationをSource Factにしない

## Required metadata

```md
<!-- GENERATED_FROM_MYRESOURCECENTER -->
<!--
source_document: DOC-... | none
drive_id: ... | none
canonical_original_url: ... | none
source_collection: ... | none
regenerable: true
-->
```

## Validation

```bash
python tools/validate_generated_skills.py
python tools/validate_skill_contracts.py
```

## Acceptance

- Generated SkillがSource of Truthを名乗らない
- Canonical Drive Originalへ逆引きできる
- GitHub Legacy mirror / Japanese Pointer / Portal HTMLだけを根拠に生成していない
- Runtimeで登録資料を根拠にする場合Canonical Drive Originalへ戻る
- Source / Collection更新時に再生成できる
- Governance invariantを上書きしていない
