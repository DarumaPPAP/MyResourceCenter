<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, Audio, Wwise, RIGDOCKS, RIGDRED, Whisper, UnrealEngine5, Automation
level: production / tooling
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# UE5 × RIGDOCKS — 自社専用System「RIGDRED」へ育てるAudio Workflow

## この資料で分かること

この資料は、一つの巨大Toolを最初から設計した事例ではない。Wwise / Reaper等の反復Operationを小さく自動化する`RIGDOCKS`から始め、Voice transcription、UE5接続、録音支援、Slack連携などを積み重ね、Production専用System `RIGDRED`へ育てている。

中心にあるのは、**Sound Designerが日常WorkflowのBottleneckを自分たちのToolへ取り込み、Automationの境界を段階的に広げる**考え方である。

---

## RIGDOCKS — Wwiseの繰り返し操作を構造化する

RIGDOCKSでは、Reaperで作ったWaveformを出力し、Wwise ObjectへImportし、Event / Bankを生成する一連の作業を自動化している。成長後はContainer、Game Sync、Project仕様に応じた構造生成、自動Namingまで扱う（p.12）。

これは単なるMacroではない。Wwise Project内のNaming Rule、Object Hierarchy、Event Assignment等の**Project ConventionをExecutable Ruleへ変えている**。

### Automationが保持するもの

- ReaperからのWave出力。
- Wwise Object作成 / Import。
- Play / Stop Event等の生成。
- Container / Game Sync生成。
- Naming Ruleの自動適用。
- Bank Generate等の定型処理。

この種のToolの価値はClick数削減だけでなく、Manual手順に混ざるVariationを減らせる点にある。

## AI transcription — Voice QAをWorkflowへ統合する

RIGDOCKSの拡張では、OpenAI WhisperによるAI文字起こしを導入し、NVIDIA CUDAを使った処理環境でScriptとの比較を行えるようにしている（p.24）。

ここでAIは独立したDemoではなく、**収録Voiceと台本を比較する既存QA Workflowへ埋め込まれるComponent**として扱われる。

## Unreal Engine 5へ接続する

SystemはUE5との接続にも拡張され、C++ / Blueprintを使う経路が示されている（p.38）。Wwise Authoring Tool内で閉じていたAutomationをGame Engine側へ接続することで、Audio AssetとRuntime Contextを一続きで扱える範囲が広がる。

---

## RIGDRED — 録音現場の手順をSystem化する

RIGDRED側ではRecording TrackをTree階層へ自動生成し、Take名を`TrackName_連番`で自動Renameする等、収録現場の操作を規則化している（pp.58, 64）。

また結果をSlackへ送る課題も扱っており、Tool内処理をTeam Communicationへ接続する（p.47）。

### Tooling Architectureの変化

| Stage | 解いている問題 |
|---|---|
| 小さなWwise Automation | Click / Naming / Event作成の反復 |
| RIGDOCKS | Project Ruleを含むSound Asset Pipeline |
| AI transcription | Voiceと台本の検証支援 |
| UE5 connection | AuthoringとRuntime Contextの接続 |
| RIGDRED | Recording / Naming / ReportまでProduction Workflow化 |

重要なのは、最初から全工程を置き換えなかったこと。小さなAutomationを現場で使い、必要なContextとRuleが蓄積された結果としてSystem境界が広がっている。

## Toolを成長させるための原則

1. 手間が繰り返される場所を小さなAutomationとして切り出す。
2. Project ConventionをToolへ入れ、結果のVariationを減らす。
3. AIは単独Featureではなく既存QA Flowへ接続する。
4. Authoring Toolだけで閉じず、必要になった時点でGame Engineへ境界を広げる。
5. Recording / Reporting等、最後に人へ戻るOperationも設計対象にする。

## 情報境界

本文はEvidence Ledgerに残るRIGDOCKS / RIGDREDの成長過程を再構成した。内部通信Protocol、全機能一覧、各Automationの削減時間などEvidence外の情報は補完していない。
