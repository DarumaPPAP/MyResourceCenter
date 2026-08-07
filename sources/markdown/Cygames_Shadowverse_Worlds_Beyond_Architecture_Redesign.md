# Cygames流 最新スマートフォンゲームの技術設計 — Shadowverse: Worlds Beyond アーキテクチャ再設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Unity, MagicOnion, ServerAuthoritative, Architecture, Automation, Mobile, ShadowverseWorldsBeyond
level: architecture / production
engine: Unity / MagicOnion / Shadowverse: Worlds Beyond
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料74ページの流れを保ち、Cygamesのスマートフォン開発基盤、Park、Battle、Automationまで章ごとに残した詳細版です。technical identifierは英語を維持します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。原本はGoogle Driveを正本として保持します。

- **原資料**: `Cygames流 最新スマートフォンゲームの技術設計 〜Shadowverse Worlds Beyondにおけるアーキテクチャ再設計の挑戦～.pdf`
- **イベント**: U/Day Tokyo 2025
- **ページ数**: 74
- **主題**: 長期運用・マルチPlatform・大規模Teamを見据え、前作のProgram資産をそのまま引き継がずArchitectureを再設計した事例

## この資料で分かること

- CygamesのスマートフォンGame開発で、Editor拡張・Unit Test・CI・Localizationをどのように基盤化しているか。
- Shadowverse: Worlds Beyondで、旧作の設計流用ではなく**新規Titleとして再構築**した背景。
- ParkのReal-time通信基盤としてMagicOnionを採用した理由と、Space単位のServer構成。
- Park内でBattleを動画Streamせず、各ClientがBattleを再描画する設計と、そのためのRendering Budget削減。
- 旧ShadowverseのClient-side Battle LogicをServer-authoritativeへ移した理由。
- Logic移行でSecurityだけでなくAI、Automated Debug、Content cadenceまで改善した一方、通信待ちによるUX課題が生まれたこと。

---

# 1. CygamesのスマートフォンGame開発基盤

講演冒頭では、個別TitleのArchitectureより前に「大規模なスマートフォンGameを長期運用するための共通基盤」が説明される。

## 1.1 採用技術の例

資料で挙げられる現行例:

- UI: `uGUI`
- Rendering: `URP`
- Version Control: `GitHub`
- Movie: `CRI Sofdec`
- CI: `Jenkins`, `GitHub Actions`
- Real-time Communication: `MagicOnion`
- Master Data: `MasterMemory`
- Sound: `Wwise`
- Async: `R3`, `UniTask`

この一覧は「全Project共通で固定」という意味ではなく、Title要求に合わせて技術も更新していく前提。

## 1.2 近年のスマートフォンGameで増えるCost

資料では近年の傾向として:

- Quality / Volume要求上昇
- 開発規模拡大
- Team規模拡大
- Balance調整・QA Cost増加
- Multi-platform対応
- Controller対応
- 多言語Localization

などが整理される。

したがって、Feature implementationだけでなく**確認範囲を増やさない仕組み**が重要になる。

---

# 2. Editor拡張と開発効率化

大規模Projectでは、毎回手作業でSceneを探したり通信を確認したりするとCostが積み上がる。

資料で挙げられるTool例:

- TitleごとにCustomしたTimeline Editor
- Scene選択を支援するDashboard
- Communication Request / Response確認Tool
- Request / Response Data viewer
- 通信内容を改ざんしたり、意図的にErrorを発生させるDebug Tool
- 接続先Server選択・情報確認Tool

Server選択Toolでは、用途・利用期間・担当者・Server Program・Resource情報等をまとめて確認できる。

ここで重要なのは、Runtime Architectureだけでなく**開発者が日常的に触るOperational ToolingもArchitectureの一部**として扱っている点。

---

# 3. LogicをUnityから分離してTestする

資料ではBalance調整・Debug効率化として`MVP`設計を挙げる。

LogicをUnity依存から分離し、Unityを起動しなくても高速にTestできるようにする。

さらに:

- Test Scenarioに沿ったAutomated Test
- Auto操作によるAutomated Test

を組み合わせる。

この思想は後半のBattle Server化でも繰り返し現れる。

**PresentationからLogicを分離すると、Test速度・Security・Content iterationの全てへ効く**。

---

# 4. CIで確認範囲を自動化する

Pull Request作成時やBuild時に様々なCheckを行う。

例:

- `.meta` File存在確認
- Master Data不整合Check
- 各Platform Compile Error Check
- Unity Test RunnerによるUnit Test

開発規模が増えるほど、人間の「忘れず確認する」に依存しないことが重要。

---

# 5. Localization設計

Localizationでは、対応言語が増えるたびにUnity SceneやPrefab内のTextを直接編集しない。

基本方針:

- Textを直接入力せずID等で外部Fileを参照
- 翻訳作業はUnity外で完結
- 単数 / 複数等、言語固有RuleをData / System側で扱う

「1勝 / 2勝」「1 win / 2 wins」のような違いも設計段階で吸収する。

これはArchitectureを長期運用のContent pipelineまで広げて考える例。

---

# 6. Shadowverse: Worlds Beyond — 前作をそのまま流用しない

Shadowverse: Worlds Beyondは前作Shadowverseの後継だが、技術方針として:

```text
前作の設計・Programを流用
        vs
新規Titleとしてゼロから再構築
```

を検討し、長期運用を見据えて様々な技術要素を見直した。

講演では大きく:

- Park
- Battle

の2事例でその再設計を説明する。

---

# 7. Park — Real-time交流空間

Parkは、PlayerがReal-timeで交流しながらBattleへ慣れていく空間。

用途は単なるLobbyではない。

- Battleで交流
- Mini Gameで交流
- Eventで交流
- Guild Lounge
- Tournament専用Space
- 自分専用Space
- Customize可能な空間

など、複数種類のSpaceが存在する。

要求は:

- 様々なSpaceへ移動できる
- Spaceごとに適したBattleを行える
- 今後の拡張・細かな調整がしやすい

というもの。

---

# 8. Park Serverの技術選定

候補として:

- 外部Service（Photon等）
- Node.js（前作で利用）
- MagicOnion

を比較。

評価軸は:

- 過去の社内実績
- Unityとの親和性
- 拡張への柔軟性

## 8.1 MagicOnionの利点

資料では特に:

- Async Method呼び出しの感覚で通信を書ける
- Server側もC#で実装できる
- Client / ServerでCode共有しやすい

点が示される。

一方、外部Serviceのように通信以外の機能が全部揃っているわけではない。

その分Game requirementへ合わせた拡張自由度を取った。

長期運用実績の不足は、開発元Cysharpとの協力でCoverした。

![Park server](./images/svwb_arch__park_magic_onion_ja.svg)

*図: Park Server — **原資料の技術内容を基に日本語で再構成***

---

# 9. Park ServerのSpace管理

実際のPark Serverは**1台で複数Spaceを管理**する。

同一SpaceのPlayerとPark処理をSpace単位で並列実行する。

概念:

```text
Park Server
 ├─ Space A
 │   ├─ Player group
 │   └─ Park simulation
 ├─ Space B
 │   ├─ Player group
 │   └─ Park simulation
 └─ Space C
     ├─ Player group
     └─ Park simulation
```

Battle Serverも全体構成は近い。

---

# 10. ParkとBattle Serverの連携

Park内からBattleを始める場合、Park側からBattle Serverへ:

- Rule
- 対戦者情報

などを渡す必要がある。

直接密結合させず、中継Server経由でHTTP Requestを送る構成。

---

# 11. Park内でBattleを「配信」したい

Parkの交流を強化するため、他PlayerのBattleをPark内のScreenで観戦できる機能を考えた。

最初に考えやすいのはVideo Streamingだが、Clientへ動画Dataを配るとDownload負荷が発生する。

そこで:

> Battle情報を配り、観戦Client自身がBattleを描画できないか

を検討する。

## 11.1 Data Flow

```text
Battle Server
   ↓ battle state
Relay Server
   ↓
Park Server
   ↓
Viewer Client
   ↓ local rendering
Park内Screen
```

必要に応じて配信範囲も調整できる。

---

# 12. ParkとBattleを同一Clientで描画する問題

元々ParkとBattleは同時存在しない前提だったため、同じLayerを使っていた。

例えば両方が`3DObj` Layerを使う。

Park中にBattleも描画すると、Park CameraへBattle Objectが映り込む。

## 12.1 専用LayerとCameraへ分離

Battle配信用に:

- `Battle3DObj` Layer
- Battle専用Camera
- RenderTexture

を用意する。

Park CameraからBattle Objectを除外し、BattleはRenderTextureへ描画してPark内Monitorへ貼る。

![Battle streaming](./images/svwb_arch__battle_streaming_ja.svg)

*図: Park内Battle配信 — **原資料の技術内容を基に日本語で再構成***

---

# 13. 「動く」だけでは足りない — Mobile Budget

Parkでは1 Spaceへ**100人**接続するCaseを想定し、可能な限り多数Characterを表示したい。

さらにBattle配信を同時に動かす。

Character表示数やModel Qualityを単純に落としたくないため、Battle配信側を大幅に最適化する。

## 13.1 Target Budget

資料で示される比較:

- 通常Battle: 約**12 ms**, **500 MB**
- Park内Battle配信Target: 約**2 ms**, **100 MB**

これは「通常Battleと同じ品質をそのままRenderTextureへ出す」設計では成立しないことを意味する。

## 13.2 Quality / Feature調整

Battle配信用では:

- 3D背景を簡略化
- Player CharacterのSpine等を静止画化
- 画面 / Card illustration解像度を低下
- Post Process Cut
- 手札等の3D Modelを簡略化
- Battle Effect種類を削減

など、用途に合わせてRendering scopeを削る。

重要なのは「一律Low Quality」ではなく、**観戦用途で必要な情報を残し、不要なCostを落とす**こと。

---

# 14. Camera数削減

通常Battleでは:

- Base Camera
- UI Camera
- 盤面 / 手札Camera
- 画面演出Camera
- Effect Camera

等のCamera Stackを使う。

配信版ではPostやEffect種類を削ったことでCamera統合が可能になり、CPU負荷を削減。

ただしCamera統合でDraw order不具合が出るため、最後はOffset調整等の地道な対応も必要だった。

「Architectureをきれいに統合すれば終わり」ではなく、Rendering orderの細部までProduction調整が発生する。

---

# 15. 100人環境を手動で再現できない

実際に近い負荷を測るには:

- Park満員
- Playerが移動し続ける
- Real-time Server通信
- Battle配信開始

を同時に再現したい。

100人分を手動操作するのは不可能。

そこで`DFrame`を利用する。

## 15.1 DFrame

C#でTest Scenarioを書けるDistributed Load Test Framework。

元々Server負荷試験へ使っていたものを流用し:

1. Player作成
2. Park入場
3. Character移動継続
4. 配信用Battle開始
5. Performance計測

まで自動化する。

Optimizationでは**再現環境の自動化が先**という重要な例。

---

# 16. Battle — 前作Architectureの課題

後半はCard Battle Architecture。

前作ShadowverseではBattle LogicをClientとServerの両方に持っていた。

Client側の主な処理例:

- Card ability
- Solo play AI
- 制限時間
- 切断による勝敗判定

当時はUX上の利点があったが、長期運用で問題が増えた。

## 16.1 Security / Fairness

Card Battleでは:

- Client改ざんによる不正
- Communication Parameter解析による非公開情報取得

を防ぐ必要がある。

ClientとServer双方にLogicがあると、自分・相手・Serverで非公開情報を意識しながら通信し、整合性Validationを行う必要がありFlowが複雑になる。

## 16.2 AI処理がDevice性能へ依存

ClientでAI思考を動かすと:

- 思考速度が端末性能に依存
- 負荷が発熱につながる

Caseもある。

## 16.3 相手の通信状況の影響

Client中心の進行では、相手Network状況が自分のBattle進行へ影響しやすい。

---

# 17. Worlds BeyondではBattle LogicをServerへ完全移行

前作運用中にも検討されたが、運用Titleでの大規模改修は難しかった。

新作Worlds Beyondでは、最初から:

- Battle Logic → Server
- Presentation / 演出 → Client

へ明確に分離する。

Node.jsだったBattle Server部分も再設計し、MagicOnionを採用。

![Server battle logic](./images/svwb_arch__server_battle_logic_ja.svg)

*図: Battle Logic再設計 — **原資料の技術内容を基に日本語で再構成***

---

# 18. Server-authoritative化の効果

## 18.1 不正対策Flowが簡潔になる

正しいBattle StateをServerが唯一保持するため、Clientとの二重Logic同期を減らせる。

## 18.2 AI処理がDevice性能に依存しない

Server側でAIを処理できるため、端末差を抑えられる。

AI Adviceのような応用も行いやすくなる。

## 18.3 相手Network状況の影響を減らす

Server中心で進行するため、相手側の通信待ちをそのまま自分へ伝播させる構造を減らせる。

## 18.4 Client / Server二重実装Costを下げる

Battle Logicを1か所へ寄せることでImplementation costも削減。

---

# 19. 新しい課題 — Card操作ごとに通信が必要

ServerへLogicを集約すると、Cardを操作した結果を得るためにNetwork Round Tripが必要になる。

これはAction感のあるUIでは大きな問題。

単純に:

```text
Input
 ↓
Server request
 ↓ waiting
Server response
 ↓
UI reaction
```

にすると、手触りが悪化する。

## 19.1 UX低下の切り分け

資料では:

- Card / UIのHit領域を可視化
- 通信や処理のどこが妨げになっているか確認
- 演出が止まったように見えないよう最適化
- 最後にAnimation / UI timingを調整

と進める。

「Networkだから遅い」で終わらせず、**Input → Hit Test → Request → Logic → Presentation**のどこがLatencyを作っているかを可視化する。

---

# 20. Server化でAutomated Debugが劇的に速くなる

Battle LogicがServerだけで完結すると、Unity Clientや演出を起動せずにBattleを回せる。

資料例:

- Client自動操作: **1 Battle 数分**
- Server自動操作: **1 Battle 約10 ms**

この差によりCard abilityの自動Debugを大量に回せる。

資料では、**2か月間隔の新Card Pack Release**にも寄与したと説明される。

これはServer authoritativeの副次効果ではなく、Content production cadenceへ直接効くArchitecture上の価値。

---

# 21. BrowserからのTest Play

開発環境ではBrowserからCard操作を行える。

Clientの演出実装を待たずに:

- Card ability
- Battle Logic
- Parameter

を確認できる。

Logic / Presentation分離により、Game Client完成前からGame Design iterationを進められる。

---

# 22. Master Dataの整理

前作では長期運用でCard ability Masterが肥大化。

資料では:

- 70 Column以上
- 600文字以上の記述

のような複雑化が示される。

Abilityごとに演出・見た目・TimingのParameterが増え、Data structureが複雑になる。

新ArchitectureではServer側Logicを中心に整理することで、Master構造も見直しやすくなる。

---

# 23. ParkとBattleに共通する再設計思想

一見別Featureだが、共通するPatternが多い。

## Park

- 複数Spaceを明示的に分割
- Rendering用途別にBudgetを分離
- Automated Load Testを構築

## Battle

- LogicとPresentationを分離
- ServerをSingle Source of Truthにする
- ClientなしでAutomated Test可能にする

どちらも、**長期運用で増える確認・変更範囲を小さくする**設計。

---

# 24. 実装・設計へ持ち帰るポイント

- 後継Titleでは「資産を流用できる」ことと「Architectureを流用すべき」ことを分けて考える。
- Unity ProjectのLogicをTestしたいなら、MVP等でUnity依存を切り離す価値がある。
- Real-time Server選定は機能一覧だけでなく、Client言語との親和性・Code共有・将来拡張で評価する。
- Park内Battle配信のような副画面はMain Gameと同じQualityを再現せず、用途別Performance / Memory Budgetを先に定義する。
- Optimization前に100人・Network・Battleを再現できるAutomated Test environmentを作る。
- Server authoritative化はSecurityだけでなく、Automated Test / AI / Content iteration速度まで評価する。
- Server化でLatencyが出る場合、NetworkだけでなくUI Hit TestやAnimation timingまで含めてLatency chainを分解する。

---

# 25. 読むときの注意点

- `12 ms / 500 MB → 2 ms / 100 MB`はPark内Battle配信用に示されたTarget例であり、一般的なMobile BattleのBudgetではない。
- `1 Battle 約10 ms`はServer単体のAutomated Debug文脈。実際のOnline Match frame timeではない。
- MagicOnion採用はC# / Unityとの親和性やTeam条件を含む判断で、他Titleへ無条件適用するものではない。
- Server authoritative化はServer Cost / Network latency / Backend運用を増やす。そのTrade-offを含めて採用している。

---

## Knowledge Notes — 検証チェック

- [ ] Logic / Presentationの依存方向は明確か
- [ ] UnityなしでLogic Testできるか
- [ ] Real-time Featureを用途別Spaceへ分離できているか
- [ ] Rendering副画面へMain画面と同じQualityを要求していないか
- [ ] Performance計測環境を自動再現できるか
- [ ] Server authoritative化後のUX latencyを計測できるか
- [ ] Security改善だけでなくTestability / Content cadenceまで評価したか
- [ ] Long-running Master Dataの肥大化を抑える構造になっているか

### Knowledge化するときに残すべき情報

- **採用理由**: 長期運用を前提にArchitectureを再構築
- **Park**: MagicOnion / Multi-space / Client-side Battle rendering / DFrame
- **Battle**: Server authoritative / Client presentation / Automated Debug
- **重要数値**: 12ms・500MB → 2ms・100MB target、Server自動Battle約10ms
- **最大のTrade-off**: Server化によるNetwork待ちとUX調整
