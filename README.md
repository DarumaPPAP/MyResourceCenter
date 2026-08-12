# MyResourceCenter

技術資料・Webサイト・PDF/PPTXから変換したMarkdownを集約する **Source Library の正本** です。

## Repository responsibility

```text
Google Drive / Sources / 未登録   ← raw intake
          │
          ├─ Website URL registration
          └─ Document conversion / translation / strengthening / figure extraction
                         ↓
MyResourceCenter                  ← private Source of Truth
          │                          Source Fact / Evidence / Markdown / Catalog / Skills
          ├─ publish public-safe metadata
          │              ↓
          │      MyResourceCenter-Portal  ← Human Portal / GitHub Pages
          │
          └─ contextualize for Unity
                         ↓
Unity-Knowledge-Products           ← 「Unityで実装するなら」に変換したKnowledge Product
                         ↓ compress execution contract
UnityAgent / MyUnityMCP
```

### MyResourceCenterに置くもの

- 登録済みWebサイトとSource Fact
- PDF/PPTX由来の日本語Knowledge Note
- Document processing用Evidence / Checkpoint
- Markdownに必要な重要図
- PDF/PPTX原本のインベントリとDrive参照
- AIが検索・運用するためのJSON Catalog
- 登録・変換・強化を再現するSkills
- Source LibraryのValidation / Maintenance Tool

### MyResourceCenterに置かないもの

- Human PortalのHTML / CSS / JS
- GitHub PagesのDeploy workflow
- 公開専用Catalogの複製
- 特定Unity Project固有の判断
- Unity固有実装Contract / Failure Signature
- Project Secret / 顧客情報 / 社内情報

Human Portalは `DarumaPPAP/MyResourceCenter-Portal`、Unity Contextは `Unity-Knowledge-Products` 側で管理します。

## AI Index

AIは原則JSON Catalogから対象を絞り込みMarkdown本文を読む。

- `catalog/resources.json`
- `catalog/websites.json`
- `catalog/documents.json`
- `catalog/originals.json`
- `catalog/taxonomy.json`
- `catalog/relations.json`
- `catalog/collections.json`
- `catalog/source-integrity.json`
- `catalog/meta.json`

## Knowledge Organization

RelationはAI向けKnowledge Network、Collectionは人間向けReading Guide。

- Relation Type: `related / extends / contrasts / alternative / implements / derivedFrom / supersedes / validates`
- Collection Role: `foundation / overview / implementation / production-case / optimization / failure-case / research / advanced`
- 詳細: `docs/knowledge-organization-v2.md`

## Documents

- `sources/markdown/` — 変換・日本語化・強化済みKnowledge Note
- `sources/markdown/images/` — Markdown埋め込み用重要図
- `sources/evidence/` — 新規DocumentのEvidence Ledger / Source Unit Checkpoint
- `sources/originals/` — 原本一覧・参照
- `generated/skills/` — Knowledge Note / Collectionから生成する再生成可能Agent Skill

## Knowledge Note V2 — Progressive Synthesis

V2は **Lossless Source Preservation + Progressive Synthesis** を基準にする。

Source Coverage Mapは主要Topic欠落を防ぐために維持するが、**Coverage完成まで本文作成を禁止するWriting Gateではない**。

```text
Structure Scan
  ↓
Source Unit processing
  ↓
Evidence + Checkpoint
  ↓
Provisional understanding / Mutable outline / Draft
  ↓
Coverage Review
  ↓
Presentation Review
  ↓
Final Knowledge Note
```

主なルール:

- Coverage未完了でもProvisional Draftは可能。
- `coverage_status: complete` はFinalization permission。
- Source順ではなく、人間が理解しやすい順へ再構成してよい。
- Critical / Important / Supporting / Referenceで本文密度を変える。
- 固定文字数・固定Heading数はHard GateにせずDiagnostic Signalとして扱う。
- Decision / Failure / Performance条件 / Implementation detailはEvidenceとして失わない。
- Source Factと解釈 / 推測 / 再構成 / 外部補完を区別する。

正本:

- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/strengthen-markdown/references/knowledge-note-v2.md`
- `docs/progressive-knowledge-synthesis.md`

Processing Workspace:

```bash
python tools/knowledge_processing_state.py init --help
python tools/validate_progressive_knowledge.py
```

## Agent Knowledge Skill

`book-to-skill`のProgressive Disclosure思想を参考に、Final Knowledge Note / Collectionから必要なKnowledgeだけon-demandで読む派生Skillを生成できる。

- Skill: `.ai/skills/compile-knowledge-skill/SKILL.md`
- Output: `generated/skills/<slug>/`
- Generated SkillはSource of Truthではない。
- Skill → Evidence → Knowledge Note → Original Sourceへ追跡可能な構造を優先する。

Validation:

```bash
python tools/validate_generated_skills.py
```

## Registration Skills

- `.ai/skills/register-website/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/compile-knowledge-skill/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md`
- `.ai/skills/library-maintenance/SKILL.md`

## Validation

```bash
python tools/test_progressive_knowledge.py
python tools/validate_progressive_knowledge.py
python tools/validate_generated_skills.py
python tools/validate_library.py
python tools/audit_knowledge_depth.py
```

V2の文字数・Heading数は極端な薄さを発見するwarningには利用するが、それ自体を品質Hard Gateにはしない。Coverage QAとPresentation Qualityを分離する。
