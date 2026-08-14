# Cygames流 最新スマートフォンゲームの技術設計 — Shadowverse: Worlds Beyond アーキテクチャ再設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_74_pages
coverage_status: complete
language: ja
source_id: 1dol8fBmky7IAbUy1YwsM-xfbMwExPUMI
document_id: DOC-326D8F6D7A18
-->

## この資料で分かること

- 長期運用を見据えた後継Titleで、前作Codeを単純流用せずArchitectureを再設計した理由。
- ParkのRealtime通信にMagicOnionを選び、HubとGame Loopの責務を分けて複数Spaceを運用する構成。
- 前作でClient / Server双方に存在したBattle Logicを、Server authoritativeへ移すことで何が簡潔になったか。
- Server移行によってAnti-cheatやAI安定性が改善する一方、通信待ちがUIの手触り・Tempoへ新しい制約を作ること。
- Client / Serverの言語・Domain Logic共有とAutomationが、二重実装やDebug Costをどう減らすか。

## 情報境界

本NoteはU/day Tokyo 2025の講演資料74ページをSourceとする。Shadowverse: Worlds Beyond（以下シャドバWB）のPark / Battle事例を、任意のMobile GameにおけるMagicOnionやServer authoritative設計の普遍的最適解へ一般化しない。採用判断はCygames内の実績、Unityとの親和性、拡張性、Cysharpの協力、Title要件を含む当時の条件に依存する。

## 1. RewriteのGoal — 「前作が動く」より今後の変更Cost

シャドバWBは前作Shadowverseの後継Titleだが、技術方針として前作の設計・Programをそのまま流用するのではなく、新規Titleとして再構築する方向を選んだ。理由は今後の長期運用を見据え、通信、Battle Logic、Tooling、Test等を含む技術要素を見直す必要があったためである。

講演冒頭ではCygamesのMobile Gameで利用している技術として、uGUI、URP、GitHub、CRI Sofdec、Jenkins / GitHub Actions、MagicOnion、Master Memory、Wwise、R3 / UniTask等が挙げられる。しかし資料の主眼はTechnology Listではなく、**Title要件に対してどこを作り直し、何をClient / Server / Toolへ置くか**というArchitecture判断にある。

前作運用中にもBattle LogicのServer移行は検討されたが、運用中Titleへ特大改修を入れる難しさがあった。後継Titleの再構築時点は、この種のBoundaryを変える好機でもあった。

## 2. Park — Realtime通信の選定は「機能が多いもの」を選ぶ問題ではない

Parkは複数UserがRealtimeに交流し、BattleやMini Game、Tournament、Guild Lounge等へつながる空間である。将来の拡張や細かな調整を見据え、通信技術には単なる接続機能以上の柔軟性が必要だった。

![Realtime Server Technology Selection](./images/svwb_arch__technology_selection_ja.svg)

*図: 講演で比較された外部Service / Node.js / MagicOnionの選定軸を、数値Scoreを発明せず定性的に再構成。*

SourceはPhoton等の外部Service、前作で利用したNode.js、MagicOnionを比較する。MagicOnionについて重要なのは次の点である。

- Unityとの親和性が高い。
- Server側もC#で書けるためClient / ServerでCodeを共有しやすい。
- 非同期Method Callとして通信を扱える。
- 通信以外のGame機能は自前実装が必要だが、その分Game要件へ合わせて拡張しやすい。
- 採用当時は長期運用実績がなかったが、開発元Cysharpの協力で補う判断をした。

つまり「既製機能が最も多い」ことを優先したのではなく、**今後のGame要件へ追従できるControlと、Unity / C#開発体制との整合**を重視した選定である。

## 3. Park Architecture — HubへGame Logicを詰め込まない

![Park + MagicOnion Architecture](./images/svwb_arch__park_magic_onion_ja.svg)

*図: Client / Hub / Park Game Loopの責務分離を示す既存V2 Figure。*

MagicOnionのHubはClientと1:1で、切断時に破棄される。一方、Parkの空間には複数Playerが所属し、Coordinate同期やTournament進行等のSpace単位処理が必要になる。

そこでHubをPark Logicの実行場所にせず、Server側に**Spaceへ紐づいたGame Loop**を持たせる。ClientからHub Methodが呼ばれ、HubはPark Processを非同期に呼び出す。

```text
Client A ─┐
Client B ─┼─ MagicOnion Hub ─→ Space A Game Loop
Client C ─┘

Client D ─── MagicOnion Hub ─→ Space B Game Loop
```

実際のPark Serverは1台で複数Spaceを管理し、Spaceごとの処理を並列実行する。Transport SessionのLifetimeとWorld / Space SimulationのLifetimeを分離することで、通信LibraryのObject ModelにGame Architecture全体を引きずられない。

## 4. 前作Battle — Client / Server双方にLogicがあるCost

前作Shadowverseでは、Battle LogicをClient側とServer側の双方が保持していた。ClientはCard能力、Solo Play時AI、制限時間、切断勝敗判定等を担い、操作感やUXを成立させる一方、Serverとも整合性を検証する必要があった。

この構成では次の課題が生じる。

- Client改ざんによる不正処理や通信Parameter解析による情報取得を考慮したAnti-cheat Flowが複雑になる。
- 非公開情報を意識しながらClient / Opponent / Server間で整合性を取る必要がある。
- AI思考速度が端末Specへ依存し、負荷が発熱につながるCaseもある。
- 相手の通信状況が自身の進行へ影響しやすい。
- Logicを複数箇所に持つことで実装・検証Costが増える。

この問題は「Network Libraryを変える」だけでは解けない。**BattleのAuthorityをどこへ置くか**を変える必要がある。

## 5. Server Authoritative — Battle LogicとPresentationを分離する

![Battle State / Event Streaming](./images/svwb_arch__battle_streaming_ja.svg)

*図: Client操作 → Server Logic → 計算結果 / 演出情報 → Client Presentationの既存V2 Figure。*

シャドバWBではBattle LogicをClientから完全にServerへ移し、Client側をInputとPresentationへ寄せる。通信にはMagicOnionを採用する。

基本Flowは次のように簡潔になる。

1. ClientがCard操作をServerへ送る。
2. ServerがCard能力等のBattle Logicを実行する。
3. 計算結果と再生すべき演出情報を各Clientへ送る。
4. Clientは受け取った結果に基づいてUI / Animationを再生する。

![Server Battle Logic Boundary](./images/svwb_arch__server_battle_logic_ja.svg)

*図: Server側Domain LogicとClient PresentationのBoundaryを示す既存V2 Figure。*

この移行でAnti-cheat Flowが簡潔になり、AI思考が端末Specに依存しにくくなる。SourceはAI Adviceへつなげられる安定性、実装Cost低減、相手の通信状況に関係なくBattleを進めやすくなる点も利点として挙げる。

## 6. New Failure — 正しいServer化が操作感を悪くする

AuthorityをServerへ集約すると、新しいCostが発生する。Cardを操作するたびに計算結果を得るための通信待ちが入り、単純に待つとUIやCardの反応が遅れ、BattleのTempoや手触りが悪化する。

![Server Migration Trade-off](./images/svwb_arch__server_migration_tradeoff_ja.svg)

*図: Dual LogicからServer authoritativeへの移行で解消する問題と、新たに生まれるLatency / UX問題を再構成。*

ここがArchitecture議論として重要である。Server authoritativeはSecurity / Consistencyを改善しても、**UX Costを消してくれるわけではない**。

講演では、通信待ちで演出が止まったように見えないよう最大限最適化し、Card / UIの当たり判定を可視化して、通信等が操作を妨げているか確認しながら改善する。最終的にはNetwork FlowとPresentation Tempoを両方調整する必要がある。

つまり「正しいStateをServerに置く」と「Userが気持ちよく操作できる」は別のRequirementで、両者を同時に満たす設計が必要になる。

## 7. Shared Logic / Automation — Serverへ移した後も二重実装を増やさない

Client / Server双方でC#を使えることは、単なる言語統一以上の意味を持つ。Battleで共有できるDomain定義やData Contractを共通化し、Server-specificな処理とClient Presentationを明確に分けやすくなる。

またSourceではServer移行によって自動Debug等も効率化できたとまとめている。Authoritative Logicが一箇所に寄ることで、同じBattleを再現・検証するための入口を揃えやすくなる。

Generator / Automationの考え方も、Client / Server間のGlueや重複定義を手作業で同期するCostを抑えるために重要である。Architecture再設計ではRuntime性能だけでなく、**運用中にCard能力やGame Ruleを増やし続ける開発Cost**を小さくする必要がある。

## 8. Park / Battleを貫く設計原則

ParkとBattleは異なる機能だが、講演のDecision Trailには共通点がある。

| 観点 | Park | Battle |
|---|---|---|
| 長期運用 | Space / Event拡張へ対応 | Card / Rule追加へ対応 |
| Authority | Space Game LoopをServerで管理 | Battle LogicをServerへ集約 |
| Communication | MagicOnion HubをTransportとして利用 | MagicOnionでInput / Resultを伝送 |
| Client責務 | 入力・表示・Realtime interaction | 入力・UI・Animation / Presentation |
| Risk | Server負荷 / Space管理 | Network待ちによるUX低下 |
| Tooling | 負荷計測しやすい環境 | 自動Debug / Test効率化 |

共通しているのは、Frameworkの都合にDomainを合わせるのではなく、**Game RequirementからAuthority / Lifetime / Shared Logic / Presentation Boundaryを決める**ことである。

## 9. 主要ポイント

- 後継Titleでは「前作Codeがある」ことと「前作Architectureを継承すべき」を分けて判断する。
- MagicOnion採用はUnity / C#親和性と拡張Controlを重視した当時のTitle-specific Decisionである。
- HubのLifetimeとPark SpaceのGame Loopを分離し、Transport ObjectへDomain Logicを詰め込まない。
- Battle LogicをServerへ集約するとAnti-cheat / AI安定性 /実装Flowを簡潔にできる。
- Server authoritative化はNetwork LatencyによるUI / Tempo低下という新しいFailureを作る。
- Authority移行後もClient Presentationを止めないため、通信・演出・Hit areaの観測と調整が必要になる。
- C#共有とAutomationはRuntimeだけでなく、長期運用時の二重実装・Debug・変更Costを減らすための設計である。
