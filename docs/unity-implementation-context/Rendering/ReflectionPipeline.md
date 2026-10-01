# Reflection Pipeline

> Planar Reflection、SSR、Reflection Probeを競合する代替ではなく、Coverage・品質・Costの異なるFallback chainとして統合する。

- Knowledge ID: `rendering.reflection_pipeline`
- Evidence maturity: **High**
- Context: Mobile pipeline source
- Primary resources: `RES-20260714-002`, `RES-20260724-019`, `RES-20260726-001`

---
## Source-derived facts

- 学園アイドルマスター資料はHi-Z Depthを用いるSSR、Characterと発光Mesh向けPlanar Reflection、Reflection Probeを合成する。
- SSR画面からCharacterを除外し、複雑形状によるTrace failureを減らす。Planar領域や低Smoothness PixelもSSR対象外とする。
- Face NormalをSSR Traceへ使い、Normal Map由来の細かな法線変動によるNoiseを抑え、最終歪みには高解像度Normal差を利用する。

## Fallback stack

| 方式 | 長所 | 制約 |
| --- | --- | --- |
| Planar | 鏡面・床で安定、画面外も取得可能。 | 再描画Cost、適用平面、Camera管理。 |
| SSR | 画面内Geometryに追従、局所反射。 | 画面外欠落、Trace Noise、History。 |
| Probe | 安定・低Cost・Fallback。 | 局所変化と動的Objectに弱い。 |

## Implementation contract

- Surface Mask、Smoothness、Material IDで方式の適用範囲を明示する。
- Planar CameraのCulling、解像度、Update頻度、Post、Shadowを制限する。
- SSRはDepth pyramid、Normal source、Step budget、History rejectを可視化する。
- Probe fallbackを残し、SSR missを黒にしない。

## Failure signatures

### 反射が途切れる

Screen edge、Off-screen、Depth pyramid、Thickness、Probe fallbackを確認。

### 床が二重に見える

PlanarとSSRのMask、Blend weight、Historyを確認。

### Normalがノイズ化

Trace用Face NormalとShading Normalの役割を分離。

## Validation

鏡、粗い床、Character、発光Object、画面外Object、Camera panで各方式を単独表示し、Coverage、GPU Time、History、Fallbackを比較する。

## Primary resources

RES-20260714-002、RES-20260726-001、RES-20260724-019
