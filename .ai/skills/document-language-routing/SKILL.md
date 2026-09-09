---
name: document-language-routing
description: Canonical Google Drive Original本文から主言語を確認し、Japanese direct-openまたはEnglish→Japanese HTMLへRoutingする。Filename推測・Derived-only分類・English未完成のDONE扱いを禁止する。
---

# document-language-routing

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

Originalの保管先を言語で分けない。すべてのOriginal binaryはGoogle Drive `/Sources` に集約し、Japanese / EnglishはHuman Presentationだけを分ける。

```text
Google Drive Original
        ↓ Original binaryを直接確認
        ↓ language verification
        ├─ Japanese → sources/Japanese/<presentation-record>
        │               ↓
        │            Portal: Drive Originalを開く
        └─ English  → Source-faithful Japanese rebuild
                        ↓
                     Portal HTML + generated images
                        ↓
                     sources/English/<deployment-record>
```

## Canonical roles

- Google Drive `/Sources` — 唯一のDocument Source of Truth。
- `catalog/original-storage.json` — Drive storage contract / locator。
- `sources/Original/` — Legacy Git binary mirror。Canonicalではない。
- `sources/Japanese/` — Japanese presentation registry。
- `sources/English/` — English→Japanese HTML deployment registry。
- `sources/evidence/` — QA / traceability。
- `sources/markdown/` — Legacy / optional build intermediate。
- `MyResourceCenter-Portal` — Human向けPresentation。

## Language detection

判定対象はCanonical Drive Original本文・講演言語。

Filename / Title / Event名 / Folder名 / 過去分類 / Markdown / Portal HTMLはHintにのみ使用する。

Original本文を確認できない場合:

```text
LANGUAGE_UNVERIFIED
→ Routing停止
```

## Route A — Japanese

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

- Canonical Drive Original確認済み
- `sourceLanguage = ja` をOriginal本文で確認済み
- Catalog / Registry整合
- PortalからCanonical Drive Originalへ到達可能

Defaultで全文Markdown、日本語HTML再編集、Figure再構築を行わない。

## Route B — English

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

- Canonical Drive Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Code / Equationを確認
- 日本語へSource-faithfulに再構築
- PortalへDeployしてread-back確認
- Canonical Drive Originalへの戻り導線を付ける

未完成時は `PENDING_JAPANESE_PRESENTATION`、Deploy未確認は `PENDING_DEPLOY`。

## Portal action contract

```text
Japanese
Primary: Originalを見る

English + deployed
Primary: 日本語版を読む
Secondary: Originalを見る
```

## AI grounding rule

```text
Catalog / Registry / Portal HTML / Generated Skill
        ↓ locate only
Canonical Google Drive Original
        ↓ mandatory grounding
Task output
```

## Acceptance

- OriginalがGoogle Drive `/Sources` に集約されている
- LanguageがCanonical Original本文に基づいている
- Japanese / EnglishがPresentation responsibilityだけを持つ
- English routeで日本語HTML Deployまで完了条件に含む
- AI一次参照先がCanonical Drive Originalだけに固定されている
