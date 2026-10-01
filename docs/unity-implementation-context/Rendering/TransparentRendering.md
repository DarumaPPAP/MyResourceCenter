# Transparent Rendering

> 透明描画の問題を、Blend順序、Overdraw、Depth、低解像度化、Temporal入力の5軸へ分解する。Depth PrepassやDownscaleは万能解ではなく、表現要件ごとに選択する。

- Knowledge ID: `rendering.transparent_rendering`
- Evidence maturity: **High**
- Context: URP RenderGraph / Mobile bandwidth aware
- Primary resources: `RES-20260715-001`, `RES-20260717-006`, `RES-20260716-008`, `RES-20260726-001`

---
## Source-derived facts

- 低解像度Bufferへ半透明を描画するとFragment実行数と帯域を削減できるが、異解像度DepthではHardware Depth Testをそのまま使えず、Depth Textureによる判定や境界再構成が必要になる。
- DepthOnly Prepassで最前面の透明面だけを残す方式は、内部Mesh露出を抑えられる一方、奥側の透明層を消すため、ガラスや液体の一般解ではない。
- Temporal Upscalingでは透明・粒子・発光をReactive/Transparency Maskとして扱わないと履歴へ残りやすい。
- 学園アイドルマスターの公開シーケンスではFull TransparentとDownscale Transparentを分離し、Downscale Distortion／Upscaleの後にTAAを実行する。

## Strategy selection

| 方式 | 向く表現 | 主な利点 | 主な制約 |
| --- | --- | --- | --- |
| 標準Full-resolution Transparent | 輪郭・屈折・細部が重要 | 最も直接的で予測しやすい | Overdrawと帯域が高い |
| Downscale Buffer | 煙、Fog、光、Particle | Pixel負荷と帯域削減 | Depth境界、Upsample、Temporal Stability |
| Depth Prepass / Frontmost | 内部構造を見せたくないキャラクター透明化 | 最前面だけを安定表示 | 多層透明を失う、ZWrite副作用 |
| Alpha Test | 葉、髪カード、明確なCutout | Depth・Shadow・Sortingが扱いやすい | Alias、Sample数、Coverage |
| Reactive / Exclude Temporal | 発光、UV Scroll、Particle | TrailとGhostを抑える | Temporal AA効果を局所的に失う |

## Implementation contract

### Classification

`RenderQueue`、Shader Queue、Material Raw Queue、Blend Mode、Layer、ShaderTagを別々に記録する。Shader再割当でRaw Queueが`-1`へ戻る経路を監査する。

### Depth

ZWrite、Depth Prepass、Soft Particle、低解像度Depth比較の空間と精度を明示する。

### Coverage

Screen Coverage、Layer数、Particle Bounds、Mesh形状を計測し、Shader単体だけで判断しない。

### Composition

Alpha／Additive／Premultiplied／Distortionを分け、低解像度Bufferで混在させる場合の合成式を固定する。

### Temporal

Velocityを持たない領域、UV Animation、EmissionをReactiveまたはHistory Exclusionとして定義する。

### Resource

RT Format、HDR範囲、Scale、MSAA、Load/Store、Upsample FilterとLifetimeを記録する。

## Failure signatures

### 境界がぼける／ハロー

低解像度ColorとFull-resolution Depthの対応、Upsample Filter、前景背景Depth差を確認する。

### 背面・内部が前に出る

SortingとZWriteを確認。Frontmost方式は意図的な最前面限定かを区別する。

### 実機だけOpaque化

Material Raw Queue、Shader再設定、StripされたTransparent Pass、Strict Variantを確認する。

### TAAで長い残像

Geometry速度で表現できないUV Scroll、Particle、EmissionをReactive Maskへ分類する。

### 低解像度化しても速くない

Composite、Depth Sample、RT確保、Copy、Bandwidth、対象Coverageが削減効果を上回っていないか計測する。

## Validation

1. Full-resolutionをBaselineとして固定したか。
2. Alpha／Additive／Distortionを個別にON/OFFしたか。
3. 重なり枚数とScreen Coverageを変えたか。
4. Depth境界、Soft Particle、前景交差を動画で確認したか。
5. TAA／STP有無とReactive Maskを比較したか。
6. GPU TimeだけでなくIntermediate RT、Load/Store、帯域を確認したか。
7. Target PlayerでQueue・Variant・Blendの一致を確認したか。

## Primary sources

### RES-20260715-001 — 縮小バッファエフェクト

RenderGraphでの低解像度透明、Software Depth判定、合成の基礎。

### RES-20260717-006 — Transparent Depth Prepass

最前面透明だけを残す実践例と適用限界。

### RES-20260716-008 — FSR2

Reactive/Transparency MaskとTemporal入力。

### RES-20260726-001 — 学園アイドルマスター

Full／Downscale Transparent、Distortion、Upscale、TAAの順序。

### Drive: RENDERING\_STANDARDS.md

Queue、Depth、Overdraw、Downscale、Temporal比較の監査基準。
