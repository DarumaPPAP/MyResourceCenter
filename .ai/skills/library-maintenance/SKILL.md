# library-maintenance

## Purpose
MyResourceCenterをprivate Source of Truthとして維持し、Original / Catalog / Presentation Registry / Evidence / Skillsの責務を混在させない。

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

- HTML本文を再生成しない。
- Markdown本文を再生成しない。
- Figureを再生成しない。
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
Portal HTML deploy
  ↓
English Registry
```

Final Human artifactはPortal HTML。Markdownは新規正本にしない。

## Registered source reuse contract

ユーザーが登録済み資料を根拠に何かを依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を必ず適用する。

Catalog / Japanese Registry / English Registry / Portal HTML / Generated SkillはNavigationに使ってよいが、最終根拠は `sources/Original/` のOriginal。

## Rules

1. AIは `catalog/*.json` をIndexとして使う。
2. AI factual groundingは `sources/Original/` またはCatalogが指すCanonical Originalへ戻る。
3. `sources/Japanese/` にOriginal binaryを置かない。
4. `sources/English/` にOriginal binaryを置かない。
5. Portal HTMLをMyResourceCenterのSource of Truthにしない。
6. English HTML / assetsは `MyResourceCenter-Portal/documents/English/<slug>/` へDeployする。
7. generated / reconstructed visualは `knowledge-figure-design` を通す。
8. Website登録は既存Website Catalogを正本として維持する。
9. Original / Presentation / Evidence / Generated SkillのrelationをCatalogで追跡する。
10. ユーザーが `sources/Original/` へ直接追加したOriginalを勝手に移動・改名・再圧縮・再エンコードしない。
11. 既存Legacy Originalは明示Migrationまで勝手に移動しない。
12. GitHub制約で格納不能なOriginalはCanonical external locationをCatalogに保持する。
13. Portalへprivate metadata / Evidence内部情報をそのまま公開しない。
14. Source RegistryにはUnity固有の採用判断を入れない。
15. 一時workflow / migration helperは作業完了後に残さない。

## Source hierarchy

```text
Original Source                    ← factual truth / AI grounding
├─ Evidence                        ← QA / traceability
├─ Japanese Presentation Pointer   ← Human navigation
├─ English Japanese Portal HTML    ← Human presentation
└─ Generated Agent Skill           ← compressed AI aid
```

Originalと矛盾するDerived / PresentationはOriginalを優先し、不整合として修正対象にする。

## Validation

- `tools/validate_library.py`
- Original path / source language / registry relation確認
- Japanese pointerのOriginal link確認
- English deployment recordとPortal pathの一致確認
- generated visual provenance確認
- Portal公開物へのprivate情報混入確認
