# Character Rendering

> Characterの魅力を、Model密度だけでなく専用Lighting、Lamp/Def texture、Reflection、Decal、Skinning、Outline、Temporal安定性、Camera距離の統合として設計する。

- Knowledge ID: `rendering.character_rendering`
- Evidence maturity: **High**
- Context: Stylized mobile character sources
- Primary resources: `RES-20260714-002`, `RES-20260714-003`, `RES-20260714-004`, `RES-20260714-005`, `RES-20260714-007`, `RES-20260726-001`

---
## Source-derived facts

- 学園アイドルマスター関連資料は約6万Polygon、複数Light、CubeMapとLamp Map、RGBA packing、GraphicsBufferを用いた独自Skinning等を紹介する。
- Mobile PipelineではCharacterをForwardで描画し、背景Deferred完了後のGBufferをMotion Vector・Depth・Material IDへ再利用する。
- Character専用Light、Rim、Decal Light、表情Decal、Material IDによるTemporal制御を組み合わせる。
- IDOLY PRIDE事例は既存作品へ異なるCharacterを馴染ませるLook調整と演出の必要性を示す。

## Quality layers

1. **Model**Silhouette、Topology、Bone、Vertex data。
2. **Material**Base、Lamp/Def、Specular、Rim、Skin。
3. **Lighting**Scene lightとCharacter専用lightを分離。
4. **Motion**Skinning、Previous deformation、Outline。
5. **Presentation**Camera、DOF、Reflection、Post。

## Implementation contract

| 領域 | 必須 | 禁止 |
| --- | --- | --- |
| Shader data | Texture packingと意味をDocument化。 | 空きChannelへ無秩序追加。 |
| Lighting | Scene/Character/Decal lightの役割と上限。 | 魅力不足をLight数だけで補う。 |
| Animation | Current/Previous deformationとMotion Vector。 | Forward本体だけ対応。 |
| Temporal | Hair、Eyeline、Highlight、OutlineをTest。 | Sharpenだけで細部を復元。 |

## Failure signatures

### 顔が平坦

Lamp/Def、Key/Fill/Rim、Normal、Exposureの役割を分離。

### 髪がちらつく

Specular stability、Alpha/coverage、Motion Vector、TAAを確認。

### 背景には馴染むが魅力がない

Character専用LightとArt directionをScene Lightingから独立評価。

## Validation

顔Close-up、全身、Dance motion、Backlight、Low light、Reflection、複数衣装を固定Cameraで比較し、Visual reviewとGPU/CPU/Memoryを記録する。

## Primary resources

RES-20260714-002 / 003 / 004 / 005 / 007、RES-20260726-001
