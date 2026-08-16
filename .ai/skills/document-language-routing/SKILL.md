---
name: document-language-routing
description: `sources/Original/` のOriginal本文から主言語を確認し、Japanese direct-openまたはEnglish→Japanese HTMLへRoutingする。Filename推測・Pointer-only分類・English未完成のDONE扱いを禁止する。
---

# document-language-routing

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

Originalの**保管先を言語で分けない**。

すべての元資料は `sources/Original/` に集約し、Japanese / EnglishはHuman Presentationの作り方だけを分ける。

```text
sources/Original/<original>
        ↓ Original binaryを直接確認
        ↓ language verification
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
- Git LFS — Large binary transport。PointerはOriginal本文ではない。
- `sources/Japanese/` — 日本語OriginalをHumanが直接開くためのPointer / Presentation Registry。
- `sources/English/` — 英語Originalから生成・Deployした日本語HTML PresentationのRegistry。
- `sources/evidence/` — English rebuildのQA / Source range / Preservation記録。
- `sources/markdown/` — Legacy / optional build intermediate。正本にしない。
- `MyResourceCenter-Portal` — Human向けHTML PresentationのDeploy先。

## Language detection

判定対象はOriginal本文・講演言語。

### Allowed evidence

- PDF本文 / page content
- PPTX slide text / relevant Speaker Notes
- Original内の説明言語

### Hint only

次は言語確定Evidenceにしない。

- Filename
- Title
- Event名
- Folder名
- 過去のRegistry分類
- Markdown / Portal HTMLの言語

### Japanese

主要な説明が日本語で、そのまま日本語話者が理解できる資料。

English identifier / API / Codeが多くても、説明本文が日本語ならJapanese。

### English

主要な説明を理解するために英語本文を読む必要がある資料。

### Mixed

- 日本語本文だけで内容を十分理解できる → Japanese
- 英語本文を読まないと重要情報が欠落する → English

### Unverified

Original binaryを取得できず主要説明言語を確認できない場合:

```text
LANGUAGE_UNVERIFIED
→ sources/Original/unclassified.json
→ Routing停止
```

Filenameから推測してJapanese / Englishへ入れない。

## LFS / connector boundary

GitHub Connector等がLFS pointerしか返さない場合、Language判定を完了しない。

Tool制約を理由に:

- Drive等へCanonical Storageを変更しない
- Derived Markdownから言語確定しない
- Portal表示言語からOriginal言語を確定しない

Local clone等で実体Originalをmaterializeできた場合は、そのOriginalを直接確認して判定する。

## Route A — Japanese Presentation Pointer

```text
SRC → LANG → CAT → PTR → DONE_ORIGINAL
```

Completion条件:

- Original binary確認済み
- `sourceLanguage = ja` をOriginal本文で確認済み
- Catalog / Registry整合
- PortalからOriginalへ到達可能

Japanese routeではDefaultで禁止:

- 全文Markdown再生成
- 日本語HTMLへの再編集
- Figure再構築
- Source-faithful変換Gateの強制

## Route B — English → Japanese Portal Presentation

```text
SRC → LANG → MAP → TXT → VIS → NOTE → REP → HTML → QA → DEPLOY → CAT
    → DONE_JAPANESE_PRESENTATION
```

English routeでは必ず:

- Original全Page / Slideを確認
- Relevant Speaker Notes / Appendix / Figure / Table / Code / Equationを確認
- 日本語へSource-faithfulに再構築
- Reconstructed / Supplemental Visualは `knowledge-figure-design` を適用
- Human向けStatic HTMLを生成
- `MyResourceCenter-Portal/documents/English/<slug>/index.html` へDeploy
- Originalへの戻り導線を付ける
- Deploy後read-backを確認
- `sources/English/` にprovenance / deployment stateを記録

Markdownを使う場合はBuild IntermediateでありSource of Truthではない。

### English completion prohibition

次だけではCompleteにしない。

- Original Viewerがある
- 日本語Markdownがある
- Preservation Map / QAだけがある
- HTMLを生成したが未Deploy
- Portal pathを推測しただけ
- Registryだけ `deployed` になっている

未完成時は:

```text
PENDING_JAPANESE_PRESENTATION
```

## Portal action contract

### Japanese

```text
Primary: Originalを見る
```

### English + deployed

```text
Primary: 日本語版を読む
Secondary: Originalを見る
```

### English + pending

```text
Primary: 日本語版再構築待ち
Secondary: Originalを見る
```

未完成EnglishをOriginal direct-openだけにして「完了」に見せない。

## AI grounding rule

言語に関係なく、AIが登録資料を根拠として作業するときは:

```text
Catalog / Registry / Portal HTML / Generated Skill
        ↓ locate only
sources/Original/<original> actual binary
        ↓ mandatory grounding
Task output
```

PresentationをOriginalの代替Evidenceとして扱わない。

## File handling

- ユーザーが `sources/Original/` へcommitした元資料をAIが勝手に移動・改名・再圧縮・再エンコードしない。
- Originalの言語によってOriginal fileの配置先を変えない。
- Tool制約だけを理由にCanonical Storageを外部Serviceへ変更しない。
- 既存Legacy metadataはprovenanceとして保持できるが正本へ昇格しない。

## Acceptance

- Originalが `sources/Original/` へ集約されている
- LanguageがOriginal本文に基づいている
- 判定不能Sourceがunclassifiedのまま保持される
- Japanese / EnglishがPresentation responsibilityだけを持つ
- Japanese routeで無駄な再生成をしていない
- English routeで日本語HTML PresentationのDeployまで完了条件に含む
- 未完成EnglishをDONE表示しない
- AI利用時の一次参照先がOriginal binaryだけに固定されている
