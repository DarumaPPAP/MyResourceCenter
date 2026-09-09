---
name: registered-source-grounding
description: MyResourceCenter登録資料を根拠に要約・設計・実装・問題作成・比較・分析・回答等を行うとき、Catalogから解決したCanonical Google Drive Originalだけを一次Evidenceとして直接参照する。
---

# registered-source-grounding

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

ユーザーがMyResourceCenterへ登録した資料を根拠として何かを依頼した場合、AIの一次参照先を**Catalogに登録されたCanonical Google Drive Original**へ固定する。

GitHub `sources/Original/` のLegacy mirror、Japanese / English Registry、Portal HTML、Evidence、Generated Skill、Markdown、過去要約はNavigation / verification aidには使えるがOriginal Sourceの代替Evidenceにはしない。

## Mandatory trigger

- 「登録した資料を元に〜」
- 「この資料を参考に〜」
- 「前に登録した○○から〜」
- 「MyResourceCenterの資料を使って〜」
- 「この講演資料に沿って〜」
- 特定登録資料を根拠として成果物を生成する依頼

## Canonical source hierarchy

```text
1. Catalogで解決したGoogle Drive Original  ← mandatory Source of Truth
2. Original内のSpeaker Notes / Appendix / Figure / Table / Code
3. Evidence Ledger                           ← verification aid
4. Japanese / English Registry               ← navigation only
5. Portal HTML                               ← human presentation only
6. Markdown / Generated Skill / Summary      ← derived aid only
7. GitHub sources/Original legacy mirror      ← legacy copy only
```

1を取得できない状態で3〜7だけを読んでもOriginal-grounded完了にしない。

## Required procedure

1. Catalog / Registry / title / filenameから対象Documentを特定する。
2. `catalog/original-storage.json` とCatalogからCanonical Drive file ID / URLを解決する。
3. Google Drive ConnectorからOriginal実体を直接取得する。
4. 依頼に関係するPage / Slide / SectionをOriginal上で確認する。
5. PPTXでSpeaker Notesが関係する場合はNotesも確認する。
6. Figure / Screenshot / Graph / Tableが意味を持つ場合はOriginalの視覚情報も確認する。
7. Derived ArtifactはRelevant range特定や理解補助にのみ使う。
8. 最終成果物ではOriginalが実際に支える内容だけをSource-derivedとして扱う。

## Inaccessible source

Canonical Drive Originalが削除・破損・権限不足・Connector制約等で取得不能の場合:

```text
BLOCKED_ORIGINAL_UNREADABLE
```

- Portal HTMLやGitHub mirrorをOriginal扱いしない。
- Original-groundedであると主張しない。
- Canonical Storageを変更しない。
- ユーザーがDerivedのみで続行するよう明示した場合に限り `Derived-only / not Original-grounded` と明記する。

## Presentation boundary

```text
Portal / Registry / Generated Skill
      ↓ locate only
Canonical Google Drive Original
      ↓ mandatory grounding
Task output
```

English由来の日本語HTMLに誤り・省略・解釈差があった場合はCanonical Drive Originalを優先する。

## External knowledge boundary

外部情報を追加する場合は以下を区別する。

- `Source-derived`: Original Sourceが直接支える内容
- `Inference`: Originalからの推論
- `External`: Web / 他資料 / 一般知識による補完

## Acceptance

- 特定登録資料を根拠にする依頼でCanonical Drive Originalを実際に開いている
- Portal / Markdown / Generated Skill / GitHub Legacy mirrorだけで回答していない
- Originalにない情報をSource Factとして混入させていない
- Figure / Table / Notesが依頼に関係する場合、それらもOriginalで確認している
- Original取得不能時はBlockedとして扱い、Storage policyを変更していない

**「登録資料を元に」はCanonical Google Drive Originalへの直接Groundingを省略できない契約である。**
