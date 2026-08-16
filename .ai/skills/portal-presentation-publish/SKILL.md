---
name: portal-presentation-publish
description: English Originalから再構築した日本語Source-faithful contentをHuman向けHTMLへ組み上げ、必要な画像をknowledge-figure-designで生成・検証し、MyResourceCenter-PortalへDeployする。
---

# portal-presentation-publish

## Purpose

English OriginalのHuman向け最終成果物を**日本語HTML Presentation**として公開する。

Original SourceはMyResourceCenterに残し、HTMLはHuman Presentation Layerとして `MyResourceCenter-Portal` へ配置する。

## Input

- `sources/Original/<english-original>`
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
- Original Sourceへの導線を常設
- title / event / presenter / source language / original linkを明示
- Figure / Table / Code / Equationの可読性を維持
- Source Factと補足 / 解釈を視覚的に区別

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

すべてのEnglish PresentationはOriginalへ戻れること。

HTML headerまたはfooterに最低限:

- `Original Source`
- Original file / canonical URL
- Source language: English

を表示する。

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
- Original link有効
- mobile / desktopで主要本文が読める
- HTMLにprivate metadataを露出していない

## Deploy

1. Portal repositoryへHTML / assetsを配置。
2. Portal Catalog / cardを更新。
3. GitHub Pagesの公開Pathを確認。
4. `sources/English/<deployment-record>` にDeploy情報を同期。
5. Deploy済みURLをread-back確認してからCompleteにする。

## Deployment record

推奨:

```json
{
  "documentId": "DOC-...",
  "sourceLanguage": "en",
  "originalPath": "sources/Original/example.pptx",
  "presentationMode": "translated-html",
  "portalPath": "documents/English/example/index.html",
  "portalUrl": "https://...",
  "deployStatus": "deployed",
  "sourceHash": "...",
  "generatedFrom": "original"
}
```

## AI boundary

Portal HTMLはHuman向けPresentationであり、AIのPrimary Evidenceではない。

ユーザーが登録資料を元に作業を依頼した場合、`.ai/skills/registered-source-grounding/SKILL.md` に従って `sources/Original/` を直接参照する。

## Acceptance

- English Originalから日本語HTMLが生成されている
- generated visualがknowledge-figure-designを通っている
- Originalへ戻れる
- Portalで実際に閲覧できる
- MyResourceCenter RegistryとPortal Deploy先が一致する
- HTMLをAI Source of Truthとして扱っていない
