---
name: document-language-routing
description: PDF / PPTX等の原資料をJapanese / Englishへ分類し、Original-only登録か日本語Source-faithful再生成かを決める。資料処理の最初に適用するRouting Skill。
---

# document-language-routing

## Purpose

MyResourceCenterのDocument処理を、原資料の主言語によって2経路へ分ける。

```text
Document Source
  ↓
Language Detection
  ├─ Japanese → Original-first
  └─ English  → Japanese Source-faithful Rebuild
```

このSkillは翻訳品質を決めるものではなく、**そもそも再生成が必要か**を決める。

## Canonical folders

- Japanese Original: `sources/Japanese/`
- English Original: `sources/English/`
- Generated Japanese Knowledge Note: `sources/markdown/`
- Generated figures: `sources/markdown/images/`
- Evidence workspace: `sources/evidence/<DOC-ID>/`

既存Legacy原資料を一括移動することは、このSkillの責務ではない。新規追加分からこのRoutingを正本とする。

## Language detection

Sourceの**本文・講演言語**を基準にする。

### Japanese

次のいずれかを満たし、本文の主要説明が日本語ならJapanese route。

- Slide / Page本文の大半が日本語
- 日本語話者向けの完成資料
- 英語Identifierやコードが多くても、説明文が日本語

### English

本文の主要説明が英語ならEnglish route。

- 英語Slide / PDF / Paper / Presentation
- 日本語の短いメモやファイル名があっても、本体が英語ならEnglish

### Mixed / ambiguous

- 日英が併記されている場合は、Humanがそのまま日本語で読めるかを優先して判定する。
- 日本語だけで内容を十分理解できる完成資料ならJapanese。
- 日本語が補助的で、英語本文を読まないと内容が欠落するならEnglish。
- 判定できない場合だけSourceを追加確認する。推測で分類しない。

## Route A — Japanese Original-first

日本語資料は、完成済みのHuman-readable Sourceとして扱う。

### Default rule

**Markdownへ再生成しない。**

AIが行うのは原則:

1. Source identity確認。
2. `sources/Japanese/` 配下に存在することを確認。
3. Catalog metadata登録。
4. Portal / CatalogからOriginalを直接開ける導線を用意。
5. 必要なら短いDescription / Tag / Search keywordだけ付与。

### Completion

```text
SRC → CAT → DONE_ORIGINAL
```

Japanese routeでは通常、次を要求しない。

- Preservation Map
- Source Unit全文抽出
- Figure再構築
- Markdown Source-faithful Body
- Source-to-Markdown QA

### Exceptions

次の場合のみ日本語資料からDerived Markdownを作ってよい。

- ユーザーが明示的に再構築を依頼した
- Accessibility / 検索 / 機械処理のためDerived Noteが必要と明示された
- 複数Source統合など、Original閲覧とは別の派生成果物が必要

その場合もOriginal Sourceが正本で、Derived Noteは代替ではない。

## Route B — English → Japanese Rebuild

英語資料はOriginalを保持したうえで、日本語Knowledge Noteを生成する。

### Required pipeline

```text
SRC
→ MAP
→ TXT
→ VIS
→ NOTE
→ REP
→ QA
→ CAT
→ DONE_JAPANESE_REBUILD
```

English routeでは:

- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/representation-decision/SKILL.md`
- 必要時 `.ai/skills/knowledge-figure-design/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

を適用する。

## Original Source priority

両Route共通でOriginal Sourceが最上位のEvidence。

Generated Markdown / Figure / Summary / SkillはDerived Artifactであり、Original Sourceを上書きしない。

## Runtime source-grounding contract

登録後にユーザーが、その資料を根拠として要約・分析・設計・実装・問題作成・比較・回答等を依頼した場合は、`.ai/skills/registered-source-grounding/SKILL.md` を必ず適用する。

特に次の依頼はOriginal Source参照の明示Triggerとして扱う。

- 「登録した資料を元に〜」
- 「この資料を参考に〜」
- 「MyResourceCenterの資料から〜」
- 「この講演資料に沿って〜」
- 特定登録資料を根拠に成果物を作る依頼

Runtimeでは:

```text
Catalog / Derived Note / Generated Skill
        ↓ locate only
Original Source
        ↓ mandatory verification
Task output
```

Japanese routeではOriginalを直接読む。
English routeでも日本語Derived Noteだけで済ませず、Original English Sourceを必ず確認する。

Originalが取得可能なのにDerived Artifactだけを読んで「資料を参照した」と扱ってはいけない。

## File handling

- ユーザーがGitへ直接追加した原資料をAIが勝手に移動しない。
- 新規登録時は配置先をJapanese / Englishで判定する。
- 既存Legacy pathはMigration指示があるまで維持する。
- 単一ファイルがGitHub制限を超える場合は無理にcommitせず、外部Source URL / Drive IDをCatalogへ保持する。

## Acceptance

- Source languageが記録されている
- Japanese sourceを自動で全文再生成していない
- English sourceだけが通常の日本語再構築対象になっている
- OriginalとDerivedの責務が混ざっていない
- Japanese / Englishの配置先が明確
- Legacy migrationを勝手に実行していない
- 登録資料を根拠にするRuntime依頼ではOriginal Sourceを直接確認する契約がある
