---
name: registered-source-grounding
description: MyResourceCenterへ登録済みの資料を元に要約・設計・実装・問題作成・比較・分析・回答等を行うとき、Derived ArtifactではなくOriginal Sourceを必ず直接参照してGroundingする。
---

# registered-source-grounding

## Purpose

ユーザーがMyResourceCenterへ登録した資料を根拠として何かを依頼した場合、**Original Sourceを必ず直接参照する**。

Markdown、Portal HTML、Evidence、Generated Skill、Catalog description、過去の要約は検索・Navigation補助には使えるが、Original Sourceの代替Evidenceにはしない。

## Trigger

次のような依頼では、このSkillを必ず適用する。

- 「登録した資料を元に〜して」
- 「この資料を参考に〜して」
- 「前に登録した○○から〜」
- 「MyResourceCenterの資料を使って〜」
- 「この講演資料に沿って〜」
- 「この資料から問題を作って」
- 「この資料を要約 / 分析 / 比較して」
- 「この資料を元にUnity実装案を作って」
- 登録済みSourceを根拠として、設計・判断・説明・コード・資料・問題等を生成する依頼

明示的に「資料を元に」と言われていなくても、特定の登録資料を根拠として使うことが依頼の成立条件なら適用する。

## Mandatory source hierarchy

利用時のEvidence優先順位を固定する。

```text
1. Original Source
2. Original Source内のSpeaker Notes / Appendix / Figure / Table / Code
3. Evidence Ledger
4. Japanese Derived Knowledge Note
5. Portal HTML
6. Generated Skill / Summary / Catalog description
```

**1を取得できる限り、3〜6だけで回答を完結してはいけない。**

## Required procedure

1. Catalog / Registry / filename / titleから対象Originalを特定する。
2. Original Sourceの実体またはCanonical Original URLを開く。
3. 依頼に関係するPage / Slide / SectionをOriginal上で確認する。
4. PPTXでSpeaker Notesが存在する場合、依頼に関係するNotesも確認する。
5. Figure / Screenshot / Graph / Tableが意味を持つ場合、視覚情報もOriginal上で確認する。
6. Derived Markdown / HTML / SkillはNavigation、検索、既知のSource range特定に利用してよい。
7. 最終成果物はOriginalが実際に支える内容をSource-derivedとして扱う。
8. Originalにない補完を行う場合は、ユーザーが外部調査・推論・拡張を求めた場合に限り、Source由来と明確に分離する。

## Japanese route

Japanese Originalでは、原則として `sources/Japanese/` のOriginalを直接読む。

- Derived Markdownを作ることを前提にしない。
- Original PDF / PPTXがHuman-readableな正本。
- Catalog descriptionだけから内容を推測しない。

## English route

English Sourceでは日本語Derived Noteが存在していても、**Original English Sourceを必ず併読する。**

```text
English Original  ← mandatory grounding
      +
Japanese Derived Note ← navigation / translation aid
      ↓
Task output
```

日本語Noteだけを読んで「Originalを参照した」と扱ってはいけない。

## Generated Skill boundary

Generated Skillは高速なKnowledge lookupには使えるが、ユーザーが特定登録資料を根拠として要求した場合はRuntimeでOriginalへ戻る。

```text
Generated Skill
   ↓ locate source / relevant range
Original Source
   ↓ verify
Answer / Design / Code / Quiz / Summary
```

Generated Skillの記述とOriginalが矛盾する場合、Originalを優先し、Derived側の不整合として扱う。

## Unsupported / inaccessible source

Original Sourceが削除・破損・権限不足・取得不能の場合:

- Derived ArtifactだけをOriginalとして扱わない。
- Original-groundedであると主張しない。
- 取得不能であることを明示する。
- ユーザーがDerivedのみで続行するよう明示した場合に限り、その制約を明示して続行する。

## External knowledge boundary

ユーザーが「調査して」「最新情報と比較して」「発展させて」等を要求した場合は外部情報を追加してよい。

ただし成果物内では最低限、次を区別する。

- `Source-derived`: Original Sourceが直接支える内容
- `Inference`: Sourceからの推論
- `External`: Web / 他資料 / 一般知識による補完

外部情報でOriginalの記述を黙って修正・置換・正規化しない。

## Acceptance

- 特定登録資料を根拠にする依頼でOriginal Sourceを実際に開いている。
- Derived Markdown / HTML / Generated Skillだけで回答していない。
- Japanese資料はOriginal-firstで参照している。
- English資料も日本語Derived Noteだけで済ませずOriginalを確認している。
- Sourceにない情報をSource Factとして混入させていない。
- Originalが取得不能なら、その制約を明示している。
- Figure / Table / Notesが依頼に関係する場合、それらも確認している。

**「登録資料を元に」は、Original Source groundingを省略できない明示契約として扱う。**
