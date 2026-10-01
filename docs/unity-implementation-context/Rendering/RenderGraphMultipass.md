# RenderGraph & Multipass

> RendererFeatureを「Passを足す仕組み」ではなく、対象抽出・Resource依存・RenderState・実行順序を宣言する描画契約として扱う。

- Knowledge ID: `rendering.render_graph_multipass`
- Evidence maturity: **High**
- Context: Unity 6 / URP 17
- Primary resources: `RES-20260717-004`, `RES-20260717-005`, `RES-20260717-006`, `RES-20260715-001`, `RES-20260726-001`

---
## Source-derived facts

- Unity 6 URPの公開事例では、RecordRenderGraph、RendererListDesc、ShaderTagId、RenderStateBlockを使い、対象Queue・Layer・Passを限定して追加描画する。
- 半透明のFrontmost Surface例ではDepthOnlyとColorを別Passにするが、一般的な多層透明の正解ではない。
- モバイルHybrid PipelineではPass統合が常に最速ではなく、Attachment bit数・Load/Store・Tile Memory・Texture Sampleの損益で分割を決める。

## Implementation contract

| 項目 | 必須 | 禁止 |
| --- | --- | --- |
| Selection | ShaderTag、Queue、Layer、RendererListを明示。 | 全Rendererを無条件再描画。 |
| Resource | Read/Write、Format、Lifetime、Attachmentを宣言。 | TextureHandleのPass外保持。 |
| State | ZWrite、ZTest、Blend、Cull、StencilのOverride範囲を限定。 | 元Shader契約を暗黙に置換。 |
| Evidence | Frame Debugger相当、RenderGraph Viewer、GPU CaptureでPass実行を確認。 | Compile成功のみで描画成功と判断。 |

## Failure signatures

### Passが消える

RendererListが空、Pass Culling、ShaderTag不一致、Resource宣言不足を確認。

### Global State例外

RenderGraph Passで許可されないSetGlobal系操作を行っていないか確認。

### 実機だけ欠落

Strict Variant、Build Strip、対象Pass Variant、Graphics API差を分離する。

## Validation

- 固定SceneでPass順、対象Renderer数、Load/Store、Intermediate RTを記録。
- Compatibility APIとRenderGraph APIを同一実行経路で混在させない。
- 追加Pass前後のDrawCall、SetPass、GPU Time、帯域、画像差分を比較。

## Primary resources

RES-20260717-004 / 005 / 006、RES-20260715-001、RES-20260726-001、DRIVE-RENDERING-STANDARDS
