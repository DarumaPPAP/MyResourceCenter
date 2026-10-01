# Outline Rendering

> Outlineを「本体の後にもう一度描く」だけで済ませず、対象選別、頂点拡張、Depth、Render State、Motion Vector、Shader Variant、Temporal合成まで含む外部描画契約として管理する。

- Knowledge ID: `rendering.outline_rendering`
- Evidence maturity: **Medium**
- Context: Standards-derived / Specific algorithm evidence pending
- Primary resources: `DRIVE-RENDERING-STANDARDS`, `RES-20260716-001`, `RES-20260716-005`

---
> Evidence gap: DriveにはOutline専用アルゴリズムの一次資料がまだ少ない。本ページはRendering Standards、Motion Vector／TAA資料、Shader Variant規約から確定できる実装境界を中心にする。

## Core risks

### Pass proliferation

追加PassはDraw Call、SetPass、Variant、Build時間、Render順、帯域を増やす。ShaderへLightMode Passを継ぎ足す前にRendererList、Layer、Queue、ShaderTagで選別できるか確認する。

### External contract

Pass名、LightMode、Cull、ZWrite、ZTest、Blend、Stencil、CBUFFER、Keywordを公開契約として固定する。

### Temporal mismatch

本体ForwardがMotion Vector対応でも、拡張頂点を使うOutlineの速度は別途確認が必要。

### Strict Variant

Editorで表示できてもPlayerでOutline PassのVariantがStripされる可能性がある。

## Implementation contract

| 領域 | 必須事項 | 禁止 |
| --- | --- | --- |
| Selection | Layer、RenderQueue、ShaderTag、RendererList、Material Flagのいずれで対象を限定するか明示。 | 全Opaqueを無条件再描画。 |
| Geometry | Object／World／View spaceのどこで拡張するか、Skinned／Scale／Perspective影響を定義。 | 非一様Scaleや負Scaleを未検証で扱う。 |
| Depth | ZWrite、ZTest、Depth Bias、前面／背面Cull、透過時の挙動を固定。 | 見た目修正のためGlobal Stateを場当たり変更。 |
| Material | `UnityPerMaterial` CBUFFERをPass間で一致させ、Property／Keyword互換を保持。 | Global Propertyへ逃がしてSRP Batcher問題を隠す。 |
| Motion | Outline頂点のCurrent／Previous Positionを同じ拡張規則で生成し、Motion Vector Coverageを可視化。 | 本体のObject Motionを流用して完了扱い。 |
| Variant | Player、Strict Variant、Runtime Keyword、RendererFeature参照PassをBuildで確認。 | Editor Scene内Materialだけを根拠にStrip。 |

## Design decision flow

1. **1. Visual intent**線幅、距離変化、色、遮蔽、透明時の要否。
2. **2. Selection**対象をLayer／Queue／Tag／Materialで限定。
3. **3. Geometry**頂点拡張とSkinned／Scaleを定義。
4. **4. Render state**Cull、Depth、Blend、Stencilを固定。
5. **5. Temporal**Motion VectorとTAA適用を検証。
6. **6. Build**Strict Variant Playerで確認。

### OutlineとTransparent

透明MaterialにOutlineを表示しない設計なら、ShaderGUIの表示切替だけでなく、実際のPass選別、Queue、Keyword、Strip条件まで同じ契約へ含める。背面拡張Passが残存すると、Outline OFFでも背面描画が見た目を壊し得る。

## Failure signatures

### Outline OFFでも背面が見える

KeywordやPropertyだけでなく、Pass自体がRendererFeatureに選択されていないか、RenderStateが残っていないか確認。

### Editor OK／Player欠落

Strict Variant、ShaderTag、LightMode、SVC、Runtime Keyword、Addressables Materialを確認。

### TAAで線が遅れる

Outline固有のCurrent／Previous拡張頂点を生成し、Velocity BufferでSilhouetteを比較。

### 距離で線幅が破綻

拡張Space、Projection、FOV、Render Scale、非一様Scaleを確認。

### Skybox／他Objectを汚す

RendererListのQueue／Layer／ShaderTag、Depth attachment、ColorMask、Pass Eventを確認。

## Validation

1. Outline対象と非対象を同一Sceneで比較。
2. 正Scale、非一様Scale、負Scale、Skinned Meshを確認。
3. 近距離・遠距離・FOV差で線幅を確認。
4. Opaque／Cutout／Transparentを分離確認。
5. Static／Camera Motion／Object MotionでVelocityを確認。
6. TAA／STP ON/OFFで線の遅延・ちらつきを動画比較。
7. Development／Release Player、Strict VariantでPass存在を確認。

## Primary sources

### Drive: RENDERING\_STANDARDS.md

Pass追加、Shader external contract、Motion Vector、Variant、Validationの正本。

### Drive: UNITY\_URP\_POLICY.md

Outline／追加PassのMotion Vector Coverageと標準Previous Matrix経路。

### RES-20260716-001 / 005

Temporal ReprojectionとVelocity欠落時の破綻理解。

### Drive: VARIANT\_POLICY.md

Renderer Featureが必要とするPass、Strict Variant、Build保持条件。
