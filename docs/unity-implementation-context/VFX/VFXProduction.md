# VFX Production & Readability

> VFXを派手さだけで評価せず、情報優先度、Platform負荷、素材再利用性、Artist調整可能性、IPらしさを同じProduction contractへ入れる。

- Knowledge ID: `vfx.production_and_readability`
- Evidence maturity: **High**
- Context: Procedural assets + battle readability
- Primary resources: `RES-20260724-005`, `RES-20260724-015`, `RES-20260717-002`, `RES-20260714-008`

---
## Source-derived facts

- Substance Designer資料は全階調の利用、不要余白削減、Custom node、参照関係、GeneratorによるTexture variationを「使いやすい素材」の条件として示す。
- Bifrost資料は最小頂点、UV shear、頂点Alphaで端を抜く、Property単位のLoop、Maya標準機能との連携を扱う。
- 俯瞰型Battle VFX資料は派手さと遊びやすさを両立するため、画面情報整理、完成形の明確化、負荷対応を三本柱とする。
- Character位置、Hit通知、Attack range等のGameplay情報をVFXが隠す場合、Silhouette、表示対象、尺、描画順、Category共通化で整理する。

## Reusable asset contract

| Asset | 必須 | 避ける |
| --- | --- | --- |
| Texture | Histogram、Tile、余白、Channel、用途をMetadata化。 | 見た目だけでLibrary登録。 |
| Mesh | 最小頂点、UV/Vertex Color、Bounds、Pivot。 | Shaderで代替できる変形へ過剰頂点。 |
| Generator | Version、Seed、Dependency、出力Preset。 | 相対Path切れ、Identifier変更。 |
| Library | Preview、Search tag、License、Platform budget。 | 同一素材の重複生成。 |

## Battle readability contract

- Gameplay情報と見栄え情報のPriorityを先に決める。
- Hit effectは「お知らせ」としてCategory、尺、対象、Draw orderを統一する。
- Character silhouetteはVFX part単位で制御し、半透明全体へ一律適用しない。
- Skill levelのInflationは完成形・上限・Platform別CostをVisual guideで固定する。

## Failure signatures

### 何が起きたか分からない

Hit、Range、Character位置の優先順位と表示時間を確認。

### Artistごとに品質が違う

完成形、素材Library、Shader preset、負荷Budget不足。

### 低性能機だけ破綻

Overdraw、Particle count、Texture、Distortion、Bloom、透明解像度を段階化。

## Validation

4対4混戦、Camera距離、背景明暗、各PlatformでGameplay認識時間、Overdraw、GPU Time、Memory、Artist調整工数を確認する。

## Primary resources

RES-20260724-005、RES-20260724-015、RES-20260717-002、RES-20260714-008
