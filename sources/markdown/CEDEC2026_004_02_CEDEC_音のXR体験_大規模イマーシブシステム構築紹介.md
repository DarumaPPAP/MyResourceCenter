<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, ImmersiveAudio, LBE, vaud, SpatialAudio, Watchdog, LiveEditing
level: production / architecture
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# 大規模イマーシブシステム構築 — LBEで音響Systemを「現場運用」まで成立させる

## この資料で分かること

Location Based Entertainment（LBE）のAudio Systemは、家庭用Gameや映画館向けFormatとは違う制約を持つ。資料では、**規格化されたChannel Layoutがない、気温や気候など物理環境の影響を受ける、現場作業時間が数時間〜1週間程度しかない、複数Vendor Toolを横断する**という条件を前提に、大阪・関西万博のImmersive展示を構築した事例を扱う（p.4）。

そのため設計対象はAudio Renderingだけではない。Designerが現場で音を聞きながら修正できるLive Editing、複数Rendererへの更新配布、Watchdogによる監視、外部制御Protocolまで含めて一つのSystemとして作っている。

![大規模イマーシブAudioの運用構成](images/cedec2026_004_immersive_system_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.7, 10, 13, 15, 18, 21-22）。*

---

## LBEでは「Speaker Format」より現場条件が先に来る

資料が最初に置いている重要な前提は、7.1.4chのような固定Formatが存在しないことである。空間形状、Speaker設置位置、電源・Network、気温・気候、施工Scheduleによって毎回条件が変わる（p.4）。

加えてdisguise、BrightSign、Q-SYS、TouchDesigner、Max、Dante等、Audio外のSystemとも接続する必要がある。つまりAudio Engineは閉じたRendererではなく、**展示Systemの一Componentとして外部制御へ開いている必要がある**。

## ANIMA! — 多Channel出力を一つのAuthoring環境へ集約する

資料ではANIMA!の構成としてSpeaker 18ch、Subwoofer 2ch、複数PC / Amp / Haptics Speakerを示し、独自System `vaud®` を採用している（p.7）。

vaudはPCM / OPUS、Audio Input、Random Parameter / Random Playback、Branch Playbackに加えて、OSC / UDP、DMX512、Audio over IP（ASIO）等を扱う（p.10）。

重要なのはFeature数ではなく、**Audio再生・外部演出制御・Network接続を一つのAuthoring / Runtimeへ寄せる**ことで、現場の変更へ対応しやすくしている点である。

## Live Editing — Designerが現場で直せること自体がArchitecture要件

LBEでは完成したBuildを持ち込んで終わりではない。資料では、Sound DesignerがSpeakerの音を聞きながらLive Editし、Backyard側PCのRendererをRemote操作する構成を示している（p.13）。

実際に「超時空シアター」「ANIMA!」を通して、3か月で180か所のSystem修正を行った例が示されており（p.15）、制作者が近くにいて即座に変更できることが対応速度に直結している。

この数字は、Runtime性能よりも**Change Costを下げるToolingが展示品質を支える**ことを示すProduction Evidenceである。

---

## Rendererを増やした後に必要になるUpdater / Watchdog

初期環境ではDesigner PC、Renderer PC、Monitor等を個別に扱う構成だったが（p.18）、運用を進める中でUpdaterを構築し、複数Backstage PC / Rendererへ更新を配る形へ拡張している（p.21）。

さらにWatchdogを導入し、Renderer状態を監視する（p.22）。

これは分散Systemで典型的な変化である。

1. Renderingを複数Machineへ分散する。
2. Machine数が増えることでVersion同期が問題になる。
3. 更新配布をUpdaterへ集約する。
4. 長時間運用のFailure検出をWatchdogへ分離する。

Audio Engineの機能だけではなく、**DeployとRecoverabilityまで含めて展示Systemを完成させる**必要がある。

## この事例から読み取れる設計判断

- 固定Channel Formatを前提にせず、現場形状へ合わせてAudio Topologyを組む。
- OSC / DMX / UDP / AoIP等、周辺Systemとの接続を最初からArchitectureへ含める。
- DesignerのLive Editingを「便利機能」ではなくProduction Requirementにする。
- Renderer分散後はUpdaterとWatchdogを独立Componentとして追加する。
- 展示中の変更頻度が高い場合、Build性能だけでなくChange / Deploy / Recovery Costを測る。

## 情報境界

本文は講演Evidenceに含まれるSystem構成と運用事例を再構成した。実際のNetwork Address、冗長化方式、各RendererのHardware Spec等、Evidenceで確認できない詳細は追加していない。
