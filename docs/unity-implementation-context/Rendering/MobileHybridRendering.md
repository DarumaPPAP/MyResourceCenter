# Mobile Hybrid Rendering

> 背景Deferred、Character Forward、Transparent Forward+を表現要件とTile GPU予算に応じて分離し、Memoryless Attachment、反射、Temporal、Upscaleまで一連のResource Graphとして設計する。

- Knowledge ID: `rendering.mobile_hybrid_rendering`
- Evidence maturity: **High**
- Context: Source: Unity 2022 / Adaptation: Unity 6
- Primary resources: `RES-20260726-001`, `RES-20260714-002`, `RES-20260715-001`, `RES-20260716-008`

---
## Source-derived facts

- 学園アイドルマスター資料では、背景OpaqueをDeferred、半透明をForward+、Characterをライト数制限Forwardで描画する。
- DepthIDをSSR・GTAO・Decalで共有し、GBufferの一部をCharacter描画後のMotion Vector・Depth・Material IDへ再利用する。
- 高負荷Particle・Lens Flare・Volumetric Lightは1/4解像度、3D全体は低内部解像度からFSRへ接続する。
- Tile Attachment合計256bit、画面内Unity Light 32、同一Pixel重複4程度など、明示的な予算を置いている。

## Architecture decisions

| 領域 | 候補 | 採用条件 |
| --- | --- | --- |
| Background | Deferred | 多数Light、GBuffer再利用、Tile Memory利益が実測できる。 |
| Character | Forward | 専用Shading、Light上限、Outline・Motion Vector契約を制御する。 |
| Transparent | Forward+ / Low-res | Overdrawが支配的で、Depth境界とTemporal破綻が許容範囲。 |
| Reflection | Planar + SSR + Probe | 適用領域をMaskし、二重描画・History・Fallbackを管理。 |
| Temporal | TAA → Upscale → UI | 入力AA品質、Motion、Material Flagが成立している。 |

## Budget contract

- Attachment Formatとbit数、Subpass境界、Load/Store、Memoryless可否を表にする。
- ライト数はScene総数ではなく画面内数とPixel重複数で制御する。
- High/Middle/Lowではなく、Platform・GPU特性別Profileを優先する。
- PC EditorではArchitecture Validationに留め、モバイル最適化済みと表現しない。

## Failure signatures

### MRT不足

旧GPUのAttachment上限、Formatの実bit、Driver差を確認。

### 帯域逆効果

Pass統合でTile保持できずStore/Loadが増えていないか確認。

### Temporal増幅

低解像度NoiseやJaggyがTAA/FSRで強調されていないか確認。

## Validation

固定Camera Benchmark Sceneで各Featureを単独ON/OFFし、CPU、GPU、Memory、DrawCall、SetPass、Attachment、Load/Store、画質差を記録する。

## Primary resources

RES-20260726-001、RES-20260714-002、RES-20260715-001、RES-20260716-008
