# FFT Convolution

> 強いBlurや複雑な光条Kernelを、空間Sample数ではなく周波数領域の積として処理する。小半径Blurには使わず、解像度・Memory・転置・同期の損益で選ぶ。

- Knowledge ID: `rendering.fft_convolution`
- Evidence maturity: **High**
- Context: Compute Shader adaptation
- Primary resources: `RES-20260717-001`, `RES-20260717-002`

---
## Source-derived facts

- DFT→周波数領域で乗算→逆DFTにより畳み込みを計算し、FFTは2冪分割でO(N log N)へ削減する。
- Unity事例ではComputeShaderでGaussian BlurとConvolution Bloomを実装し、任意のStarburst Kernelを明部へ畳み込む。
- 大半径では利点が出やすいが、小半径では分離Gaussian Blurの方が単純で高速になり得る。

## RenderGraph pipeline

1. **Bright extract**HDR明部を低解像度へ抽出。
2. **Forward FFT**行・列PassまたはStockhamで複素数化。
3. **Kernel multiply**事前FFT済Kernelと乗算。
4. **Inverse FFT**空間領域へ戻す。
5. **Composite**Bloom、ToneMap、Lens dirtとの順序を固定。

## Implementation contract

| 項目 | 必須 |
| --- | --- |
| Size | 2冪padding、Crop、Aspect、Kernel中心を定義。 |
| Resource | 複素RT、Ping-Pong、転置、中間Formatの寿命を管理。 |
| Synchronization | Dispatch境界、Barrier、Thread Group、共有Memoryを測定。 |
| Visual | Kernel energy、HDR range、Edge wrap、Ringingを確認。 |

## Failure signatures

### 端が反対側へ回り込む

Circular convolutionのpadding不足。

### 光量が増減する

FFT normalization、Kernel energy、Inverse scaleを確認。

### 通常Bloomより重い

半径が小さい、解像度が高すぎる、転置・同期・RT帯域が支配。

## Validation

通常Bloom、分離Gaussian、FFT ConvolutionをKernel半径・解像度・HDR Format別に比較し、GPU Time、Memory、光条品質、Ringingを記録する。

## Primary resources

RES-20260717-001、RES-20260717-002
