---
name: document-language-routing
description: `sources/Original/` に登録されたOriginal Sourceの主言語を判定し、Human向けPresentationをJapanese pointerまたはEnglish→Japanese HTMLへRoutingする。AIの一次参照先は常にOriginalに固定する。
---

# document-language-routing

## Purpose

Documentの**保管先を言語で分けない**。

すべての元資料は `sources/Original/` に集約し、Japanese / EnglishはHuman Presentationの作り方だけを分ける。

```text
sources/Original/<original>
        ↓ language detection
        ├─ Japanese → sources/Japanese/<presentation-record>
        │               ↓
        │            Portal: Originalを開く
        │
        └─ English  → Source-faithful Japanese rebuild
                        ↓
                     Portal HTML + generated images
                        ↓
                     sources/English/<deployment-record>
```

## Canonical roles

- `sources/Original/` — **唯一のDocument Source of Truth**。PDF / PPTX / DOCX等の元資料本体。
- `sources/Japanese/` — 日本語OriginalをHumanが直接開くためのPointer / Presentation Registry。
- `sources/English/` — 英語Originalから生成・Deployした日本語HTML PresentationのRegistry。
- `sources/evidence/` — English rebuildのQA / Source range / Preservation記録。
- `sources/markdown/` — Legacy / optional build intermediate。新規Documentの正本にしない。
- `MyResourceCenter-Portal` — Human向けHTML PresentationのDeploy先。

## Language detection

判定対象は `sources/Original/` にある元資料の本文・講演言語。

### Japanese

主要な説明が日本語で、そのまま日本語話者が理解できる資料。

English identifier / API / codeが多くても、説明本文が日本語ならJapanese。

### English

主要な説明を理解するために英語本文を読む必要がある資料。

### Mixed

- 日本語本文だけで内容を十分理解できる → Japanese
- 英語本文を読まないと重要情報が欠落する → English
- 判定不能ならOriginalを追加確認し、推測で分類しない

## Route A — Japanese Presentation Pointer

日本語資料は再生成しない。

```text
Original
  ↓
Catalog registration
  ↓
sources/Japanese/<record>
  ↓
Portal card/button → Originalを直接開く
```

Defaultで禁止:

- 全文Markdown再生成
- 日本語HTMLへの再編集
- Figure再構築
- Source-faithful変換Gateの強制

Completion:

```text
SRC → CAT → PTR → DONE_ORIGINAL
```

`PTR` はOriginalへのHuman閲覧Pointerが有効であることを確認するGate。

## Route B — English → Japanese Portal Presentation

英語Originalは翻訳価値があるため、生成コストをかけて日本語Presentationを作る。

```text
Original English
  ↓
SRC → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
  ↓
MyResourceCenter-Portal/documents/English/<slug>/index.html
  ↓
sources/English/<deployment-record>
  ↓
DONE_JAPANESE_PRESENTATION
```

English routeでは:

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Codeを確認
- 日本語へSource-faithfulに再構築
- Reconstructed / Supplemental Visualは `knowledge-figure-design` を必須適用
- HTMLをHuman向け最終成果物として生成
- PortalへDeploy
- `sources/English/` にはOriginal path / Portal path / deploy status / provenanceを記録

Markdownを使う場合は**build intermediate**であり、Source of Truthではない。

## AI grounding rule

言語に関係なく、AIが登録資料を根拠として作業するときは:

```text
Catalog / Japanese Registry / English Registry / Portal HTML / Generated Skill
        ↓ locate only
sources/Original/<original>
        ↓ mandatory grounding
Task output
```

Japanese / English PresentationをOriginalの代替Evidenceとして扱わない。

## File handling

- ユーザーが `sources/Original/` へ直接commitした元資料をAIが勝手に移動・改名・再圧縮・再エンコードしない。
- Originalの言語によってOriginal fileの配置先を変えない。
- 既存Legacy fileはMigration指示があるまで勝手に移動しない。
- GitHub制約で格納不能なOriginalはCanonical external sourceをCatalogに保持する。

## Acceptance

- Originalが一箇所へ集約されている
- Japanese / EnglishがPresentation responsibilityだけを持つ
- Japanese routeで無駄な再生成をしていない
- English routeで日本語HTML Presentationまで生成・Deployする契約がある
- AI利用時の一次参照先がOriginalだけに固定されている
