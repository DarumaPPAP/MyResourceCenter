# library-maintenance

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

MyResourceCenterをprivate Source of Truthとして維持し、Original / Catalog / Presentation Registry / Evidence / Skillsの責務を混在させない。

Tool / Connector制約をArchitecture変更理由にしない。

## Responsibility boundary

- `MyResourceCenter`: Original Source、Catalog、Japanese / English Presentation Registry、Evidence、Skills、Validation。
- `MyResourceCenter-Portal`: Human向けHTML / CSS / JS / GitHub Pages。English日本語Presentationの実体を配置する。
- `Unity-Knowledge-Products`: OriginalをUnity実装Contextへ変換した派生Knowledge。

## Canonical document model

```text
sources/Original/        ← all original documents / AI Source of Truth
sources/Japanese/        ← Japanese presentation pointers only
sources/English/         ← English→Japanese HTML deployment records only
sources/evidence/        ← English rebuild QA / traceability
sources/markdown/        ← Legacy / optional build intermediate
```

Large binaryはGit LFS管理でよい。LFS pointerはOriginal本文ではない。

Originalの保存先をSource languageで分けない。

## Japanese presentation

日本語資料はOriginalを直接Humanへ見せる。

```text
Original
  ↓
Japanese Registry
  ↓
Portal action: open-original
```

- HTML本文をDefault再生成しない。
- Markdown本文をDefault再生成しない。
- FigureをDefault再生成しない。
- Pointer / Catalog / Portal direct linkだけを維持する。

## English presentation

英語資料はHuman向けに日本語HTMLへ再構築する。

```text
Original English
  ↓
Source-faithful Japanese rebuild
  ↓
knowledge-figure-design when needed
  ↓
Portal HTML deploy + read-back
  ↓
English Registry
```

Final Human artifactはPortal HTML。Markdownは新規正本にしない。

EnglishはHTML Deploy / QA / Registry syncまで終わらない限り `DONE_JAPANESE_PRESENTATION` にしない。

## Registered source reuse contract

ユーザーが登録済み資料を根拠に何かを依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を必ず適用する。

Catalog / Japanese Registry / English Registry / Portal HTML / Generated SkillはNavigationに使ってよいが、最終根拠は `sources/Original/` の実体Original binary。

## Rules

1. AIは `catalog/*.json` をIndexとして使う。
2. AI factual groundingは `sources/Original/` の実体Originalへ戻る。
3. `sources/Japanese/` にOriginal binaryを置かない。
4. `sources/English/` にOriginal binaryを置かない。
5. Portal HTMLをMyResourceCenterのSource of Truthにしない。
6. English HTML / assetsは `MyResourceCenter-Portal/documents/English/<slug>/` へDeployする。
7. generated / reconstructed visualは `knowledge-figure-design` を通す。
8. Website登録は既存Website Catalogを正本として維持する。
9. Original / Presentation / Evidence / Generated SkillのrelationをCatalogで追跡する。
10. ユーザーが `sources/Original/` へ追加したOriginalを勝手に移動・改名・再圧縮・再エンコードしない。
11. Git LFS pointerしか取得できない場合は `BLOCKED_ORIGINAL_UNREADABLE` とし、Derivedで代替完了しない。
12. Original本文を確認できないLanguageは `LANGUAGE_UNVERIFIED` とし、Filename推測で分類しない。
13. Tool / Connector制約だけを理由にCanonical StorageをGoogle Drive等へ変更しない。
14. Portalへprivate metadata / Evidence内部情報をそのまま公開しない。
15. Source RegistryにはUnity固有の採用判断を入れない。
16. 一時workflow / migration helperは作業完了後に残さない。
17. Canonical Storage / Routingを変える場合はユーザー自身の明示的なArchitecture変更指示を必要とする。

## Source hierarchy

```text
Original Binary                    ← factual truth / AI grounding
├─ Evidence                        ← QA / traceability
├─ Japanese Presentation Pointer   ← Human navigation
├─ English Japanese Portal HTML    ← Human presentation
└─ Generated Agent Skill           ← compressed AI aid
```

Originalと矛盾するDerived / PresentationはOriginalを優先し、不整合として修正対象にする。

## Validation

- `tools/validate_library.py`
- `tools/validate_skill_contracts.py`
- Original path / source language / registry relation確認
- Japanese pointerのOriginal link確認
- English deployment recordとPortal pathの一致確認
- generated visual provenance確認
- Portal公開物へのprivate情報混入確認
- Governance invariantとの矛盾確認
