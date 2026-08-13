<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, Wwise, SpatialAudio, Acoustics, Diffraction, Reflect
level: production / implementation
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# Wwise Acoustics (JPN) — Spatial Audio / Diffraction / Reflect の実装と調整

## この資料で分かること

この資料はWwise Spatial Audioを「ONにするFeature」としてではなく、**Room / Portal / Diffraction / Reflection / Multi-positionを空間設計へ組み込む実装系**として扱っている。

Wwise Audio Lab 2025.1.3.9039.422を前提に、Room Toneの配置、Direct Path Diffraction、複数Positionを持つEmitter、Wwise Reflectの距離・回折・Image Source調整、さらにPrimary Ray数を増やした検証まで扱う。重要なのは、音響品質を上げるほどGeometryと探索Costの設計が必要になる点である。

---

## Roomを「Reverb Box」ではなく音響空間の境界として扱う

Room ToneをSpatial Audioへ統合する場合、資料では3D Spatializationを`Position + Orientation`へ設定し、Reverbを使う場合は`Use game-defined aux sends`を有効にする構成が示されている（p.24）。

Roomは単にReverbを切り替えるVolumeではない。Portalを通る音の経路、Direct Path、Reflection、Diffractionの計算境界にも関わるため、**Game Worldの空間分割とAudio Worldの空間分割を一致させる必要がある**。

## Diffraction — 遮蔽物の複雑さがそのまま計算問題になる

Direct Path Diffractionでは、ListenerとEmitterの間に遮蔽物が入ったとき、単純な遮断ではなく回折経路を使って音を届ける（p.39）。資料終盤では、Diffractionを利用する障害物は極力Simpleな形状にすることが推奨されている（p.117）。

これはAuthoring上の重要な制約である。Visual MeshをそのままAcoustic Geometryとして投入すれば良いわけではなく、**音響計算用Geometryを意図的に簡略化する**必要がある。

## Multi-position — 1つのSoundを複数点から鳴らす

資料ではUnreal側のActor / Blueprintから`Set Multiple Positions`へTransform配列を渡す実装例を扱う（p.54）。大きな物体・長い音源・複数箇所から鳴る環境音などを、一個のPoint Sourceへ潰さず表現するための機能である。

Diffractionと併用する場合、各PositionとListenerの関係が経路探索へ影響するため、Position数を増やすこと自体が無料ではない。Multi-positionは表現力と計算量を同時に増やす設計要素として扱うべきである。

---

## Wwise Reflectで調整する主要Parameter

| Parameter / 設定 | 役割 | 設計上の注意 |
|---|---|---|
| Speed of Sound | Delay計算に使う音速 | EngineのWorld Scale / Unitと整合させる |
| Image Source Fade | Image Source追加・削除時のFade | 反射状態の切替を急峻にしすぎない |
| Distance | Image Sourceへの距離影響 | 反射の距離感を強める/弱める |
| Diffraction | Image Sourceへの回折影響 | 反射と回折の寄与を調整 |
| Delay | Surface近接時等の位相問題を緩和 | 直接音との位相関係に注意 |
| Decorrelation | Stereo imageの幅を広げる | Distance Spreadを0より大きくする必要がある |

資料では位相ずれを緩和するためのDelayやDecorrelationも扱っており（p.92）、Reflectは「反射音のVolume」を決めるだけではなく、**時間・位相・空間Spreadをまとめて調整するEffect**であることが分かる。

---

## Primary Rays — 品質を上げる前に探索Costを見る

検証では`Number Of Primary Rays`をDefaultの35から500へ増やし、差を比較している（pp.111-112）。Evidenceからはその比較を行った事実まで確認できるが、すべてのSceneで500が推奨されるとは読み取れない。

ここでのProduction上の要点は、Ray数の増加を品質設定として一方向に上げるのではなく、**Scene Geometry・Diffraction Order・Reflectionの必要精度とCostをセットで測る**ことにある。

## 実装・Authoringの判断軸

- Room / PortalはLevel Designと独立したAudio設定ではなく、空間Topologyとして設計する。
- Diffraction用障害物はVisual GeometryよりSimpleにする。
- Multi-positionは大きな音源を自然にできる一方、探索対象も増える。
- ReflectはDistance / Diffraction / Delay / Decorrelation等を一体で調整する。
- Primary Raysなどの品質Parameterは固定値ではなくSceneごとに検証する。

## 情報境界

Wwise / UnrealのVersion・Plugin構成と各Parameterは原資料の条件に基づく。Primary Rays 35→500は検証条件であり、性能・品質の普遍的な最適値とはしていない。Evidenceで保持されていない測定値や内部Algorithmは補完していない。
