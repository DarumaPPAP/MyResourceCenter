---
name: portal-presentation-publish
description: English Originalから再構築した日本語Source-faithful contentをHuman向けStatic HTMLへ組み上げ、QA・Deploy・read-backまで完了して初めてEnglish PresentationをCompleteにする。
---

# portal-presentation-publish

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

English OriginalのHuman向け最終成果物を日本語HTML Presentationとして公開する。

Canonical OriginalはGoogle Drive `/Sources` に保持し、Portal HTMLはHuman Presentation Layerとして `MyResourceCenter-Portal` へ配置する。

## Required input state

- Canonical Drive Original binaryを直接確認済み
- `sourceLanguage = en` をOriginal本文で確認済み
- Source-faithful rebuildの必要Gateが進行済み
- Preservation / Evidence relationが追跡可能

Originalを取得できない場合は `BLOCKED_ORIGINAL_UNREADABLE`。

## Input

- Canonical Drive file ID / URL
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
```

MyResourceCenter側には `sources/English/<deployment-record>` を置き、Drive OriginalとDeploy先を結ぶ。

## HTML requirements

- 日本語で読める
- Sourceのteaching orderと情報量を可能な限り保持
- Responsive
- Static HTML
- Canonical Google Drive Originalへの導線を常設
- title / event / presenter / source language / original linkを明示
- Figure / Table / Code / Equationの可読性を維持
- Source Factと補足 / 解釈を区別
- private metadata / secret / internal evidence pathを公開しない

## Original link

すべてのEnglish PresentationはCanonical Google Drive Originalへ戻れること。

最低限:

- `Original Source`
- Drive Original link
- Source language: English

を表示する。

GitHub `sources/Original/` のLegacy mirrorをCanonical linkの代替にしない。

## QA / Deploy

1. 全Source Unit accountedを確認。
2. 数値 / 条件 / Code / Equation / Relevant Notes / Figure provenanceを確認。
3. generated visualは `knowledge-figure-design` を通す。
4. Portal repositoryへHTML / assetsを配置。
5. English cardのPrimary actionを `日本語版を読む` にする。
6. Secondary actionとしてCanonical Drive Originalを開く。
7. `sources/English/<deployment-record>` にDrive file ID / URLとDeploy情報を同期。
8. Deploy済みURLをread-backする。
9. すべて通過後だけ `DONE_JAPANESE_PRESENTATION`。

## Deployment record

```json
{
  "documentId": "DOC-...",
  "sourceLanguage": "en",
  "driveId": "...",
  "canonicalOriginalUrl": "...",
  "presentationMode": "translated-html",
  "portalPath": "documents/English/example/index.html",
  "portalUrl": "https://...",
  "deployStatus": "deployed"
}
```

## Completion state machine

```text
HTML generated but not deployed → PENDING_DEPLOY
Deployed but read-back / link QA failed → PENDING_DEPLOY
Original Viewer only → PENDING_JAPANESE_PRESENTATION
All QA + Deploy + read-back + Registry sync closed → DONE_JAPANESE_PRESENTATION
```

## AI boundary

Portal HTMLはHuman向けPresentationでありAIのPrimary Evidenceではない。登録資料を元に作業する場合は `.ai/skills/registered-source-grounding/SKILL.md` に従ってCanonical Drive Originalを直接参照する。

## Acceptance

- English Originalから日本語HTMLが生成されている
- Canonical Drive Originalへ戻れる
- Portalで実際に閲覧できる
- English cardのPrimary actionが日本語版になっている
- RegistryとPortal Deploy先が一致する
- Deploy後read-backが成功している
- 未完成状態をDONEとして扱っていない
