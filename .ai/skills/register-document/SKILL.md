---
name: register-document
description: `sources/Original/` に登録されたPDF / PPTX等のOriginalをCatalogへ登録し、Original本文で主言語を確認したうえでJapanese direct-openまたはEnglish→Japanese Portal HTMLへRoutingする。
---

# register-document

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

このSkillはCanonical Storageを変更しない。Tool / Connector制約があっても、Storage変更ではなくBlocked stateとして扱う。

## Purpose

Document登録の入口。

Canonical Originalは `DarumaPPAP/MyResourceCenter/sources/Original/` の元資料本体。

```text
sources/Original/<original>
        ↓ identity / binary availability
        ↓ language verification from Original content
Catalog registration
        ├─ Japanese → Portal Original direct-open
        └─ English  → Source-faithful Japanese HTML + Original direct-open
```

## Canonical locations

- Original Source of Truth: `sources/Original/`
- PDF: `sources/Original/PDF/`
- PPTX: `sources/Original/pptx/`
- Language unresolved: `sources/Original/unclassified.json`
- Storage contract: `catalog/original-storage.json`
- Original inventory: `catalog/originals.json` + registered Original resources
- Document metadata: `catalog/documents.json`
- Japanese Presentation Registry: `sources/Japanese/`
- English Presentation Registry: `sources/English/`
- Evidence / QA workspace: `sources/evidence/<DOC-ID>/`
- Legacy / optional build intermediate: `sources/markdown/`
- Human HTML deploy target: `DarumaPPAP/MyResourceCenter-Portal`

Large PDF / PPTX / PNGはGit LFS管理でよい。LFSはStorage transportであり、Canonical identityはRepository内Original path + exact Original binary identityで管理する。

## Intake

1. `sources/Original/` または追加Commitから対象Originalを特定する。
2. filename / path / MIME / size / duplicate / source identityを確認する。
3. Git LFS管理なら、現在の実行環境で実体Binaryをmaterializeできるか確認する。
4. Pointerしか取得できない場合は `BLOCKED_ORIGINAL_UNREADABLE`。Pointer本文で登録処理を完了しない。
5. 実体Originalから主要説明言語を確認する。
6. Original本文を確認できない場合は `LANGUAGE_UNVERIFIED` として `unclassified` に残す。Filenameだけで推測分類しない。
7. `.ai/skills/document-language-routing/SKILL.md` を適用する。
8. Catalog / Registryへidentity・language・route stateを同期する。
9. Portal側のHuman導線をRouteに従って確認する。

ユーザーがcommitしたOriginalをAIが勝手に移動・改名・再圧縮・再エンコード・形式変換してはいけない。

Google Drive ID / URL等の既存metadataはLegacy provenanceとして保持してよいが、Canonical Originalへ自動昇格させない。

---

# Route A — Japanese → Original direct-open

## Goal

日本語Originalは再生成せず、HumanがCanonical Originalへ到達できるようにする。

## Completion gates

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

### SRC

- Original binaryを確認できる。
- LFS pointerだけをSRC完了にしない。

### LANG

- Original本文の主要説明言語がJapaneseであることを確認する。

### CAT

最低限:

- `documentId`
- `originalPath`
- `sourceLanguage: ja`
- `presentationMode: original`
- `sourceIdentity` / hash / LFS OID等、取得可能なexact identity

を保持する。

### PTR

Portal / RegistryからCanonical Originalへ到達できることを確認する。

### Defaultで生成しない

- Source-faithful Markdown
- Translation HTML
- Reconstructed Figure
- Source-to-Markdown QA

ユーザーが派生成果物を明示要求した場合だけ例外とする。

---

# Route B — English → Japanese Portal HTML

## Goal

English OriginalはCanonical Originalを正本に保ったまま、日本語Human PresentationへSource-faithfulに再構築する。

```text
GitHub English Original
        ├─ Secondary: Original direct-open
        └─ Primary: Source-faithful Japanese HTML
```

## Required skills / protocol

- `.ai/skills/resource-center-governance/SKILL.md`
- `.ai/skills/registered-source-grounding/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md`
- `.ai/skills/portal-presentation-publish/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Completion gates

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

1 Gateでも未完了なら `DONE_JAPANESE_PRESENTATION` にしない。

### SRC

- Canonical Original binaryを直接取得する。
- page / slide count、Structure、Notes有無、visual densityを確認する。
- Pointer-onlyなら `BLOCKED_ORIGINAL_UNREADABLE`。

### LANG

- Original本文の主要説明言語がEnglishであることを確認する。

### MAP / TXT / VIS / NOTE / REP

Original全Page / Slideをaccountし、Unique semantic content、Figure / Screenshot / Graph / Table / Code / Equation / Relevant Speaker Notesを保持する。

Markdownを使う場合はBuild IntermediateでありOriginalではない。

### HTML / QA / DEPLOY

`portal-presentation-publish` に従う。

Canonical target:

```text
MyResourceCenter-Portal/
└─ documents/
   └─ English/
      └─ <slug>/
         ├─ index.html
         └─ assets/
```

HTMLにはCanonical GitHub Originalへの戻り導線を常設する。

### CAT

最低限:

- `documentId`
- `originalPath`
- `sourceLanguage: en`
- `presentationMode: translated-html`
- `portalPath`
- `portalUrl`
- `deployStatus`
- `sourceIdentity`

を記録する。

## Incomplete English behavior

日本語Presentation未完成なら:

```text
PENDING_JAPANESE_PRESENTATION
```

として保持する。

Original Viewerだけ存在してもEnglish routeのCompleteにはしない。

## Source boundary

```text
GitHub Original Binary  = AI / factual Source of Truth
Git LFS Pointer         = locator only
Catalog / Registry      = identity / routing
Portal HTML             = Human Presentation
Evidence                = QA / traceability
Markdown                = Legacy / build intermediate
Generated Skill         = Derived Agent aid
External copy metadata  = Legacy provenance only
```

## Acceptance

- Canonical Originalが `sources/Original/` に固定されている
- LFS pointerをOriginal本文として扱わない
- Tool制約でDrive等へCanonicalを切り替えない
- LanguageをFilenameだけで断定しない
- JapaneseはOriginal direct-openで完結する
- Englishは日本語HTML Deploy + Original direct-openの二経路を持つ
- English未完成をDONE扱いしない
- AI一次参照先がCanonical Original binaryだけに固定されている
