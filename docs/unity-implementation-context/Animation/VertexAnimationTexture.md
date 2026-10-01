# Vertex Animation Texture

> VATを万能高速化ではなく、CPU Animation更新・Renderer分割・GPU頂点再計算・Texture Memory・制作Pipelineの交換として判断する。

- Knowledge ID: `animation.vertex_animation_texture`
- Evidence maturity: **High**
- Context: Unity 6000.3 / Pixel 8a case
- Primary resources: `RES-20260724-008`

---
## Source-derived facts

- VATはAnimationをTextureへ焼き、GPUで頂点変形する。専用Assetが必要で、頂点数と時間に応じTextureが肥大化し、精度上圧縮と相性が悪い。
- Houdini VAT ROPはSoft-body、Rigid-body、Dynamic Remeshing、Particle Sprites等のModeを持つ。
- Pixel 8a、Unity 6000.3.2f1、85209頂点・1315破片の比較では、CPU時間とGPU MemoryはVAT、GPU時間はSkinが有利だった。
- VATは各描画Passで頂点計算を繰り返すため、Pass数がGPU損益を大きく左右する。
- 組織導入にはHLSLを参照する簡潔なShader Graphと、.vatmeta等によるImport自動化が必要とされた。

## FBX / Skin / VAT

| 方式 | CPU | GPU | Memory/運用 |
| --- | --- | --- | --- |
| 破片FBX | Renderer/Draw管理が高い。 | 命令分割が多い。 | 単純だがObject数が増える。 |
| Skin | Bone更新あり。 | 変形結果をPassで再利用しやすい。 | Bone/Vertex buffer。 |
| VAT | Animation更新をGPUへ移行。 | PassごとにTexture sampleと変形。 | Texture、専用Import、Shader。 |

## Production contract

- Houdini version、VAT mode、Texture Format、Import setting、Shader versionを一組で管理。
- Asset間参照をMetadataから自動解決し、手作業のMaterial設定を減らす。
- Shadow、Depth、Motion Vector、Outline等の全PassでVAT変形を共有する設計を検討。
- Animator機能、Blend、Event、Runtime controlが必要な対象へ無条件採用しない。

## Failure signatures

### GPUがSkinより遅い

描画Pass数、Texture sample、頂点数、Instancing、Cacheを確認。

### 形が崩れる

Import Format、Texture filtering、Vertex ID、Bounds、Precisionを確認。

### 運用されない

Houdini/Shader知識、Import自動化、Preset、Document不足。

## Validation

同一AssetをFBX/Skin/VATでObject数とPass数別に比較し、CPU Main、GPU、Memory、Build size、Import時間、Artist操作数を記録する。

## Primary resource

RES-20260724-008
