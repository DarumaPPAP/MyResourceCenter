# Temporal Anti-Aliasing

> TAAを単一のFullscreen Blurとして扱わず、Jitter、Motion Vector、History Reprojection、Neighborhood Constraint、Disocclusion、Resolve Filter、Sharpenの連鎖として設計する。

- Knowledge ID: `rendering.temporal_anti_aliasing`
- Evidence maturity: **High**
- Context: Unity 6 / URP 17 adaptation / Source status: Reviewed + Confirmed
- Primary resources: `RES-20260716-001`, `RES-20260716-002`, `RES-20260716-003`, `RES-20260716-005`, `RES-20260716-006`, `RES-20260716-008`, `RES-20260726-001`

---
## 結論

> TAA品質は履歴重みだけでは決まらない。 入力信号のSpecular aliasing、Motion Vector欠落、Depth不一致、Reactive領域、現在フレーム再構成、履歴サンプルFilterを別々に検証する。

1. **Stable input**Normal・Roughness・Specularを前段で帯域制限。
2. **Motion**Camera/Object速度とJitter除去を整合。
3. **Reject**Depth・Neighborhood・Material Flagで履歴を制限。
4. **Resolve**CurrentとHistoryを品質・安定性の予算内で合成。
5. **Restore**CAS等を最後に評価し、Temporal欠陥の代替にしない。

## Source-derived facts

- 実用的なTAAでは、静止物体のMotion VectorからJitter成分を除去し、近傍Depthから速度を選び、履歴を近傍範囲と分散範囲へClipする構成が提示されている。
- Specular aliasingはTAAだけで隠すのではなく、Normal・Roughness・微小面分布の高周波信号を前段でFilterする必要がある。
- FSR2系Temporal Upscalingでは、Motion Vector、Depth、Exposure、Reactive/Transparency Mask、Jitterの正確さが品質を左右する。
- 学園アイドルマスターの公開資料ではVariance Clippingを採用し、発光向けExclude TAAと鏡向けNo JitterをMaterial ID Bitで制御している。FSR前に高品質AAを成立させる順序を採る。

## Unity implementation contract

| 領域 | 必須契約 | 禁止 |
| --- | --- | --- |
| History | Camera・解像度・View・Projection単位で所有し、Resize／Camera Cut／無効FrameでResetする。 | 全Cameraで共有、TextureHandleのPass外保持。 |
| Jitter | Projectionへの適用、非Jitter行列、Motion Vector、Screen UVの座標系を一組で定義する。 | Jitterだけ追加してPrevious Matrix経路を放置。 |
| Motion Vector | Camera、Rigid、Skinned、Outline、追加Pass、Transparentの供給範囲を可視化する。 | 欠落領域を静止とみなす。 |
| Disocclusion | Depth差、Reprojected UV範囲、Neighborhood、Material Flagの判定理由を記録する。 | 単一Thresholdを全距離・全解像度に固定。 |
| Filtering | Current ReconstructionとHistory Samplingを別に比較する。Catmull-Rom、Mitchell等は実測する。 | 高品質Filter名だけで採用を決める。 |
| Sharpen | TAA Resolve後の色空間・HDR/SDR・Upscale位置を固定して比較する。 | CASでGhostingやDisocclusionを解決したと扱う。 |

## Failure signatures

### 動く輪郭だけ遅れる

Outlineまたは追加PassのMotion Vector欠落を最初に疑う。Forward本体の速度が正しくても別Passは自動保証されない。

### 髪・網目・細線がちらつく

履歴重みを上げる前に、Geometric Specular AA、Normal mip、Roughness補正、Subpixel coverageを確認する。

### 動き出しで残像

Previous Matrix、Skinned deformation、Reactive領域、Depth Disocclusionのどこで履歴が残ったかを可視化する。

### 静止時に眠い

Current Reconstruction、History Filter、Variance範囲、Post Sharpenを分離比較する。Sharpen強化だけではRingingを増やす。

### 発光・鏡が不安定

Material IDによるExclude TAA／No JitterやReactive Maskを検討し、全体の履歴拒否へ拡大しない。

### 画面外周が破綻

Reprojection UV、Jitter amplitude、Dynamic Resolution、History border samplingを確認する。

## Validation matrix

| Case | 観測 | Evidence |
| --- | --- | --- |
| Static camera | 眠さ、Specular shimmer、Subpixel stability | 固定Frame Capture＋Temporal動画 |
| Moving camera | 背景Reprojection、外周、Camera Cut | Motion Vector／History Weight Debug |
| Moving object | Rigid・Skinned・Outlineの追従 | Previous/Current MatrixとVelocity可視化 |
| Disocclusion | 新規露出Pixelへの履歴混入 | Reject Reason Mask |
| Transparent/Emission | 残像、Reactive領域、合成順序 | Reactive Mask＋Before/After動画 |
| Performance | GPU Time、帯域、History Format | 固定解像度・Warm-up・複数Sample |

> PC Editor上の見た目だけではTarget Playerの品質・性能を証明しない。Unity 6 / URP 17への適用はSource実装の直訳ではなく、RenderGraph Resource Lifetimeとして再設計する。

## Primary sources

### RES-20260716-001 — Temporal Antialiasing Starter Pack

Velocity、再構成、Catmull-Rom History、Variance Clipping、Halton Jitterの基準資料。

### RES-20260716-002 / 003 — Rock-Solid Shading / Improved Geometric Specular AA

TAA前段でのShading stabilityとGGX Roughness filtering。

### RES-20260716-005 — Temporal AA and the Quest for the Holy Trail

Reprojection、Ghosting、Disocclusion、Debug可視化。

### RES-20260716-006 / 007 — FidelityFX CAS

Resolve後の適応Sharpen候補。Temporal欠陥とは分離する。

### RES-20260716-008 — FidelityFX FSR2

Reactive Mask、Motion Vector、Depth、Temporal Upscalingの入力契約。

### RES-20260726-001 — 学園アイドルマスター モバイルレンダリング

Variance Clipping、Material ID Flag、TAA→FSR→UIの実運用事例。
