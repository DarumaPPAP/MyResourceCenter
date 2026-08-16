# MyResourceCenter

技術資料・Webサイト・Original Source・日本語派生Knowledge Noteを集約する **Source Library の正本** です。

## Repository responsibility

```text
Original Document
  │
  ├─ Japanese → sources/Japanese/ → Original-first / direct viewing
  │
  └─ English  → sources/English/
                    ↓
             Japanese Source-faithful Rebuild
                    ↓
             sources/markdown/

Website URL
  ↓
Website registration

                         ↓
MyResourceCenter                  ← private Source of Truth
          │                          Original / Source Fact / Derived Note / Catalog / Skills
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
- 日本語Original Source
- 英語Original Source
- 英語Originalから再生成した日本語Knowledge Note
- 新規Document処理用Evidence / Checkpoint
- Markdownに必要な重要図
- Original Sourceのインベントリと外部参照
- AIが検索・運用するためのJSON Catalog
- 登録・変換・強化を再現するSkills
- Source LibraryのValidation / Maintenance Tool

### MyResourceCenterに置かないもの

- Human PortalのHTML / CSS / JS
- GitHub PagesのDeploy workflow
- 公開専用Catalogの複製
- 一時的なDeploy trigger / backup file
- 特定Unity Project固有の判断
- 「Unity 6 / URP 17ならどう実装するか」の適用解釈
- Unity実装Contract、禁止事項、Failure Signature
- Project Secret / 顧客情報 / 社内情報

Human Portalは `DarumaPPAP/MyResourceCenter-Portal`、Unity Contextは `Unity-Knowledge-Products` 側で管理します。

## Document language routing

Document処理は `.ai/skills/document-language-routing/SKILL.md` を最初に適用します。

### Japanese — Original-first

日本語で完成している資料は、AIが同じ内容を再生成せずOriginal SourceそのものをHuman向け正本として扱います。

```text
sources/Japanese/<original>
  ↓
SRC
  ↓
CAT
  ↓
DONE_ORIGINAL
```

- OriginalをGitHub / Portalから直接開く導線を優先
- Catalog metadata / short description / tag / search keywordを追加
- Source-faithful Markdownや再構築FigureはDefaultでは生成しない
- ユーザーが明示的に派生Noteを要求した場合のみ例外

### English — Japanese Rebuild

英語資料はOriginalを保持し、日本語Source-faithful Knowledge Noteを生成します。

```text
sources/English/<original>
  ↓
SRC → MAP → TXT → VIS → NOTE → REP → QA → CAT
  ↓
sources/markdown/<Japanese Note>
  ↓
DONE_JAPANESE_REBUILD
```

OriginalがPrimary Evidenceであり、日本語Markdown / Figure / Generated SkillはDerived Artifactです。

既存Legacy Originalは、このルール変更だけで自動移動しません。新規追加分から `sources/Japanese/` / `sources/English/` を正本とします。

## Human Portal

人間向け公開Portalは別Repositoryへ分離しています。

- Repository: https://github.com/DarumaPPAP/MyResourceCenter-Portal
- GitHub Pages: https://darumappap.github.io/MyResourceCenter-Portal/

`MyResourceCenter` 側ではPortal UIを二重管理しません。公開可能なmetadataだけをPortalへ同期します。Evidence Ledgerやprivate Source trackingはPortalへ投影しません。

Japanese Originalは、PortalからSourceそのものを直接開ける導線を優先します。

## AI Index

AIはHTMLをスクレイピングせず、原則JSON Catalogから対象を絞り込みます。

- `catalog/resources.json` — 一般Source RegistryのShard Manifest
- `catalog/websites.json` — 外部WebリソースのShard Manifest
- `catalog/documents.json` — Derived Markdown metadata
- `catalog/originals.json` — PDF/PPTX等Original inventory
- `catalog/taxonomy.json` — Domain / Tag / EngineのCanonical Registry
- `catalog/relations.json` — Resource間のKnowledge Relation
- `catalog/collections.json` — Human向けReading Guide
- `catalog/source-integrity.json` — Source Integrity Baseline Registry
- `catalog/meta.json` — 件数とschema versionの正本

現在件数は `catalog/meta.json` を参照してください。READMEへ件数を重複記載しません。

## Knowledge Organization

RelationはAI向けKnowledge Network、Collectionは人間向けReading Guideとして責務を分離します。

```text
Catalog Resource
   ├─ Relations   → AIが関連Sourceを辿るEdge
   └─ Collections → Humanが目的・読み順で辿るGuide
```

- Relation Typeは `related / extends / contrasts / alternative / implements / derivedFrom / supersedes / validates` に限定
- Collection Roleは `foundation / overview / implementation / production-case / optimization / failure-case / research / advanced` に限定
- RelationがないSourceやCollection未所属Sourceを低品質・削除候補扱いしない
- 詳細Contract: `docs/knowledge-organization-v2.md`

Validation:

```bash
python tools/validate_relations.py
python tools/validate_collections.py
python tools/test_knowledge_organization.py
python tools/generate_health_report.py
```

Healthは改善余地の指標であり、ValidationやMerge Gateの代替にはしません。

## Documents

- `sources/Japanese/` — 日本語Original Source。原則そのまま閲覧
- `sources/English/` — 英語Original Source。日本語Rebuildの入力
- `sources/markdown/` — 主にEnglish Sourceから生成した日本語Knowledge Note
- `sources/markdown/images/` — Derived Markdown埋め込み用重要図
- `sources/evidence/` — English Rebuild等のEvidence Ledger / Source Unit Checkpoint
- `sources/websites/registered-websites.md` — GitHub上で確認できるWeb一覧
- `sources/originals/README.md` — Legacy Original inventory / migration note
- `generated/skills/` — Knowledge Note / Collectionから生成する再生成可能Agent Skill

> GitHubの単一ファイル上限を超えるOriginalは無理にcommitせず、Google Drive等のOriginal URL / IDをCatalogへ保持します。

## Knowledge Note V2 / Source-faithful Rebuild

Knowledge Note生成は、**English Sourceを日本語で再利用可能にする場合がDefault対象**です。

目的は単純要約ではなく、原資料の説明順・具体例・数値・比較・失敗理由・制約を追える日本語Knowledge Documentを作ることです。

```text
English Original
  ↓
Structure Scan
  ↓
Source Unit / Preservation Map
  ↓
Evidence
  ↓
Japanese Source-faithful Draft
  ↓
Representation / Visual Review
  ↓
QA
  ↓
Final Japanese Knowledge Note
```

正本:

- `.ai/skills/document-language-routing/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

Japanese Originalに同じPipelineを自動適用しません。

## Agent Knowledge Skill

Final Knowledge NoteまたはCollectionからAgent向け派生Skillを生成できます。

```text
Final Knowledge Note / Collection
              ↓
compile-knowledge-skill
              ↓
generated/skills/<slug>/
  ├─ SKILL.md
  ├─ chapters/
  ├─ glossary.md
  ├─ patterns.md
  └─ cheatsheet.md
```

- Skill: `.ai/skills/compile-knowledge-skill/SKILL.md`
- Generated SkillはSource of Truthではなく再生成可能なDerived Artifact
- Skill → Evidence → Knowledge Note → Original Sourceへ戻れるTraceabilityを優先

Validation:

```bash
python tools/validate_generated_skills.py
```

## Registration Skills

- `.ai/skills/document-language-routing/SKILL.md` — 最初にJapanese / English Routeを決定
- `.ai/skills/register-website/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- `.ai/skills/compile-knowledge-skill/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md`
- `.ai/skills/library-maintenance/SKILL.md`

### Derived Knowledge Figure flow

```text
English Source Fact
   ↓
strengthen-markdown
   ↓ figure is useful?
representation-decision
   ↓
knowledge-figure-design
   ↓
Source Integrity + Visual QA
   ↓
Japanese Markdown
```

図は装飾目的で増やさず、Original Figureの方がEvidenceとして優れる場合はOriginalを優先します。

## Validation

`tools/validate_library.py` と `.github/workflows/validate-library.yml` がSource Library / Catalog / Markdown参照 / Skill構成の整合性を検証します。

追加Validation:

```bash
python tools/test_progressive_knowledge.py
python tools/validate_progressive_knowledge.py
python tools/validate_generated_skills.py
```

Original / Derived / Source language / pathの責務を混在させないことを優先します。
