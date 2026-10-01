# Motion Vectors

> Motion Vectorは「TAA用Texture」ではなく、現在Frameの各Pixelが前Frameのどこから来たかを示すReprojection契約である。CameraとObject、変形、追加Pass、Jitterを同じ座標規約に揃える。

- Knowledge ID: `rendering.motion_vectors`
- Evidence maturity: **High**
- Context: Temporal input contract
- Primary resources: `RES-20260714-001`, `RES-20260716-001`, `RES-20260716-005`, `RES-20260716-008`

---
## Source-derived facts

- STPはColor、Depth、Normal、Motion Vectorを入力に使用するため、速度情報の欠落はTemporal品質へ直接影響する。
- TAAの基準実装では静止Pixelの速度からJitterを除去し、近傍Depthを使ってVelocityを選択する。
- FSR2系ではMotion Vector、Depth、Jitter、Reactive Maskが相互依存し、一つだけ正しくても品質は保証されない。
- DriveのRendering Standardsでは、ForwardだけでなくOutlineや追加PassもMotion Vector対象か確認し、Unity標準の`ObjectMotionVectors.hlsl`とPrevious Matrix経路を優先すると定義している。

## Implementation contract

| 入力 | 確認事項 | 代表的な破綻 |
| --- | --- | --- |
| Camera motion | Current/Previous View Projection、Jitter有無、Dynamic Resolution、Camera Cut。 | 背景全体のずれ、外周の引き伸ばし。 |
| Rigid object | Current/Previous Object Matrix、Static扱い、Transform更新順。 | 動く物体だけ残像、静止判定の誤り。 |
| Skinned object | 前Frame Bone/Vertex状態、GPU Skinning経路、Animation更新順。 | 髪・衣装・手足の内部残像。 |
| Vertex deformation | Wind、Wave、VAT、Shader変形のPrevious状態。 | 形状は動くが速度は0。 |
| Additional pass | Outline、Actor Decal、特殊Geometryが速度Bufferへ寄与するか。 | 本体と別Passの輪郭が分離。 |
| Transparent | 速度供給不能領域をReactive／Excludeとして扱うか。 | 粒子・発光・スクロールUVの長いTrail。 |

## Coverage model

1. **Camera**非Jitter行列と前Frame行列を確定。
2. **Object**Rigid・Skinned・Deformedを分類。
3. **Pass**Forward、Outline、Decal、Transparentを列挙。
4. **Debug**Velocity magnitude、方向、欠落Maskを可視化。
5. **Temporal**History reject理由と重ねて確認。

> 禁止: 速度Textureが存在するだけで「Motion Vector対応済み」と判定しない。対象Renderer、Pass、変形方式ごとのCoverageを確認する。

## Failure signatures

### 静止Cameraでも全体が揺れる

JitterをVelocityに二重計上、またはPrevious Projectionとの規約不一致。

### Outlineだけ遅れる

Outline PassがMotion Vector Passに存在しない、または別頂点変形を再現していない。

### Skinned Mesh内部が汚れる

Object Matrixだけで速度を生成し、Bone deformationのPrevious状態を持っていない。

### UVスクロールが残像化

Geometry速度ではMaterial内の見かけの動きを表現できない。Reactive／History Exclusionが必要。

## Validation

1. 静止Camera・静止Objectで速度がJitterを除いてほぼ0か。
2. Camera Pan時に背景の方向・Scaleが正しいか。
3. Object Translation／Rotation／Scaleを個別に確認したか。
4. Skinned、VAT、Wind、Waveを個別に確認したか。
5. Forward本体とOutline／追加PassのSilhouetteが一致するか。
6. Velocity DebugとTAA Reject Reasonを同時に記録したか。
7. Target PlayerでGraphics API差を確認したか。

## Primary sources

### RES-20260714-001 — Unity 6 STP

STP入力とUI／Depth／Jitter課題。

### RES-20260716-001 — TAA Starter Pack

Velocity選択とJitter除去。

### RES-20260716-005 — Holy Trail

ReprojectionとDebug視覚化。

### RES-20260716-008 — FSR2

Motion Vector・Depth・Reactive Maskの統合契約。

### Drive: RENDERING\_STANDARDS.md

Outline／追加PassのCoverageとUnity標準Previous Matrix経路の優先。
