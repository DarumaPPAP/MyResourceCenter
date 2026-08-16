---
name: portal-presentation-publish
description: English Originalから再構築した日本語Source-faithful contentをHuman向けStatic HTMLへ組み上げ、QA・Deploy・read-backまで完了して初めてEnglish PresentationをCompleteにする。
---

# portal-presentation-publish

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

English OriginalのHuman向け最終成果物を**日本語HTML Presentation**として公開する。

Canonical Originalは `MyResourceCenter/sources/Original/` に残し、Portal HTMLはHuman Presentation Layerとして `MyResourceCenter-Portal` へ配置する。

Portal公開可否やTool制約によってOriginal Source of Truthを変更しない。

## Required input state

このSkillへ進めるのは以下が確認済みの場合だけ。

- Original binaryを直接確認済み
- `sourceLanguage = en` をOriginal本文で確認済み
- Source-faithful rebuildの必要Gateが進行済み
- Preservation / Evidence relationが追跡可能

LFS pointerしか取得できない場合はPublish前工程を完了扱いにしない。

## Input

- `sources/Original/<english-original>` actual binary identity
- Source-faithful Japanese content
- Preservation Map / Evidence
- Representation Decision
- Original Figure / generated Figure

## Canonical output

```text
DarumaPPAP/MyResourceCenter-Portal/
└─ documents/
   └─ English/
      └─ <slug>/
         ├─ index.html
         └─ assets/
            ├─ ...
            └─ ...
```

MyResourceCenter側には `sources/English/<deployment-record>` を置き、OriginalとDeploy先を結ぶ。

## HTML requirements

- 日本語で読める
- Sourceのteaching orderと情報量を可能な限り保持
- Responsive
- GitHub Pagesで追加Buildなしに閲覧可能なStatic HTML
- 外部framework依存を最小化
- Canonical GitHub Originalへの導線を常設
- title / event / presenter / source language / original linkを明示
- Figure / Table / Code / Equationの可読性を維持
- Source Factと補足 / 解釈を視覚的に区別
- private metadata / secret / internal evidence pathを公開しない

## Visual generation rule

新規または再構成Visualを生成する場合は、必ず `.ai/skills/knowledge-figure-design/SKILL.md` を適用する。

禁止:

- その場しのぎの簡易SVG
- SourceにないNode / Edge / Value / Causalityの追加
- Figureを理由に本文を削減
- tiny textでoverflowを隠す

必須:

```text
Source Fact
→ Representation Decision
→ Diagram Model
→ knowledge-figure-design
→ figure-review
→ overflow / readability audit
→ HTML asset
```

Original FigureがEvidenceとして優れる場合はOriginalを保持する。

## Original link

すべてのEnglish PresentationはCanonical GitHub Originalへ戻れること。

HTML headerまたはfooterに最低限:

- `Original Source`
- Repository Original path / link
- Source language: English

を表示する。

外部Drive URL等がLegacy provenanceとして存在しても、Canonical Original linkの代替にしない。

## QA

Deploy前に確認:

- 全Source Unit accounted
- 日本語本文の欠落なし
- 数値 / 条件 / Code / Equation整合
- Speaker Notes固有情報の扱い
- Original Figure provenance
- generated figure review完了
- image path切れなし
- internal anchor切れなし
- Canonical Original link有効
- mobile / desktopで主要本文が読める
- HTMLにprivate metadataを露出していない
- English Originalに対してPrimary actionが日本語Presentationになる予定である

QA未完了でDeploy completeにしない。

## Deploy

1. Portal repositoryへHTML / assetsを配置。
2. Portal Catalog / cardを更新。
3. GitHub Pagesの公開Pathを確認。
4. English cardのPrimary actionを `日本語版を読む` にする。
5. Secondary actionとして `Originalを見る` を提供する。
6. `sources/English/<deployment-record>` にDeploy情報を同期。
7. Deploy済みURLをread-backし、HTTP / HTML / Original link /主要本文を確認する。
8. すべて通過後だけ `DONE_JAPANESE_PRESENTATION`。

## Deployment record

最低限:

```json
{
  "documentId": "DOC-...",
  "sourceLanguage": "en",
  "originalPath": "sources/Original/example.pptx",
  "presentationMode": "translated-html",
  "portalPath": "documents/English/example/index.html",
  "portalUrl": "https://...",
  "deployStatus": "deployed",
  "sourceIdentity": "...",
  "generatedFrom": "original"
}
```

## Completion state machine

```text
HTML generated but not deployed
→ PENDING_DEPLOY

Deployed but read-back / link QA failed
→ PENDING_DEPLOY

Original Viewer only
→ PENDING_JAPANESE_PRESENTATION

All QA + Deploy + read-back + Registry sync closed
→ DONE_JAPANESE_PRESENTATION
```

禁止:

- `portalPath`を書いただけでdeployed扱い
- Build artifactだけでPortal公開済み扱い
- Original linkだけでEnglish route完了扱い
- Markdown完成をHTML完成扱い

## AI boundary

Portal HTMLはHuman向けPresentationであり、AIのPrimary Evidenceではない。

ユーザーが登録資料を元に作業を依頼した場合、`.ai/skills/registered-source-grounding/SKILL.md` に従って `sources/Original/` の実体Originalを直接参照する。

## Acceptance

- English Originalから日本語HTMLが生成されている
- generated visualがknowledge-figure-designを通っている
- Canonical Originalへ戻れる
- Portalで実際に閲覧できる
- English cardのPrimary actionが日本語版になっている
- MyResourceCenter RegistryとPortal Deploy先が一致する
- Deploy後read-backが成功している
- 未完成状態をDONEとして扱っていない
- HTMLをAI Source of Truthとして扱っていない
