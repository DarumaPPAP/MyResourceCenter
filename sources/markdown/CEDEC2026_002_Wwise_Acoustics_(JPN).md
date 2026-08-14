# WwiseとUnrealによる Wwise Acoustics活用法

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_126_pages
coverage_status: complete
language: ja
source_id: 1GtPxX1jI6lriw4WUnVnuxkzEgURFD8Wg
document_id: DOC-5BE4A5579A9F
resource_id: RES-20260812-002
original: CEDEC 2026 Wwise Acoustics (JPN).pdf
level: production / implementation
engine: Wwise 2025.1 / Unreal Engine 5.6
-->

## この資料で分かること

- Wwise AcousticsでRoom / Portal / Geometryをどう使い分け、Direct / Wet Pathへどのような影響を与えるか。
- OcclusionとObstructionが同じ「遮られた音」に見えても、Wet Pathへの適用範囲が異なること。
- Room ToneがRoom内外でどの位置から聞こえるように扱われ、Portal / Transmission / Distance Behaviorとどう関係するか。
- Radial EmitterやWwise Reflectによって、点音源では表現しづらい体積感・動的初期反射をどう作るか。
- Reflection / Diffractionの品質を上げるParameterにはCPU / Memory / RobustnessのTrade-offがあり、値を増やせば常に正しいわけではないこと。

## 情報境界

原本PDF 126ページをText Layerで全文Reviewした。デモ環境はWwise 2025.1.8.4342、Unreal Engine 5.6.1、Wwise Audio Lab 2025.1.3.9039.422で、Mastering Suite / Wwise Reflect / Convolution等を使用する。Version固有の挙動・UI・Parameter名を他Versionへ無条件に拡張しない。また「Acousticsを使うべき場所」の章はSource自身が講演者独自の見解と明記しているため、Audiokineticの公式必須構成として扱わない。

## 1. Wwise Acousticsは「部屋のReverb」だけではない

Wwise Acousticsの役割は、単純なReverb Presetの切替ではなく、Game Worldの空間関係を音へ反映することにある。本講演では主に次の要素を連携させる。

- Room / Portal
- Geometryによる遮蔽・回折
- Radial Emitter
- Wwise Reflectによる初期反射
- Acoustic Texture
- Occlusion / Obstruction

このため設計単位はSound Eventだけではなく、**Listener・Emitter・Room・Portal・Surfaceの関係**になる。

## 2. OcclusionとObstruction — Wet Pathへの影響が違う

![Room / Portal Paths](./images/cedec2026_002_room_portal_paths_ja.svg)

SourceではRoomの存在有無によって、Emitter / PortalとListener間で参照されるOcclusion / Obstructionの扱いが変わる。そして重要なのがWet Pathへの影響差である。

| 項目 | Dry Path | Wet Path | Source上の意味 |
|---|---:|---:|---|
| Occlusion | 影響する | 影響する | 音源そのものが閉塞した状態として扱う |
| Obstruction | 影響する | 影響しない | Direct側の障害として扱い、Wet成分は残る |

したがって「壁があるからVolumeを下げる」だけでは、Roomを経由した残響まで同じように消してしまう。DirectとWetを分けて考える必要がある。

## 3. Room Tone — Room内とRoom外でEmitterの知覚位置を変える

Room Toneは、空調のようにRoom内で方向感なく聞こえる定常音として説明される。

Room内ではRoom ObjectがListenerを追従し、特定方向から鳴っているように感じさせない。一方でListenerがRoom外へ出ると、PortalがあればPortal経由の回折音として聞こえ、壁を通るTransmissionも考慮される。

つまり同じEventでも、World上の固定Pointだけを鳴らし続けるのではなく、Roomとの関係に応じて知覚上の音源位置を変える。

## 4. Distance Behavior — SubtractとExcludeは距離減衰の意味を変える

Nested Roomでは、親Roomの形状を距離計算へどう扱うかでRoom Toneの聞こえ方が変わる。

- **Subtract**: 親Room形状を減算し、壁からの距離減衰が適用される。
- **Exclude**: 距離計算からRoom形状を除外し、親Room Toneに同じ距離減衰を適用しない。

どちらでもTransmission Lossは適用され、Portal経由の音には距離減衰が入るというSource上の条件を分けて読む必要がある。

## 5. Radial Emitter — 点ではなく体積から鳴る音を作る

Radial EmitterはInner / Outer Radiusを持つ球状領域から音が発生するように扱う。Unreal側ではAkComponentのInner / Outer Radiusで指定する。

Listener位置に応じてSpreadが変わるため、大きな機械・滝・群衆のように「一点から鳴っている」と感じさせたくないSourceへ使える。

ここでも目的は単に音量を広げることではなく、**Emitterの空間占有をAudio Spatializationへ渡すこと**にある。

## 6. Wwise Reflect — Geometryから動的な初期反射を作る

Wwise ReflectはGeometry情報を使って初期反射を再現する。Sourceでは反射音に距離によるDelayとDopplerが含まれ、Acoustic TextureによってSurfaceごとの反射特性を変えられると説明される。

![Acoustics Roles](./images/cedec2026_002_acoustics_roles_ja.svg)

Room / Reverbが空間全体の後期残響を受け持つのに対し、Reflectは壁・床・天井など具体的なSurfaceから返るEarly Reflectionを扱う。この二つは競合するものではなく、別の時間領域・空間手掛かりを担当する。

## 7. Reflect Parameterは品質だけでなくCostも変える

Reflect関連Parameterには、Speed of Sound、Image SourceのFade、Distance、Diffraction、Decorrelation等がある。

特にDelayが長くなるとMemory使用量が増え、Stereo Fieldを広げるDecorrelationもCPU / Memory Costを増やす。反射品質を上げるParameterを一律に最大化する設計は避けるべきで、必要な知覚効果とのTrade-offで調整する。

ほぼ同じ音がほぼ同時に左右Channelへ届くとPhasingが発生するため、SourceではWwise Reflect側の複数の緩和手段も紹介されている。

## 8. RoomとGeometryの役割を分ける

講演者の見解として、Roomは「音響特性が一定な空間」を表すのに向き、会議室・体育館・洞窟・Elevator・Tunnel等が例示される。

Geometryは壁・床・天井などを使い、遮蔽・回折・反射を作る。Sourceでは屋内ではRoomとGeometryを併用し、屋外ではGeometryとReverb Zoneを使うCaseが多いだろうと整理されている。

これは公式の唯一解ではない。重要なのは、**RoomをReverb Volume、Geometryを遮蔽Meshという単純な1対1対応にせず、必要な音響現象ごとに責務を分けること**である。

## 9. Primary Rays 35→500は「推奨値」ではなくFailure Investigation

L字Room + Surface Reflectorの事例では、Room内では回折するのにPortalを通ると回折しない問題が発生した。検証でNumber Of Primary RaysをDefault 35から500へ増やすと、Room外でも回折が有効になった。

Sourceの解釈は、Portalを通過するConditionでRayがSurfaceへHitしづらくなっていたというもの。Issue `WG-83824`を発行し、調査・修正予定とされる。

ここから「Primary Raysは500にすべき」と一般化してはいけない。これは**特定Failureを切り分けるための検証条件**であり、Costを無視したProduction推奨値ではない。

## 10. Productionでは「聞こえない理由」をPath単位で切り分ける

Wwise AcousticsのDebugでは、単に「音が小さい / 反射しない」を見るより、どのPathの問題かを分離する方が原因へ近づきやすい。

```text
Direct / Dry
  ├─ Occlusion?
  ├─ Obstruction?
  └─ Diffraction?

Wet / Reflection
  ├─ Room / Portal routing?
  ├─ Transmission?
  ├─ Reflect image source?
  └─ Reverb / Aux send?
```

Room / Geometry / Reflect / Emitterは同じSpatial Audio Systemの中で相互作用する。したがって最終的な設計単位は個別Pluginではなく、Listenerから見た**音の経路と役割分担**になる。
