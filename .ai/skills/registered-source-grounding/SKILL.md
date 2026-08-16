---
name: registered-source-grounding
description: MyResourceCenter登録資料を根拠に要約・設計・実装・問題作成・比較・分析・回答等を行うとき、Catalogから解決したGoogle Drive Originalだけを一次Evidenceとして必ず直接参照する。
---

# registered-source-grounding

## Purpose

ユーザーがMyResourceCenterへ登録した資料を根拠として何かを依頼した場合、**AIの一次参照先をCatalogに登録されたGoogle Drive Originalへ固定する。**

GitHub上のLegacy mirror、Japanese Pointer、English日本語HTML、Catalog Summary、Evidence、Generated Skill、過去要約は検索・Navigation補助には使えるが、Original Sourceの代替Evidenceにはしない。

## Mandatory trigger

次のような依頼では必ず適用する。

- 「登録した資料を元に〜」
- 「この資料を参考に〜」
- 「前に登録した○○から〜」
- 「MyResourceCenterの資料を使って〜」
- 「この講演資料に沿って〜」
- 「この資料から問題を作って」
- 「この資料を要約 / 分析 / 比較して」
- 「この資料を元にUnity実装案を作って」
- 特定登録資料を根拠として、設計・判断・説明・コード・資料・問題等を生成する依頼

## Canonical source hierarchy

```text
1. Catalogで解決したGoogle Drive Original  ← mandatory Source of Truth
2. Original内のSpeaker Notes / Appendix / Figure / Table / Code
3. Evidence Ledger                          ← verification aid
4. Japanese / English Registry              ← navigation only
5. Portal HTML                              ← human presentation only
6. Generated Skill / Summary                ← navigation / compressed aid only
7. GitHub sources/Original/                 ← legacy mirror only
```

**1を取得できる限り、3〜7だけで回答を完結してはいけない。**

## Required procedure

1. Catalog / Registry / title / filenameから対象Documentを特定する。
2. `catalog/original-storage.json`、`catalog/originals.json`、Resource Catalog等からCanonical Drive file ID / URLを解決する。
3. Google Drive ConnectorからOriginal実体を直接取得する。
4. 依頼に関係するPage / Slide / SectionをOriginal上で確認する。
5. PPTXでSpeaker Notesが関係する場合はNotesも確認する。
6. Figure / Screenshot / Graph / Tableが意味を持つ場合はOriginalの視覚情報も確認する。
7. Japanese Pointer / English HTML / Generated SkillはRelevant range特定に使ってよい。
8. 最終成果物ではOriginalが実際に支える内容だけをSource-derivedとして扱う。

## Binary / connector rule

- Git LFS pointerをOriginal本文として扱わない。
- Markdown抽出物をOriginal本文として扱わない。
- Google Drive Originalの取得結果がサイズ・権限・Connector制約等で不完全な場合、読了済みと主張しない。
- Originalを完全に取得できない場合は、その制約を明示して停止またはユーザー指定の代替手段へ切り替える。

## Japanese presentation boundary

```text
Portal / Japanese Registry
      ↓ locate
Google Drive Original
      ↓ verify
Task output
```

## English presentation boundary

English由来の日本語HTMLがPortalに存在していても、AIはHTMLを一次資料として使わない。

```text
Portal Japanese HTML
      ↓ locate / comprehension aid only
Google Drive English Original
      ↓ mandatory grounding
Task output
```

翻訳HTMLに誤り・省略・解釈差があった場合はOriginalを優先する。

## Generated Skill boundary

```text
Generated Skill
   ↓ locate source / range
Google Drive Original
   ↓ verify
Answer / Design / Code / Quiz / Summary
```

## Unsupported / inaccessible source

Originalが削除・破損・権限不足・取得不能の場合:

- Portal HTMLやDerived ArtifactをOriginal扱いしない。
- Original-groundedであると主張しない。
- 取得不能を明示する。
- ユーザーがDerivedのみで続行するよう明示した場合に限り、制約を示して続行する。

## External knowledge boundary

ユーザーが「調査して」「最新情報と比較して」「発展させて」等を要求した場合は外部情報を追加してよい。

- `Source-derived`: Original Sourceが直接支える内容
- `Inference`: Originalからの推論
- `External`: Web / 他資料 / 一般知識による補完

外部情報でOriginalの記述を黙って置換しない。

## Acceptance

- 特定登録資料を根拠にする依頼でCanonical Drive Originalを実際に開いている。
- Portal / GitHub Legacy mirror / Generated Skillだけで回答していない。
- Originalにない情報をSource Factとして混入させていない。
- Figure / Table / Notesが依頼に関係する場合、それらもOriginalで確認している。
- Original取得不能時は制約を明示している。

**「登録資料を元に」はCanonical Google Drive Originalへの直接Groundingを省略できない契約である。**
