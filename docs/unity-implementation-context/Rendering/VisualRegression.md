# Visual Regression

> Shader、TAA、Lighting、Post、RenderFeature変更を、固定Capture・差分画像・Temporal動画・人間評価で再現可能に比較する。

- Knowledge ID: `rendering.visual_regression`
- Evidence maturity: **High**
- Context: Unity Editor Tool candidate
- Primary resources: `RES-20260714-015`, `DRIVE-RENDERING-STANDARDS`

---
## Source-derived facts

- QualiArts事例は変更前後画像、PSNR graph、色差分を動画化し、Unity上でBurst/Jobsを使って処理を高速化する。
- PSNRだけでは知覚品質、局所破綻、Temporal flicker、Ghostingを十分に表せない。
- Rendering StandardsはFixed Camera/Scene/Resolution/Quality、Warm-up、複数Sample、Target Player、Revert条件を要求する。

## Metric layers

| 層 | 指標 | 用途 |
| --- | --- | --- |
| Pixel | Absolute diff、PSNR、SSIM候補。 | 静止画の全体差。 |
| Region | Mask、Material ID、UI除外。 | 対象Featureだけ評価。 |
| Temporal | Frame差、Flicker、Ghost trail。 | TAA、Motion、VFX。 |
| Human | Art direction、Readability、違和感。 | 数値で決められない採否。 |

## Capture contract

- Scene GUID、Camera、Resolution、Quality、Graphics API、Frame、Warm-upをMetadata化。
- Dynamic object、Random seed、Animation time、Exposureを固定する。
- Comparison tool自体がColor spaceやCompressionを変えない。
- 性能Captureと画像Captureの条件を一致させる。

## Failure signatures

### 差分が全面に出る

Exposure、Jitter、ToneMap、Color space、Capture frame不一致。

### PSNRは良いが見た目が悪い

局所Mask、Temporal動画、Edge/Highlight評価を追加。

### 結果が毎回違う

Random seed、Particle、Animation、Async load、Warm-upを固定。

## Validation

Tool自身の既知画像Test、同一画像0差分、1pixel差分、Color space差、Sequence差を自動Testする。

## Primary resources

RES-20260714-015、DRIVE-RENDERING-STANDARDS
