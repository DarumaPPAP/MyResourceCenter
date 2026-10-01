# UI Composition

> UIをTemporal処理、Render Scale、Post Processから分離し、最終解像度で安定表示するための合成契約。Camera Stackを前提にせず、Color・Depth・Jitter・HDR・入力系を明示する。

- Knowledge ID: `rendering.ui_composition`
- Evidence maturity: **Medium**
- Context: STP / Upscale aware
- Primary resources: `RES-20260714-001`, `RES-20260726-001`

---
## Source-derived facts

- STPはRenderGraphとColor／Depth／Normal／Motion Vectorを使用し、STP後はRender Scaleが1へ戻る。後段描画では低解像度DepthとのSize不一致やJitter除去が課題になる。
- 学園アイドルマスターの公開描画順では、TAA、Post Process、FSR Upscaling、Diffusionの後にUIを配置している。
- 同資料ではUIを専用CameraでHDR Textureへ描き、Monitor、Emission Mesh、Decal Lightを同一Textureから駆動する別用途も示されている。最終画面UIとScene内共有Textureは同じ「UI」という名前でも契約が異なる。

## Composition order

1. **3D render**内部解像度、Depth、Motion Vector。
2. **Temporal**TAA／STP Resolve。
3. **Post**DOF、Motion Blur、Bloom等。
4. **Upscale**最終Display解像度へ。
5. **Late UI**非Jitter、フル解像度でAlpha Composite。
6. **Output**Color Space／HDR出力を確定。

> UIをTemporal前へ置くと文字・細線がぼけ、UIをPost前へ置くとBloom／DOF／Color Gradingの影響を受ける。意図がある場合以外は最終合成を標準とする。

## Implementation contract

| 領域 | 必須事項 | 典型的な事故 |
| --- | --- | --- |
| Resolution | 3D内部解像度とUI最終解像度を分け、Viewport／Scaleを記録。 | UIが低解像度化、座標ずれ。 |
| Jitter | UI Camera／Projectionは非Jitter。3D Depth再利用時は座標変換を明示。 | 文字の微振動、外周点滅。 |
| Color | HDR／SDR、Linear／Gamma、Premultiplied Alpha、Tonemap前後を固定。 | 黒縁、白化、色差、Alpha fringe。 |
| Depth | UIが3D Depthを必要とするか、Full-resolution Depthを再生成するかを選択。 | 低解像度DepthとのSize不一致。 |
| Sorting | Canvas、Sorting Layer、Render Layer、Material Queueの責務を分離。 | 一部UIだけ前後逆転。 |
| Input | 表示用CameraとEvent／Raycast用Cameraの関係を明示。 | 見えるがクリックできない、座標不一致。 |

## Two different UI products

### Final Screen UI

HUD、字幕、メニュー。最終解像度、非Jitter、Post非適用を主目的とする。

### Scene-driven UI Texture

Monitor、Stage Screen、Emission、Decal Lightの入力。HDR、更新頻度、Mipmap、Material sampling、Scene lightingとの同期が主目的となる。

## Failure signatures

### 外周が点滅

Jittered UV、History border、Alpha Restore、RenderGraph Global State、非整数Scaleを確認。

### UIが眠い

Temporal／Upscale前に描画されていないか、RenderTexture Filterと解像度を確認。

### 黒縁／半透明色が変

Straight／Premultiplied Alpha、Color Space、Tonemap前後、Composite Shaderを確認。

### 二重描画で重い

追加CameraがScene全体を再Culling／再描画していないか、UI対象だけへ限定できているか確認。

### Depth付きUIがずれる

Depth Texture解像度、Projection、Jitter除去、Reconstruction座標を確認。

## Validation

1. 3D Render Scaleを複数値に変え、UI Pixel密度が一定か。
2. TAA／STP ON/OFF、Camera静止／移動でUIが揺れないか。
3. HDR／SDR、Linear／Gamma、Alpha端を比較したか。
4. Text、細線、半透明Panel、Mask、TMP、Particle UIを確認したか。
5. Depth不要／必要の両経路を分離したか。
6. 入力座標と表示座標を複数Aspectで確認したか。
7. Camera追加によるCulling、DrawCall、Memory増加を計測したか。

## Primary sources

### RES-20260714-001 — Unity 6 STP

STP後描画、Render Scale復帰、Depth Size不一致、Jitter除去の課題。

### RES-20260726-001 — 学園アイドルマスター

TAA／Post／FSR後のUI順序と、Scene内Monitor等を駆動するHDR UI Textureの事例。

### Drive: RENDERING\_STANDARDS.md

Resource ownership、Intermediate Texture、Fullscreen Pass、Temporal precision、Validation。
