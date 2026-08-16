---
name: registered-source-grounding
description: MyResourceCenter登録資料を根拠に要約・設計・実装・問題作成・比較・分析・回答等を行うとき、`sources/Original/` の実体Original binaryだけを一次Evidenceとして直接参照する。
---

# registered-source-grounding

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

ユーザーがMyResourceCenterへ登録した資料を根拠として何かを依頼した場合、**AIの一次参照先を `sources/Original/` の実体Original binaryへ固定する。**

Catalog、Japanese Pointer、English日本語HTML、Evidence、Generated Skill、Markdown、過去要約、外部CopyはNavigation / verification aidには使えるがOriginal Sourceの代替Evidenceにはしない。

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
- 特定登録資料を根拠として成果物を生成する依頼

## Canonical source hierarchy

```text
1. sources/Original/<original> actual binary  ← mandatory Source of Truth
2. Original内のSpeaker Notes / Appendix / Figure / Table / Code
3. Evidence Ledger                           ← verification aid
4. Japanese / English Registry               ← navigation only
5. Portal HTML                               ← human presentation only
6. Markdown / Generated Skill / Summary      ← derived aid only
7. External copy / legacy metadata           ← provenance only
```

**1を取得できない状態で3〜7だけを読んでもOriginal-grounded完了にしない。**

## Required procedure

1. Catalog / Registry / title / filenameから対象Documentを特定する。
2. `originalPath` を解決し、`sources/Original/` のCanonical Originalを特定する。
3. Git LFS管理ならPointerか実体Binaryかを判別する。
4. 実体Binaryをmaterializeできる環境ではOriginalを直接取得する。
5. 可能ならLFS OID / size / source hashと取得Binary identityを照合する。
6. 依頼に関係するPage / Slide / SectionをOriginal上で確認する。
7. PPTXでSpeaker Notesが関係する場合はNotesも確認する。
8. Figure / Screenshot / Graph / Tableが意味を持つ場合はOriginalの視覚情報も確認する。
9. Derived ArtifactはRelevant range特定や理解補助にのみ使う。
10. 最終成果物ではOriginalが実際に支える内容だけをSource-derivedとして扱う。

## Git LFS rule

Git LFS pointerは例えば次のようなmetadataを持つが、これはOriginal本文ではない。

```text
version https://git-lfs.github.com/spec/v1
oid sha256:...
size ...
```

Pointerしか取得できない環境では:

```text
BLOCKED_ORIGINAL_UNREADABLE
```

とする。

禁止:

- PointerをPDF / PPTX本文として読む
- Pointerしかないのに資料確認済みと主張する
- Markdown / Portal HTMLをOriginal代替にしてGateを閉じる
- Connector制約を理由にCanonical StorageをDrive等へ変更する

Local clone / Local Agentで `git lfs pull` 等により実体がmaterialize済みなら、そのWorking Tree上のOriginalを直接参照してよい。

## Japanese presentation boundary

```text
Portal / Japanese Registry
      ↓ locate
GitHub Original binary
      ↓ verify
Task output
```

## English presentation boundary

English由来の日本語HTMLがPortalに存在していても、AIはHTMLを一次資料として使わない。

```text
Portal Japanese HTML
      ↓ locate / comprehension aid only
GitHub English Original binary
      ↓ mandatory grounding
Task output
```

翻訳HTMLに誤り・省略・解釈差があった場合はOriginalを優先する。

## Generated Skill boundary

```text
Generated Skill
   ↓ locate source / range
GitHub Original binary
   ↓ verify
Answer / Design / Code / Quiz / Summary
```

## Unsupported / inaccessible source

Originalが削除・破損・LFS object取得不能・権限不足等の場合:

- Portal HTMLやDerived ArtifactをOriginal扱いしない。
- Original-groundedであると主張しない。
- `BLOCKED_ORIGINAL_UNREADABLE` を明示する。
- Canonical Storageを変更しない。
- ユーザーがDerivedのみで続行するよう明示した場合に限り、`Derived-only / not Original-grounded` と明記して続行する。

## External knowledge boundary

ユーザーが「調査して」「最新情報と比較して」「発展させて」等を要求した場合は外部情報を追加してよい。

- `Source-derived`: Original Sourceが直接支える内容
- `Inference`: Originalからの推論
- `External`: Web / 他資料 / 一般知識による補完

外部情報でOriginalの記述を黙って置換しない。

## Acceptance

- 特定登録資料を根拠にする依頼でCanonical Original binaryを実際に開いている
- LFS pointer / Portal / Markdown / Generated Skillだけで回答していない
- Originalにない情報をSource Factとして混入させていない
- Figure / Table / Notesが依頼に関係する場合、それらもOriginalで確認している
- Original取得不能時はBlockedとして扱い、Storage policyを変更していない

**「登録資料を元に」は `sources/Original/` の実体Originalへの直接Groundingを省略できない契約である。**
