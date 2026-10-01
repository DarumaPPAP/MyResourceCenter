# Shader Variants

> Variant爆発を減らす問題と、必要VariantがPlayerで欠落する問題を分離する。Keywordの用途、Runtime切替、Asset配信経路、Pass、Target Platformを証拠として管理する。

- Knowledge ID: `rendering.shader_variants`
- Evidence maturity: **High**
- Context: Strict Variant aware / Build evidence required
- Primary resources: `DRIVE-VARIANT-POLICY`, `DRIVE-RENDERING-STANDARDS`, `RES-20260726-001`

---
## Core principle

> 削減と保持は同時に設計する。 Variant数だけを減らしても、Runtime Keyword、Addressables、RendererFeature用Pass、Motion Vector／Depth／Shadowが欠落すれば製品品質は下がる。

Pragma行の選択肢は直積で増える。4選択×3選択×2選択だけでも理論上24通りとなり、Pass、Platform、URP Keyword、Built-in Keywordがさらに掛かる。

## Keyword classification

| 分類 | 決定時点 | 基本方針 |
| --- | --- | --- |
| Compile-time固定 | Build Target、Pipeline、Feature有無 | 未使用組合せのStrip候補。ただしPlatform Profileを分離。 |
| Material固定 | Material Asset | `shader_feature_local`候補。Runtime変更がないことを確認。 |
| Runtime切替 | Script、Animation、Volume、Quality | 必要Variantを必ずBuildへ残し、切替Testを持つ。 |
| Pass限定 | Vertex／Fragment／Computeの特定Stage | Backend対応を確認してStage suffixを検討。 |

## Reduction order

1. URP Assetで未使用Featureを無効化する。
2. 不要Passを削除する。
3. Global KeywordをLocal化する。
4. Backend対応を確認しStage限定する。
5. Material固定とRuntime切替を分離する。
6. 相互排他的Keywordを一つのGroupへ統合する。
7. `IPreprocessShaders`で証拠ベースStripを行う。
8. SVCまたは明示経路で必要Variantを保持する。

> Keyword名の置換や multi\_compile → shader\_feature 変更は、Runtime使用実態、Addressables、Remote Content、Quality切替を確認してから行う。

## Strict Variant boundary

### Editor success is not Player proof

EditorにはVariant fallbackや別経路が存在し得る。Development／Release PlayerとTarget Graphics APIで確認する。

### Scene-only discovery is incomplete

Addressables、AssetBundle、Resources、Runtime生成Material、Scene外Materialを列挙する。

### RendererFeature dependencies

Outline、Depth、Motion Vector、Shadow、Metaなど、RendererFeatureが要求するPassとKeyword組合せを保持する。

### SVC memory is not free

必要組合せを無制限にSVCへ詰めず、Platform／Feature単位で分割し、メモリとWarmupを計測する。

## Audit fields

```
keyword:
name:
scope: global | local
pragma: multi_compile | shader_feature
stage: all | vertex | fragment | compute
owner: pipeline | material | runtime | pass
runtime_writers: []
materials: []
addressable_sources: []
required_passes: []
strip_rule:
retention_evidence:
strict_variant_test:
```

## Failure signatures

### Editor OK／実機だけPass欠落

Strict Variant、ShaderTag／LightMode、SVC、RendererFeature参照Pass、Runtime Keywordを確認。

### Build時間・容量が急増

新規PassとKeyword直積、URP Asset Feature、Global Keyword、Platform組合せを比較。

### Addressablesロード後だけピンク

Scene内Materialを根拠にStripしていないか、Remote Contentの保持経路を確認。

### Quality切替後だけ見た目が変

Runtime切替KeywordをMaterial固定として扱っていないか確認。

### Outline／Motion Vectorだけ消える

Forward Pass以外の必要PassがStrip禁止リスト・SVC・Build Testに含まれるか確認。

## Build validation

| Gate | 確認内容 |
| --- | --- |
| Static audit | Keyword、Pragma、Pass、Material、Runtime writer、配信経路のInventory。 |
| Compile log | Shader別・Pass別・Platform別の入力／出力Variant数。 |
| Development Player | Runtime切替、Addressables、Scene外Material、RendererFeature Pass。 |
| Release Player | Strict Variant、Strip最終結果、Warmup、Memory。 |
| Target device | Graphics API、Driver、Pass表示、Fallback不在を確認。 |

## Primary sources

### Drive: VARIANT\_POLICY.md

Keyword分類、直積、削減順、Strip禁止、Build検証の正本。

### Drive: RENDERING\_STANDARDS.md

Variant削減と欠落防止の分離、Strict Variant、外部Shader契約。

### Drive: unity-shader-variant-governor / Shader Review Gate

監査Agent、Report、Runtime Evidenceの運用構造。

### RES-20260726-001

モバイル実機でのSVCメモリやPlatform固有Shader問題を含む事例。
