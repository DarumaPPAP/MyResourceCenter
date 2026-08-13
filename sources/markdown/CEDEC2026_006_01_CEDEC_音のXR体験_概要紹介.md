<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, XR, ImmersiveAudio, vaud, Haptics, SpatialAudio, EXPO2025
level: production / experience architecture
source_format: PDF
source_scope: partial
coverage_status: partial
language: ja
-->

# 大阪・関西万博「音のXR体験」— 映像・振動・立体音響を同じ体験Systemとして設計する

## この資料で分かること

この資料は、EXPO 2025大阪・関西万博「いのちめぐる冒険」で構築された2つのImmersive展示を通して、**映像・床振動・Venue Speaker・HMD Spatial Audioを別々の演出ではなく、一つの体験として統合する**考え方を示している。

`音のXR体験`では、固定Channel Formatへ作品を合わせるのではなく、空間形状に合わせてSpeakerを自由配置し、Game Sound Engine由来のRuntimeで3D Audioを動かす。専用System `vaud®` が、Audioだけでなく異なる出力Device / Runtimeを同時制御する接着層になる。

![ANIMA! と超時空シアターのAudio構成](images/cedec2026_006_xr_audio_systems_ja.svg)

*原資料のText Layerから再構成（pp.3-18）。全Page Visual QA未完了のためCoverageはpartial。*

---

## 「音のXR体験」の基本思想

資料では次の特徴を挙げている（pp.3-4）。

- 空間制約に合わせてSpeakerを自由に配置する。
- GameのようにRealtimeで立体的な音空間を生成する。
- 音の位置・移動を3次元的にDesignする。
- Sensor等と組み合わせてInteractiveな演出へ接続する。
- 体験者が空間内を自由に歩き回ることを前提にする。

つまり、映画館向け固定Layoutの再生ではなく、**Interactive World AudioをPhysical Venueへ持ち込む**構成である。

---

## ANIMA! — Speaker 20chと床Haptics 236chを一体で作る

ANIMA!は映像、立体音響、床振動を同時に使う展示で、資料ではSpeaker 20ch、Floor Haptics 236chを示している（p.12）。

空間内では、正面中央に高密度なSpeakerを置き、吊られた紗幕の映像に連動して上下へ動く音を作り、歩行可能Areaには床型Hapticsを配置する。

ここで重要なのはChannel数ではなく、**Speaker SystemとFloor Hapticsという異なるDeviceをvaudで統合制御した**点である（p.13）。Sound Designer側から見ると、音と振動が別Tool / 別Timelineへ分断されない。

## 超時空シアター — 個人HMDと会場全体のScaleを分担する

もう一つの展示は30人同時体験のMR / VR Theaterである（p.16）。

- HMD側: 2ch × 30台。顔向きへ追従する繊細なSpatial Audio。
- Venue側: Speaker 10ch + LFE。物語の大きなScaleを身体で感じる音場。

資料では、HMDにSonyのSpatial Audioを適用し、Venue Speakerの音と統合制御している（pp.17-18）。

この分担は明確である。**耳元の方向精度はHMD、空間全体のScale / Physical ImpactはVenue側**へ持たせ、両方をvaud上で同時に制作できる環境へまとめる。

---

## Co-Create — Audioだけ最適化しない

展示の狙いは映像、振動、音響の`Co-Create`である。映像に合わせて音を後付けするのではなく、Physical LayoutとInteractionを含めて同時に体験設計する。

Production上は次のような判断になる。

1. Venueの形状と体験者動線からAudio Topologyを決める。
2. Speaker / Haptics / HMDそれぞれの得意な感覚を分担する。
3. 共通Runtimeで同期・Authoringできるようにする。
4. Interactive入力を追加してもAudio設計が破綻しない構造へする。

## 情報境界

20ページのText Layerは全Page取得しているが、全Figure / Photo / DiagramのVisual Reviewを完了していない。そのためWorkspaceは`partial / provisional`。Channel数やSystem関係はTextで確認できた範囲のみを使用し、図にないNetwork / Hardware詳細は追加していない。
