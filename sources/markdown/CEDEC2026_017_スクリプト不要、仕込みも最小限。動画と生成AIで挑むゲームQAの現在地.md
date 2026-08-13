<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, GameQA, Agent, Skill, VLM, Navigation, ImitationLearning, Automation
level: architecture / production AI
source_format: PDF
source_scope: partial
coverage_status: partial
language: ja
-->

# スクリプト不要、仕込みも最小限。動画と生成AIで挑むゲームQAの現在地

## この資料で分かること

この講演は「LLMにGameを全部遊ばせればQAできる」という話ではない。現在のAIは速さ・賢さ・操作能力が同一Modelに揃っていないという前提から、**Planを作る基盤Model、再利用可能なSkill、実際の操作を担う専用Model / APIを分離し、失敗からのRethinkとNavigationを別Capabilityとして足していく**Architectureを構築している。

対象も最初から全QAではない。通しPlay、Regression、修正確認、探索、負荷、Performance等を列挙した上で、まずは**指示が明確で、何度も繰り返す価値は低いが確認が必要な機能Check**をTargetにする（pp.9-12）。都度Scriptを書くには費用対効果が悪い領域をAIへ寄せるDecisionである。

> **Coverage note:** 175ページのText Layerを構造Scanし、主要Clusterをページ単位で再Reviewしたが、全Figure / Video FrameのVisual QAは未完了。そのため`partial / provisional`として扱う。

![Plan / Skill / Do と Rethink](images/cedec2026_017_plan_skill_do_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.18-29, 43-66, 108-135）。*

---

## Plan / Skill / Do — Model能力を役割で分ける

資料では今のAIを、速いが少し弱い専用Modelと、賢いが遅い基盤Modelに分ける（pp.18-20）。一つのModelへ全部を求めず、

- **Plan:** 基盤ModelがGoalをTodoへ分解する。
- **Skill:** Game固有の再利用可能な手順 / Capabilityを提供する。
- **Do:** 専用ModelやPad APIが実際のActionを行う。

という3層へ分ける（pp.21-25）。

例として「やくそうを買ったら所持金が減ることを確認」を、現在Location確認、所持金確認、Shop移動、Price確認、購入、再確認、減少検証へ分解する（p.22）。

### SkillはGame固有SemanticとLow-level操作をつなぐ

TodoをそのままPad入力へ落とすと、基盤ModelがGame固有の操作まで毎回推論する必要がある。そこでSkillとして、

- `GetCurrentLocation`
- `GetCurrentMoney`
- `MoveTo(道具屋)`
- `GetPrice(やくそう)`
- `BuyItem(やくそう)`
- `VerifyLessThan(A,B)`

のようなSemantic Capabilityを用意する（p.27）。

一方、Skill内では`Pad.Push(...)`や`Pad.SetLeftStick(...)`のようなLow-level APIへ降りる（p.51）。

つまりSkillは「Prompt Template」だけではなく、**AgentがGameを扱うためのDomain Interface**として機能する。

## Main Loop — Screenから次Actionと理由を生成する

基本Loopは現在のGame Screenを基盤Modelへ渡し、Goal / Todo、利用可能なSkill / APIと合わせて次Actionを作り、実行後のScreenを再観測する（pp.43, 48, 54）。

資料ではActionだけでなく**AIの行動理由**も出す。これは後述する「はまり」の原因分析に重要になる。

## Verify — 実行したことと、検証できたことを分ける

購入Actionが成功したように見えても、「所持金が減った」ことのEvidenceが一つだけでは判断できない。資料では購入前所持金、購入後所持金、価格等のEvidenceを集め、VLMで確認する例を示す（pp.64-66）。

ここでPlan完了の自己申告とQA Resultを分けている。**Agentが『終わった』と言うことと、Test Assertionが成立したことは別**である。

---

## SkillをVideoから作る

Skill authoringをEngineerのHand Codingだけにすると、「Script不要」というGoalへ戻れない。そこでPlay VideoとPad InputからSkillを作る（pp.79-81）。

資料では2種類を示す（pp.82-83）。

| Skill type | 表現 | 特徴 |
|---|---|---|
| 手順書Skill | Natural LanguageのTodo + Action | Actionは参考で、Agentが必ず従う必要はない |
| Script Skill | Python Code | よりDeterministicな再利用処理 |

手順書SkillはTodoに「答え付き」で実行させるイメージで、やくそう購入Video・どくけしそう購入Video等から手順を抽出する（pp.84-90）。Script SkillもVideoと手順書からPythonへ生成する例がある（p.96）。

さらにVideo + Operation Logから、一部区間だけを**再利用可能なSubroutineとして自動抽出**する方向まで進めている（pp.104-105）。

この設計の意味は、Skill Libraryを事前に全部Engineerが定義するのではなく、**実PlayのDemonstrationから増殖可能にする**ことにある。

---

## Failure — Historyを増やせば賢くなる、とは限らなかった

この講演の重要な部分は、失敗案を捨てていることにある。

例では、決定ButtonがBなのに基盤ModelがAを推奨し、同じ画面へ戻るたびに何度でもAを押し続ける（pp.108-113）。同じ質問へ同じ答えを返すためである。

### Attempt 1: Historyを渡す

最初は過去Logを渡す。しかし大半のHistoryは「上を押したら上へ動いた」のように今回の失敗と無関係で、情報を渡しすぎると処理が遅くなり精度も落ちる（pp.116-120）。

### Attempt 2: HistorySummary / Memory / Suspicion

重要Historyだけを要約する`HistorySummary`も試すが、以前Aで失敗した情報を渡しても「再度Aを試す」と判断するCaseがあり、十分に解決しなかった（pp.121-124）。

さらにMemory Context、Suspicion Context等を追加したが、AIのRecognition自体が間違っていると誤った情報を積み重ね、Confidenceだけ強くなるCaseもある（pp.125-127）。

最終的にこれらを**信頼性が低い割に重い**として削除する（p.128）。

これは非常に重要なRejected Alternativeである。

> Contextを足すこと自体を改善とみなさず、Costと信頼性が悪ければ削る。

## Adopted: はまりを許容し、外側からRethinkする

最終DesignではMain Loopを軽量なまま保ち、多少同じActionを繰り返すことを許容する。その代わり別Systemが停滞を監視し、同じTodoが一定Step以上続いたら**自己申告を無視してRethinkを強制発動**する（pp.129, 133）。

Rethinkには現在TodoのHistoryとTodo Listを渡し、「停滞原因を分析し、次に試すApproachを特定して」と基盤Modelへ依頼する（pp.134-135）。

これはMemory-heavy Agentより、**Fast inner loop + Slow recovery loop**を選んだArchitectureと整理できる。

---

## Movementを別問題として切り出す

Menu QAと違い、3D World移動は連続Inputと長い時間軸を扱う。講演後半ではこれを`navigate_query` Skillへ分離し、Offline Navigation GraphとReplayを組み合わせる。

![Navigation推論Pipeline](images/cedec2026_017_navigation_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.139, 141, 151, 157, 161, 165, 169-173）。*

### Recorder — VideoとInputを同じTimelineへ残す

Application RecorderはGameを例15 FPSで録画してMP4へし、Controller Stateを同名JSONへ保存する。Button / Analog Inputに加え、取得可能ならPlayer PositionやCamera Direction等の`game_status`も任意で保存する（p.139）。

このDataからOfflineでNavigation Graphを作る。

### Query → Grounding → A* → Timeline

Navigation Flowは、

`navigate_query` → Navigation Graph discovery → Player位置Grounding → Goal位置Grounding → A* Path Search → Timeline（連結Video + Operation Log）

という構成（p.141）。`navigate_query` APIはTargetと任意Locationを受け取る（p.151）。

Goal GroundingではNatural Language GoalをLLMでVisual Contextへ展開し、VLM / Visual Foundation ModelでFrameを再Rankingする例がある（p.157）。

### ReplayとRecovery

生成TimelineはそのままInput ReplayするModeと、Model InferenceでReplayするModeを持つ（p.161）。Raw replayはData収集に便利で、InferenceはRecoveryに使える。

自動Data収集ではReplay Systemを使い、Human Recordingだけに依存しないData生成へ進める（p.165）。

## Imitation Learning — Recovery可能なNavigationへ

学習側では一般的なGCBCとの差として、

- 凍結済みVisual Foundation Model
- Current Feature + Delta Feature + Goal Feature
- Action Chunk予測
- Label Shift Training
- Horizon-based Goal Sampling
- Loading Screen対応
- Source別 / Play区間Tag別Weighted Sampling
- GPU Data Augmentation

を挙げる（p.169）。

講演内のTraining Exampleは、500 steps、batch 1024、200 epochs、30秒Videoあたり900 samples、約4.8時間のGameplay Data、A6000、Training 6〜12時間以内（p.171）。これはSource上の条件であり、一般Benchmarkではない。

Golden Pathから離れすぎるとFailure率が上がり、より精度を上げるならGCBC向けDAgger Data Collection Pipelineが必要とする（p.173）。同SlideではDARPによる15〜46%改善を紹介しつつ「現在検証中」としているため、本Noteでも採用済みResultとは扱わない。

---

## Architectureとして持ち帰ること

1. 一つのModelへPlan / Domain Knowledge / 操作速度を全部要求しない。
2. SkillをGame Domain Interfaceとして設計し、Videoから増やせるようにする。
3. Agentの自己申告とQA Assertionを分離する。
4. Context / Memory追加はCostと精度を測り、悪ければ削る。
5. Fast inner loopへRecovery Logicを詰め込まず、外側のRethinkへ逃がす。
6. 3D NavigationはUI操作と別Capabilityにし、Graph / Grounding / Replay / Imitation Learningを組み合わせる。

## 情報境界

本NoteはText Layerと重点Page Reviewに基づく`partial` Knowledge。Video DemoのVisual Result、全Page Figureの細部、Model Accuracy全体は未検証。Training値・DARP改善率等は講演内条件 / 引用であり、再現Benchmarkとして一般化していない。
