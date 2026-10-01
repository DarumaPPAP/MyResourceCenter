# Specular Stability

> 髪・衣装・草・微細NormalのちらつきをTemporal AAへ押し付けず、入力Shading信号の帯域制限、Roughness補正、幾何学法線分散として扱う。

- Knowledge ID: `rendering.specular_stability`
- Evidence maturity: **High**
- Context: PBR source / Toon adaptation requires validation
- Primary resources: `RES-20260716-002`, `RES-20260716-003`, `RES-20260716-001`, `RES-20260714-005`

---
## Source-derived facts

- Rock-Solid ShadingはNormal、Roughness、Specularの高周波成分を前段でFilterし、時間方向のちらつきを抑える考え方を示す。
- Improved Geometric Specular AAはGGXの微小面法線分布に幾何学的法線変動を反映し、低RoughnessのHighlight aliasingを減らす。
- TAAのHistory Weightを増やしても、入力信号が帯域超過なら眠さとGhostingを増やしやすい。

## Implementation contract

| 対象 | 確認 | 注意 |
| --- | --- | --- |
| Normal Map | Mip生成、Texture Filter、距離別周波数。 | 単純なNormal弱化で質感を消さない。 |
| Geometry | ddx/ddyまたは法線分散からRoughness補正。 | 導関数のBackend差と追加ALUを測る。 |
| Material | Metallic、Smoothness、Light size、Toon Rampの関係。 | GGX式をToonへ無検証で転用しない。 |
| Temporal | 前段安定化後にTAA寄与を比較。 | CASやHistoryで根本原因を隠さない。 |

## Failure signatures

### 静止でもキラつく

Normal mip、Subpixel geometry、低Roughness、Light sizeを優先確認。

### リムが太る

法線分散の過大評価や非軸方向Filterの近似誤差を確認。

### Toon Highlightが消える

PBR Roughness補正をRamp閾値へ直接適用していないか確認。

## Validation

- 髪先、衣装柄、草、細線、低Roughness球を固定Sceneに置く。
- 静止・Camera移動・Object回転の動画差分を取得する。
- GPU Time、ALU、Register、RMSEだけでなくHighlight形状とArt Directionを人間評価する。

## Primary resources

RES-20260716-002、RES-20260716-003、RES-20260716-001、RES-20260714-005
