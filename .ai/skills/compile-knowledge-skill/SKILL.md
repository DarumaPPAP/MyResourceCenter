# compile-knowledge-skill

## Purpose
MyResourceCenterのFinal Knowledge Note / Evidence / Collectionから、Agentが必要な知識だけon-demandで読む **派生Knowledge Skill** を生成する。

設計はbook-to-skillの「structure, not summary」「Progressive Disclosure」「chapter on-demand」「update/fold-in」を参考にする。ただし生成SkillをSource of Truthにはしない。

## Source of Truth

優先順位:

1. Original Source
2. Evidence Ledger
3. Final Knowledge Note
4. Generated Skill

Generated Skillは削除・再生成可能なDerived Artifact。

## Runtime grounding rule

ユーザーが特定の登録資料を根拠として依頼した場合、Generated Skillだけで回答を完結してはいけない。

`.ai/skills/registered-source-grounding/SKILL.md` を適用し、Generated SkillはRelevant Source / Chapter / Rangeを見つけるNavigationとして使う。

```text
Generated Skill
   ↓ locate
Original Source
   ↓ mandatory verification
Answer / Design / Code / Quiz / Summary
```

特に「登録した資料を元に」「この資料を参考に」「この講演資料に沿って」等はOriginal参照の明示Trigger。

Generated SkillとOriginal Sourceが矛盾する場合はOriginalを優先する。

## Output

```text
generated/skills/<slug>/
├─ SKILL.md
├─ chapters/
│  ├─ architecture.md
│  ├─ implementation.md
│  ├─ performance.md
│  ├─ failure-modes.md
│  └─ validation.md
├─ glossary.md
├─ patterns.md
└─ cheatsheet.md
```

Sourceに該当KnowledgeがないChapterは無理に作らない。

## Progressive Disclosure

`SKILL.md` は小さく保ち、次だけを中心に置く。

- Purpose / When to use
- Core mental model
- Decision rules
- Chapter index
- Evidence boundary
- How to retrieve deeper information

詳細は `chapters/` へ分離し、質問に関係するChapterだけAgentが読む。

## Generation modes

### Single document
1つのFinal Knowledge NoteからSkillを生成する。

### Collection
`catalog/collections.json` とRelationsを利用し、複数Sourceを統合したSkillを生成する。Source間で意見・条件が異なる場合は潰さず、Sourceごとの差として残す。

### Update / Fold-in
Source / Knowledge Note / Collectionが更新された場合、影響Chapterだけ再生成してよい。手編集したGenerated Skillを正本として逆流させない。

## Evidence traceability

重要なDecision / Rule / Failure / Performanceには可能ならEvidence IDを付ける。

```md
Evidence: E000123, E000124
```

Skill → Evidence → Knowledge Note → Source rangeへ逆引きできることを優先する。

## Compression policy

Agent SkillではCompressionを許可する。Distortionは許可しない。

- 同義説明を統合してよい。
- Supporting / Reference Evidenceは省略してよい。
- Criticalな例外条件やFailureを落として単純Rule化しない。
- 数値の測定条件を消して一般性能として扱わない。
- SourceにないRecommendationをSource Factとして追加しない。

## Skill depth

- `reference`: fast lookup中心
- `study`: reasoning / examplesを深める
- `execution`: Decision / implementation assistance中心

MyResourceCenter標準は `execution + reference`。

## Required marker / metadata

Generated `SKILL.md` 冒頭に以下を置く。

```md
<!-- GENERATED_FROM_MYRESOURCECENTER -->
<!--
source_document: DOC-... | none
source_collection: ... | none
regenerable: true
-->
```

## Validation

```bash
python tools/validate_generated_skills.py
```

## Acceptance

- Generated SkillがSource of Truthを名乗らない。
- SKILL.mdから参照するChapterが存在する。
- 主要Ruleに必要な例外 / Failureが維持される。
- Evidence IDがある場合は形式が正しい。
- Source / Collection更新時に再生成できる。
- 特定登録資料を根拠とするRuntime依頼でOriginal Sourceへ戻る契約がある。
