# FFT Ocean

> Tessendorf系Wave Spectrumを時間発展させ、2D逆FFTで海面変位・法線・Choppy Waveへ変換する。Geometry Clipmap、Cascade、Foam、Reflectionは別段階で追加する。

- Knowledge ID: `rendering.fft_ocean`
- Evidence maturity: **High**
- Context: Older Unity source / Unity 6 adaptation
- Primary resources: `RES-20260717-001`, `RES-20260717-003`

---
## Source-derived facts

- 初期Spectrum h0(k)を事前計算し、毎Frame周波数領域で時間発展させ、逆FFTで空間領域の波高を生成する。
- 256×256等の2冪Gridを前提とし、変位・法線・尖りをComputeで構築する。
- 記事実装は旧Unityであり、Unity 6ではCompute Resource lifetime、External history、Dispatch、Formatを再設計する必要がある。

## Staged pipeline

1. **Spectrum**Wind、Amplitude、Seed、Phillips/JONSWAP等。
2. **Time update**周波数ごとの位相を更新。
3. **Inverse FFT**HeightとHorizontal displacement。
4. **Surface**Normal、Foam、Jacobian、Choppy control。
5. **World**Geometry Clipmap、Cascade、Reflection、Caustics。

## Implementation contract

| 項目 | 必須 | リスク |
| --- | --- | --- |
| Grid | 2冪、World size、周期、Cascade周波数帯を固定。 | タイル周期が見える。 |
| Compute | Buffer/RT生成・更新・破棄を分離。 | 同期・転置・帯域。 |
| Geometry | Camera近傍密度、遠景LOD、Horizonを設計。 | 頂点不足・Swimming。 |
| Shading | 変位と法線の周波数整合、Reflection、Foamを検証。 | 自己交差・Specular shimmer。 |

## Failure signatures

### 同じ波が繰り返す

Grid world size、Cascade、Spectrum帯域、Tile periodを確認。

### 波頭が裂ける

Choppy係数とJacobian、Geometry密度、自己交差を確認。

### Computeが支配的

FFT size、更新頻度、Cascade数、RT Format、Dispatch同期を測定。

## Validation

最小1 Cascadeから始め、FFT size、Wind、Choppy、Geometry Clipmap、Normal、Foamを一つずつ追加する。CPU波、Gerstner、FFTの画質・GPU・Memoryを比較する。

## Primary resources

RES-20260717-001、RES-20260717-003
