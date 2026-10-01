# Volumetric Rendering

> Fog、Light Shaft、Particle Volumeを個別Effectとして重ねず、Froxel Volumeへ参加媒質・Light・Shadow・Temporal integrationを統合する。

- Knowledge ID: `rendering.volumetric_rendering`
- Evidence maturity: **High**
- Context: Frostbite source / Unity adaptation
- Primary resources: `RES-20260716-009`, `RES-20260714-001`, `RES-20260726-001`

---
## Source-derived facts

- Frostbite資料は視錐台整列3D Texture、物理的なExtinction/Scattering、局所Volume、Light injection、Volumetric Shadow、Temporal integrationを統合する。
- 資料例では8×8 tileと64 depth sliceを扱い、Halton jitterと履歴で低Sample数を補う。
- ParticleをVolumeへVoxelizeし、物質パラメータとLightingを分離することでArt Directionの自由度を上げる。

## Unity 6 adaptation

1. **Media**Height fog、Local Volume、Particle density。
2. **Lighting**Main/Additional Light、Shadow、Emission。
3. **Integrate**Froxel depth方向へScatteringとTransmittanceを積分。
4. **Temporal**Jitter、History、Disocclusion、Camera cut。
5. **Composite**Opaque/Transparentとの順序とDepthを固定。

## Implementation contract

| 領域 | 必須 | リスク |
| --- | --- | --- |
| 3D Resource | Format、tile、slice、Lifetime、Clearを明記。 | VRAMと帯域の増加。 |
| Light list | Forward+等のLight選別を再利用。 | 全Light×全Froxel。 |
| Temporal | History reset、動くVolume/Light、Depth reject。 | Ghostingと追従遅延。 |
| Transparent | Fog transmittanceの適用位置を定義。 | 二重Fog、合成順破綻。 |

## Failure signatures

### Camera移動で尾を引く

History weight、Volume motion、Depth slice reprojectionを確認。

### 局所LightでBanding

Froxel解像度、Jitter、Filter、Light radiusを確認。

### Switchで重すぎる

3D Texture帯域、slice数、Local Light上限、Half precisionを段階測定。

## Validation

8×8/16×16、Depth slice、History Format、Local Light数を個別Sweepし、GPU Time、VRAM、Noise、Ghosting、透明物との整合を比較する。

## Primary resources

RES-20260716-009、RES-20260714-001、RES-20260726-001
