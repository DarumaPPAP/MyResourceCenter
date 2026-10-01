# Rendering Fundamentals

> 最適化を単一APIの採用ではなく、Frame budget、Visibility、Geometry、Shading、Bandwidth、Memory、Precomputationの配分として理解する。

- Knowledge ID: `rendering.rendering_fundamentals`
- Evidence maturity: **Medium**
- Context: Foundational + legacy sources
- Primary resources: `RES-20260714-016`, `RES-20260714-017`, `RES-20260715-004`, `RES-20260715-005`, `RES-20260724-018`, `RES-20260724-019`

---
## Source-derived facts

- 60fpsでは約16.6msのCPU/GPU予算があり、見た目への影響が少ない処理を省略・事前計算することが基本となる。
- Frustum/Occlusion Culling、LOD、Light bakingはVisibility・Geometry・Lightingの異なる負荷を削減する。
- ForwardとDeferredはLight数、GBuffer、透明、Memory、描画自由度のTrade-offで選び、作品表現に応じてHybrid化し得る。
- 頂点属性InterleaveやIndex/Vertex形式は現代Unity MeshData、GraphicsBuffer、Indirect data設計の基礎となるが、古いAPI例は直訳しない。

## Cost model

1. **CPU**Game logic、Culling、Draw submission、Animation。
2. **Vertex**頂点数、Skinning、Small triangle、Transform。
3. **Fragment**Screen coverage、Overdraw、Sample、Blend。
4. **Bandwidth**Texture、RT、GBuffer、Copy、Resolve。
5. **Memory**Assets、History、Buffers、Variants、Streaming。

## Decision rules

| 症状 | 最初に測る | 避ける誤診 |
| --- | --- | --- |
| GPU遅い | Vertex/Fragment/帯域/同期。 | DrawCallだけを原因にする。 |
| CPU遅い | Main/Render Thread、Culling、Animator、GC。 | Shader最適化を始める。 |
| Memory不足 | Texture、Mesh、RT、Variant、Read/Write。 | Asset sizeだけを見る。 |
| 画質低下 | Resolution、Temporal、LOD、Lighting、Post。 | 平均FPSのみで採用する。 |

## Limitations

RES-20260724-018は本文未取得、RES-20260724-019はUnity 2018–2019中心である。現行Unity 6 APIの根拠としては使用せず、概念索引として扱う。

## Primary resources

RES-20260714-016 / 017、RES-20260715-004 / 005、RES-20260724-018 / 019
