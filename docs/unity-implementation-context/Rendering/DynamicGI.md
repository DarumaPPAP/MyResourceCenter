# Dynamic Global Illumination

> Unity Surface Cache GIを、採用済み機能ではなくPreview技術として隔離評価する。Surface Patch、Ray Tracing/Compute fallback、Temporal/Spatial filtering、VRAM、Asset制約を一体で判断する。

- Knowledge ID: `rendering.dynamic_gi`
- Evidence maturity: **High**
- Context: Feature maturity: Preview
- Primary resources: `RES-20260722-001`

---
## Source-derived facts

- URP向け完全動的拡散GIとして、Camera距離に応じたSurface Patch、Hardware RTまたはCompute fallback、時間・空間Filterを使用する。
- Static Batching非対応、BuildではMesh Read/Write必須、Alpha Cutout・Animated Material・Baked GI併用非対応などの制限がある。
- Geometry、Material、Texture、BVHの複製やCacheによりVRAM増加が大きく、複数Cameraにも既知問題がある。

## Adoption constraints

| 領域 | 確認 | 判断 |
| --- | --- | --- |
| Version | 必要Unity Alpha/Preview PackageとDefine。 | 本番LTSへ無理にBackportしない。 |
| Assets | Read/Write、Static Batching、Alpha Cutout、Animated Material。 | 全AssetのMemory増加を見積もる。 |
| Camera | Game/Scene、複数Camera、Camera Stack。 | 1 Camera成功を一般化しない。 |
| Platform | Hardware RT、Compute fallback、VRAM、GPU Time。 | Switch優先では即採用しない。 |

## Isolation experiment

- 専用Preview Projectで屋内、屋外、動的Light、Emission、Alpha Cutout、複数Cameraを試す。
- BaselineのBaked/Probe/APVとGPU、CPU DrawCall、VRAM、Noise、追従遅延を比較。
- Feature unavailableを失敗ではなく、対象Version未対応として記録する。

## Failure signatures

### Volume外が黒い

Cache coverage、Cascade、Bounds、既知制約を確認。

### 動くLightが遅れる

Temporal smoothingとUpdate budgetを確認。

### Memoryが急増

Read/Write Mesh、BVH、Geometry/Material/Texture copyを内訳化。

## Primary resource

RES-20260722-001 — Unity Surface Cache GI - Getting Started
