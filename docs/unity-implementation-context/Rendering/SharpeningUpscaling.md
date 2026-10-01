# Sharpening & Upscaling

> CAS、RCAS、Temporal Upscalingを、ぼけ補正・解像度再構成・Temporal品質の三つへ分離し、適用位置と入力契約で評価する。

- Knowledge ID: `rendering.sharpening_upscaling`
- Evidence maturity: **High**
- Context: AMD official sources
- Primary resources: `RES-20260716-006`, `RES-20260716-007`, `RES-20260716-008`, `RES-20260726-001`

---
## Source-derived facts

- CASは局所Contrastに適応してSharpenし、固定Unsharp Maskより過剰なRingingを抑える設計を持つ。
- FSR2系Temporal UpscalingはMotion Vector、Depth、Exposure、Reactive/Transparency Mask、Jitterの正確さを要求する。
- 学園アイドルマスター資料では高品質TAAを先に成立させ、その後FSR Upscalingへ接続する。残ったNoiseやJaggyはUpscaleで強調され得る。

## Implementation contract

| 段階 | 目的 | 禁止 |
| --- | --- | --- |
| TAA Resolve | Temporal stabilityと履歴拒否。 | SharpenでGhostingを隠す。 |
| Upscale | 内部解像度から表示解像度へ再構成。 | 入力MV・Depth・Jitter不整合のまま導入。 |
| Sharpen | 再構成後の局所Contrastを回復。 | HDR/SDR、ToneMap前後を混在。 |
| UI | 原則フル解像度で最終合成。 | UIをTemporal/Upscaleへ無条件投入。 |

## Comparison axes

- CAS Sharpen only、CAS Scaling、RCAS、Unity標準Sharpenを同一入力で比較。
- 内部解像度、HDR Format、ToneMap位置、Dynamic Resolutionを固定。
- 細線、文字、髪、Specular、Noise、Bloom、UIでRingingとContrast lossを確認。

## Failure signatures

### 白い縁・Halo

強度過多、ToneMap後の高Contrast、Bloomとの二重強調を確認。

### 動くと急に粗い

Temporal Lock、Disocclusion、Reactive Mask、入力解像度を確認。

### UIがにじむ

UIがUpscale前へ混入していないか、Canvas合成順を確認。

## Validation

固定Captureと動画の双方で、GPU Time、解像度、Ringing、Noise増幅、Temporal breakupを記録する。ライセンス表記と原実装改変範囲を保持する。

## Primary resources

RES-20260716-006、RES-20260716-007、RES-20260716-008、RES-20260726-001
