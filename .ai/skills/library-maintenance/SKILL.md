# library-maintenance

## Required policy

最初に `.ai/skills/resource-center-governance/SKILL.md` を適用する。

## Purpose

MyResourceCenterをCatalog / Knowledge / Presentation metadata / Evidence / Skillsの管理Repositoryとして維持し、Original Source of TruthとDerived Artifactの責務を混在させない。

## Responsibility boundary

- Google Drive `/Sources`: Canonical Original Source。
- `MyResourceCenter`: Catalog、Japanese / English Presentation Registry、Evidence、Skills、Validation、Legacy mirror。
- `MyResourceCenter-Portal`: Human向けHTML / CSS / JS / GitHub Pages。
- `Unity-Knowledge-Products`: OriginalをUnity実装Contextへ変換した派生Knowledge。

## Canonical document model

```text
Google Drive /Sources   ← all original documents / AI Source of Truth
catalog/                ← identity / routing / storage metadata
sources/Japanese/       ← Japanese presentation pointers
sources/English/        ← English→Japanese HTML deployment records
sources/evidence/       ← English rebuild QA / traceability
sources/markdown/       ← Legacy / optional build intermediate
sources/Original/       ← Legacy Git binary mirror only
```

Originalの保存先をSource languageやファイルサイズで分けない。

## Japanese presentation

日本語資料はCanonical Drive Originalを直接Humanへ見せる。HTML / Markdown / FigureをDefault再生成しない。

## English presentation

English OriginalはCanonical Drive Originalを正本に保ったまま、Source-faithful Japanese rebuild → Portal HTML deploy + read-back → English Registryの順で管理する。

## Registered source reuse contract

ユーザーが登録済み資料を根拠に何かを依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を適用する。

Catalog / Registry / Portal HTML / Generated Skill / GitHub Legacy mirrorはNavigationに使ってよいが、最終根拠はCanonical Google Drive Original。

## Rules

1. `catalog/*.json` をIndexとして使う。
2. AI factual groundingはCanonical Drive Originalへ戻る。
3. `sources/Japanese/` / `sources/English/` にOriginal binaryを置かない。
4. Portal HTMLをSource of Truthにしない。
5. English HTML / assetsは `MyResourceCenter-Portal/documents/English/<slug>/` へDeployする。
6. generated / reconstructed visualは `knowledge-figure-design` を通す。
7. Original / Presentation / Evidence / Generated SkillのrelationをCatalogで追跡する。
8. Original取得不能は `BLOCKED_ORIGINAL_UNREADABLE` とし、Derivedで代替完了しない。
9. Original本文を確認できないLanguageは `LANGUAGE_UNVERIFIED`。
10. Tool / Connector制約だけを理由にCanonical Storageを変更しない。
11. GitHub `sources/Original/` のLegacy mirrorをCanonicalへ昇格しない。
12. Canonical Storage / Routingを変える場合はユーザー自身の明示的なArchitecture変更指示を必要とする。

## Source hierarchy

```text
Google Drive Original              ← factual truth / AI grounding
├─ Evidence                        ← QA / traceability
├─ Japanese Presentation Pointer   ← Human navigation
├─ English Japanese Portal HTML    ← Human presentation
└─ Generated Agent Skill           ← compressed AI aid
```

## Validation

- `tools/validate_library.py`
- `tools/validate_skill_contracts.py`
- Drive file ID / canonical URL / source language / registry relation確認
- Japanese pointerのDrive Original link確認
- English deployment recordとPortal pathの一致確認
- Governance invariantとの矛盾確認
