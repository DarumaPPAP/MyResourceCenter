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
- 新規Document処理用Evidence / Checkpoint
- Markdownに必要な重要図
- PDF/PPTX原本のインベントリとDrive参照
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

## Human Portal

人間向け公開Portalは別Repositoryへ分離しています。

- Repository: https://github.com/DarumaPPAP/MyResourceCenter-Portal
- GitHub Pages: https://darumappap.github.io/MyResourceCenter-Portal/

`MyResourceCenter` 側ではPortal UIを二重管理しません。公開可能なmetadataだけをPortalへ同期します。Evidence Ledgerやprivate Source trackingはPortalへ投影しません。

## AI Index

AIはHTMLをスクレイピングせず、原則JSON Catalogから対象を絞り込んでMarkdown本文を読みます。

- `catalog/resources.json` — 一般Source RegistryのShard Manifest
- `catalog/websites.json` — 外部WebリソースのShard Manifest
- `catalog/documents.json` — 変換済みMarkdown metadata
- `catalog/originals.json` — PDF/PPTX原本インベントリ
- `catalog/taxonomy.json` — Domain / Tag / EngineのCanonical Registry
- `catalog/relations.json` — Resource間のKnowledge Relation
- `catalog/collections.json` — 人間向けReading Guide
- `catalog/source-integrity.json` — Source Integrity Baseline Registry
- `catalog/meta.json` — 件数とschema versionの正本

現在件数は `catalog/meta.json` を参照してください。READMEへ件数を重複記載して更新漏れを作らない方針です。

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
```

Health 2.0:

```bash
python tools/generate_health_report.py
```

Healthは改善余地の指標であり、ValidationやMerge Gateの代替にはしません。

## Documents

- `sources/markdown/` — 変換・日本語化・強化済みKnowledge Note
- `sources/markdown/images/` — Markdown埋め込み用重要図
- `sources/evidence/` — 新規 / 全面再強化DocumentのEvidence Ledger / Source Unit Checkpoint
- `sources/websites/registered-websites.md` — GitHub上で確認できるWeb一覧
- `sources/originals/README.md` — 原本一覧
- `generated/skills/` — Knowledge Note / Collectionから生成する再生成可能Agent Skill

> 100 MiBを超えるPPTXが複数存在するため、原本バイナリは通常Gitへ無理に複製せずGoogle Driveを保管場所として維持します。GitHubにはインベントリと変換成果物を置きます。

## Knowledge Note V2 — Progressive Synthesis

新規Documentおよび全面再強化するDocumentは **Knowledge Note V2** を基準にします。

V2の目的は「要約を少し詳しくする」ことでも、Sourceをそのまま長文化することでもありません。

**原資料を毎回開き直さなくても主要な技術判断・実装構造・性能条件・失敗理由・制約を追え、同時に人間が重要事項を理解しやすいKnowledge Document**を作ります。

中心原則は **Lossless Source Preservation + Progressive Synthesis** です。

```text
Structure Scan
  ↓
Source Unit processing
  ↓
Evidence Ledger + Checkpoint
  ↓
Provisional understanding / Mutable outline / Draft
  ↓
Coverage Review
  ↓
Presentation Review
  ↓
Final Knowledge Note
```

主な要件:

- Source Coverage Mapは維持するが、Coverage完成まで本文作成を禁止するWriting Gateにはしない
- Coverage未完了でも十分なEvidenceがあるSectionからProvisional Draftを開始できる
- `coverage_status: complete` はWriting permissionではなくFinalization permission
- Source Layer / Knowledge Layer / Presentation Layerを分離する
- Critical / Important / Supporting / ReferenceでHuman Documentの情報密度を変える
- Problem → Requirements → Attempts → Rejected alternatives → Adopted design → Result → ConstraintをSourceにある範囲で保持
- Architecture / Pipeline / Data / Buffer / Algorithm / Code / Equationを重要度に応じて保持
- Performance値はGPU / Platform / Resolution / Quality / Scene条件とセットで保持
- Failure Mode / Artifact / Worst caseをKnowledgeとして保持
- Source順ではなく、人間が理解しやすい順へ再構成してよい
- `情報境界`でfull / partial extractionと外部補完を明記
- Genericな一般論やChecklistによる文字数水増しは禁止
- 固定文字数・固定Heading数は品質Hard GateではなくDiagnostic Signalとして扱う

正本:

- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/strengthen-markdown/references/knowledge-note-v2.md`
- `.ai/skills/register-document/SKILL.md`
- `docs/progressive-knowledge-synthesis.md`

Processing Workspace:

```bash
python tools/knowledge_processing_state.py init --help
python tools/validate_progressive_knowledge.py
python tools/test_progressive_knowledge.py
```

V1資料は即座に無効にはせず、原本を再読しながらV2へ段階移行します。単純にmarkerだけをV2へ変更してはいけません。

## Agent Knowledge Skill

`book-to-skill`のProgressive Disclosure / on-demand chapter / fold-in思想を参考に、Final Knowledge NoteまたはCollectionからAgent向け派生Skillを生成できます。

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
- 詳細Knowledgeはchapterへ分離し、質問に必要なものだけon-demandで読む
- Skill → Evidence → Knowledge Note → Original Sourceへ戻れるTraceabilityを優先する
- Collectionから複数Source統合Skillを生成できる設計とする

Validation:

```bash
python tools/validate_generated_skills.py
```

## Registration Skills

- `.ai/skills/register-website/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/compile-knowledge-skill/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md` — Knowledge Note向け日本語SVG設計。Architecture / Flow / Sequence / State / ER / Timeline / Chart等27 Diagram Type対応。
- `.ai/skills/library-maintenance/SKILL.md`

### Knowledge Figure flow

```text
Source Fact
   ↓
strengthen-markdown
   ↓ figure is useful?
knowledge-figure-design
   ↓
Diagram Type selection (27 types)
   ↓
Diagram Model
   ↓
SVG layout / routing
   ↓
Source Integrity + Visual QA
   ↓
Markdown + catalog/documents.json
```

図は装飾目的で増やさず、文章・表より速く正確に理解できる場合だけ作成します。再構成図はSource Factを保持し、原資料にない数値・因果・性能差を追加しません。

資料登録時は **Google Drive `KnowledgeLibrary/Sources/未登録` を最初に確認**し、対象が存在する場合にのみ変換を開始します。

## Validation

`tools/validate_library.py` と `.github/workflows/validate-library.yml` がSource Library / Catalog / Markdown参照 / Knowledge Figure Skill構成の整合性を検証します。

Progressive Knowledge追加Validation:

```bash
python tools/test_progressive_knowledge.py
python tools/validate_progressive_knowledge.py
python tools/validate_generated_skills.py
```

Knowledge Note V2では以下をHard Gateとして重視します。

- Source scope / coverage status
- 原資料カバレッジ
- Information boundary
- Critical EvidenceのFinalization整合
- Catalog / image / Source boundary整合

一方、文字数・Heading数・Topic固有Section数はQuality diagnosisとして `tools/audit_knowledge_depth.py` で確認し、それ自体をMerge Hard Gateにはしません。
