<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Unity, MagicOnion, ServerAuthoritative, Architecture, Automation, Mobile, ShadowverseWorldsBeyond
level: architecture / production
engine: Unity / MagicOnion / Shadowverse: Worlds Beyond
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Shadowverse: Worlds Beyond — 長期運用を前提にArchitectureを再設計する

## この資料で分かること

- 既存Title codeをそのまま継承するより、長期運用・機能拡張・Server logic共有を優先して再設計した理由。
- Unity ClientとC# Server間でMagicOnionを使い、Park等のRealtime communicationを構築した判断。
- BattleをServer authoritativeにし、Client/ServerでBattle logicを共有しながらStreaming/RPCを分ける構造。
- Mobile gameでFeature追加速度を保つため、Code generation / Automation / shared contractsをArchitectureへ組み込む考え方。

## RewriteのGoal — 「今動く」より将来の変更Cost

Worlds Beyondでは旧ShadowverseのSystemをそのまま移植するのでなく、長期運用を前提にArchitectureを見直す。目的はRewriteそのものではなく、Server/Client feature、Realtime area、Battle、Toolingが増えた時にCentralized dependencyが拡大しないこと。

## Park Realtime — MagicOnionを選ぶ

![Park realtime architecture](./images/svwb_arch__park_magic_onion_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

ParkのRealtime communication候補としてPhoton / Node.js / MagicOnion等を比較し、C#でClient/Server contractを共有でき、Custom logicを組みやすいMagicOnionを採用。

選定の本質はProduct名より、**Unity/C# Teamが同じLanguage/Type contractでRealtime Systemを拡張できること**。

## Battle — StreamingとAuthoritative Logicを分ける

![Battle streaming](./images/svwb_arch__battle_streaming_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

BattleではClient表示/入力とServer-side authoritative stateを分離し、必要Data/EventをStreaming/RPCする。全Stateを毎回丸ごと送るのでなく、Battle progressに必要なMessage contractを明確化する。

## Battle LogicをServerへ閉じ込めない

![Server battle logic](./images/svwb_arch__server_battle_logic_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Battle ruleをServerだけのBespoke codeへすると、Client preview/test/toolとの二重実装が増える。C# shared logic / data structureを活用し、Authoritative decisionはServerに置きつつ、再利用できるDomain logicを共通化する。

## Automation / Code Generation

Network contract、Serialization、Data access等を手書きGlue codeへ寄せすぎず、Generator/Automationを使う。ArchitectureのGoalはClass diagramを綺麗にすることではなく、**Feature追加時に人が同期させる箇所を減らす**こと。

## Production Boundary

- Server authoritativeにするとCheat/State consistencyへ強いがNetwork latency/Failure handlingが設計対象になる。
- Shared C#は便利だがClient専用/Server専用責務のBoundaryを曖昧にしない。
- Realtime communication technologyはPark/Battle等のUse caseで要件が違う。
- Rewriteは初期Costを払うため、Long-term operationで回収できる範囲を見極める必要がある。

## 情報境界

- Google Drive原本74ページPDFのText Layerを直接再取得して再構成した。
- MagicOnion等の現行Version情報は外部補完せず、Source時点の選定理由だけを保持する。
- 既存3図はPark Realtime / Battle Streaming / Server Logicという独立Critical Clusterとして継続採用した。
