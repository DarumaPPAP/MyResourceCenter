# 大阪・関西万博における大規模イマーシブシステム構築 — LBE現場でGame Audio Engineを運用へ落とす

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_24_pages
coverage_status: complete
language: ja
source_id: 1ky7YRXXV0xMdgeAxXSIb1v1k9zJN2JZy
document_id: DOC-5850A0B20F1B
-->

## この資料で分かること

- LBE（Location Based Entertainment）が、家庭用Game Audioと異なる制約をどこに持つのか。
- `vaud Studio` / `vaud Runtime`を分離し、Sound DesignerのLive Editと現場Runtimeをどうつなぐか。
- Speaker / Haptics / 映像Server / 外部DeviceをOSC・UDP・DMX・SMPTE等で統合する考え方。
- 現場で見つかった「見えない・同期できない・更新が大変・落ちるのが怖い」を、Monitor / Control / Updater / Watchdogへ順番に変換した運用設計。
- Game由来Audio Engineの柔軟性と、内製Engine的な短いFeedback LoopがLBEで効いた理由。

## 情報境界

本NoteはGoogle Drive原本PDF 24ページのText Layerを全範囲Reviewして再構成した。`3か月で180か所`、Speaker / Haptics Channel数、現場構成はこの大阪・関西万博案件のSource Factであり、一般的なLBEの標準構成や性能保証へ拡張しない。`vaud®`の内部実装詳細もSourceに記載された範囲だけを扱う。

## 1. LBEは「固定規格へ実装するAudio」ではない

資料が最初に置く制約は、LBEでは会場ごとにSpeaker配置・音響特性・自然環境・他Systemとの接続条件が変わることだ。7.1.4chのような固定Formatへ収めれば終わる問題ではなく、現地で成立するTopologyそのものを毎回作り直す必要がある。

さらに作業時間が短い。資料では1週間取れれば良い方で、数時間で納品するCaseもあるとされる。つまり設計上重要なのは「最終構成を早期に固定する」ことではなく、**現場で変化しても修正できるControl Surfaceを持つこと**である。

外部連携対象としてdisguise、BrightSign、Q-SYS、TouchDesigner、Max、Dante等が挙げられており、Audioだけで閉じないこともLBE特有の前提になる。

## 2. 万博案件の要求 — AudioだけでなくHapticsまで同時に扱う

超時空シアターではSpeaker / Subwooferに加えMeta Quest 3側の3D Virtualizationを扱う。ANIMA!ではSpeaker / Subwooferに加え、床型HapticsがGroup 1 = 108ch、Group 2 = 128chと大規模になる。

ここで重要なのはChannel数そのものではなく、**異なるOutput Systemを同じ演出Timelineへ載せること**である。Audio Engineを単なるMixerとしてではなく、Realtime Event / Parameter / Sequence / External Controlを持つ演出Engineとして使う理由がここにある。

## 3. `vaud Studio` と `vaud Runtime`を分ける

![LBE Immersive Audio Architecture](./images/cedec2026_004_immersive_system_ja.svg)

`vaud®`はSound Designer側の`vaud Studio`と、発音を担当するApplication側の`vaud Runtime`へ役割を分ける。StudioでAsset Fileを構築し、Runtimeへ渡すだけでなく、TCP/IP経由でRemote Control / Live Editingを行える。

この分離によりProgrammerが毎回Audio Parameterを書き換えなくても、Sound Designer自身が現場Speakerを聞きながら3D軌跡や演出Timingを調整できる。資料では音源の3D軌跡をTool上で個別編集でき、現場側Rendererの再生状況もBackstageから確認できる構成が示されている。

## 4. Live Editを「現場Feedback Loop」にする

![Live Edit Loop](./images/cedec2026_004_vaud_live_edit_loop_ja.svg)

LBEでは、Editor上で正しい音が現場で正しいとは限らない。Speaker位置、会場反射、観客位置、映像Timingを含めて初めて判断できるため、Authoringと試聴を離してはいけない。

資料の構成は次のLoopになっている。

```text
Sound Designer
    ↓ edit
vaud Studio
    ↓ remote / asset / parameter
Renderer + vaud Runtime
    ↓ actual venue output
Speaker / Haptics / external devices
    ↓ listen / observe
Sound Designer
```

このLoopが短いほど、現場での「少し遅い」「動線と合わない」「映像とずれる」といった問題をその場で修正できる。

## 5. 外部Systemとの接続をEngine機能として持つ

Sourceで列挙されるInterfaceはOSC、UDP、DMX512、SMPTE、Audio over IP（ASIO）等である。外部SensorからOSCでStart / Stop / Parameter Controlを受けるだけでなく、vaud側からOSC送信も行える。

つまりAudio Engineは受動的なPlayback Deviceではなく、演出全体の一Componentとして双方向に振る舞う。照明・風・映像・Sensor等とEventを共有できることで、Audio担当だけの局所最適から抜けられる。

## 6. 現場のFailureを1つずつOperation機能へ変える

![Field Iteration Hardening](./images/cedec2026_004_field_iteration_hardening_ja.svg)

ANIMA!の現場では、初期構成から最終構成までにProblemが順番に見つかっている。

| 現場の問題 | 追加した仕組み | 目的 |
|---|---|---|
| Rendererがどう発音しているか分からない | Monitor | 再生状態をBackstageから確認 |
| 本物の映像を見ないとTimingを取れない | disguise制御 / Monitor | Audioと映像を同じ観測面へ載せる |
| 個々のSystem Updateが大変 | Updater | 複数PC / Rendererへの更新を一括化 |
| 長時間運用でApplicationが落ちないか不安 | Watchdog | 稼働監視と復旧可能性を上げる |

この順序が重要で、最初から巨大な運用基盤を作ったのではなく、**現場で観測されたFailureを次のSystem要件へ変換している**。

## 7. `3か月で180か所` — 内製Engine的アプローチの意味

Sourceでは超時空シアターとANIMA!を通じ、3か月で180か所のSystem修正を行ったとされる。これは一般的な開発Velocity Benchmarkではない。重要なのは、Engine制作者が現場近くにいて、Issue発見からEngine / Tool修正までのFeedback Pathが短かった点である。

LBEのように未知条件が多い現場では、「完成済みMiddlewareを変更せず使う」よりも、必要な範囲を迅速に変えられるOwnershipが価値を持つCaseがある、というProduction Evidenceとして読むべきである。

## 8. 最適な試聴環境はQuality Infrastructure

資料の結論は、Game由来Audio Engine、内製Engine的な対応速度、最適な試聴環境の3点に集約される。

ここで試聴環境は単なる便利機能ではない。Sound Designerが実映像・実Speaker・実Hapticsを観測しながらEditできることが、演出Qualityそのものを上げるInfrastructureになっている。

LBEでGame Audio Engineが効いた理由は、Game用という名称ではなく、**Realtime Parameter Control / Event / Remote Edit / External Integration / Iteration**という性質が現場要求と一致したからである。

## 9. Productionで持ち帰るDecision Trail

```text
会場ごとに条件が違う
    ↓
固定Format前提を捨てる
    ↓
Realtime Engine + Live Editを採用
    ↓
外部SystemをProtocolで接続
    ↓
現場FailureをMonitor / Updater / Watchdogへ変換
    ↓
試聴・修正Loopを短くする
```

Sourceから持ち帰るべき中心知見は、Audio Algorithm単体ではなく、**未知条件の多い現場で修正可能性をSystem Designへ組み込むこと**である。
