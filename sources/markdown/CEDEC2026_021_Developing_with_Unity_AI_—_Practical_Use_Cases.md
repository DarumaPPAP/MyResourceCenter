<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, UnityAI, AgenticAuthoring, UnityCLI, MCP, Testability, ShaderGraph, AssetGeneration
level: production / agentic authoring
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# Developing with Unity AI — Practical Use Cases

## この資料で分かること

この講演は「Unity Editorの中にChat UIを置く」ことをUnity AIの完成形としていない。中心にあるのは、**Editor外からもProjectへアクセスし、CLI / API / Source Control / Compute / Web Dashboardを同じProduction Pipelineへ接続するAgentic Authoring**である。

DemoはGame Logicだけでなく、Sprite、SFX、Particle System、Shader、Terrain、3D Model、Editor Toolまで横断する。一方で、生成速度そのものより後半で強調されるのは**Testability / Observability**である。Agentが大量の変更を行えるほど、再現・検証・可視化ができない機能は保守不能になる。

![Unity AIのAgentic Authoring Pipeline](images/cedec2026_021_unity_ai_agentic_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.3, 5-6, 18, 55, 66, 69, 75）。*

---

## Agentic Authoring — Editorの内外をまたぐ

資料ではUnity AIを、Editor内の補助機能だけではなく、Editor外からも扱えるAgentic Authoringとして位置づける（p.3）。Domain ReloadやEditorの状態をまたいで作業するため、Agent側からUnityの状態へアクセスできるControl Planeが必要になる。

構想されるProduction Pipelineは、単一APIを中心に、

- Project / Editor Access
- Event
- Automation
- Integration
- Web Dashboard / Deep Link
- Source Control Plugin
- Compute Plugin
- CLI

を接続する（p.5）。

Unity CLIはClosed Betaとして、外部ToolやAgentがEditor / Project操作へ入る一つの入口として紹介される（p.6）。重要なのはCLI自体ではなく、**人間のGUI操作だけに閉じていたUnityをAutomation可能なSystemとして扱う**方向である。

## Human-ledとAgent-ledを使い分ける

開発Approachは一種類ではない。資料では対話的なHuman-ledと、Agentが自律的に進めるAgent-ledを使い分ける（p.18）。

Human-ledは方向性・品質判断・曖昧な要件の詰めに向き、Agent-ledは明確なGoalに対する反復実装やAsset生成へ向く。AIを一律に自律化するのではなく、**Taskの不確実性と検証可能性に応じてAutonomy Levelを変える**。

---

## Use Case 1 — Mirror Mage: 方向性を早く可視化する

Mirror MageではGame概要からPrototypeを作り、Visual Direction、Retro Game風Effect、情報密度等をPromptとIterationで調整する（p.21）。

ここでAIの価値は完成Assetを一発生成することではなく、**Design Conversationを実際に動くPrototypeへ短いLoopで変換する**ことにある。

## Use Case 2 — Dungeon Match Heroes: Code外も同じLoopへ入れる

Dungeon Match HeroesではPuzzle / RPG設計に加えて、Character Image、SFX、Particle System、ShaderまでAI支援を広げる（p.30）。Sprite Sheet生成・加工（p.41）、SFX生成 / Edit（p.44）も同じWorkflowに含む。

この構成は「Coding Agent」と「Asset Generation Tool」を別々に運用するより、Game Contextを共有したまま複数Asset Typeを反復できる。

## Use Case 3 — Drift Mayhem: Editor操作とRuntime Behaviorを往復する

Drift MayhemではEditor Operation、Terrain / Shader生成、Vehicle Behaviorの実装・改善までをAI支援で反復する（p.48）。

特にShader Function Reflection APIの例では、HLSL FunctionをCustom Nodeとして扱いShader Graphへ接続する（p.55）。CodeとVisual Authoring Toolの境界をAgentがまたげるようにする例である。

3D Model生成・Import後には、生成Texture / Import問題へ`glTFast Tweaks`で対処する例もある（pp.61, 64）。つまり生成APIのResultをそのままFinal Assetとせず、**Import / Repair / Project Convention適合までWorkflow化**する必要がある。

---

## Mesh Slicer — AI開発で最も重要なのはTestabilityだった

Mesh Slicerの例では、仕様からMCP / Agent経由で機能を作り、実装後の不具合特定まで行う（p.66）。ここで講演が強く押し出すのがTestabilityである。

AIが実装した機能にBugがあったとき、Agent自身が

1. Failureを再現する。
2. Testを実行する。
3. 中間状態を可視化する。
4. 問題箇所を絞る。
5. 修正後に同じTestで再確認する。

Loopを回せる必要がある（pp.69, 75）。

これはAgentic Developmentの設計原則になる。

> **Agentに実装権限を増やすほど、System側はTest / Observe / ReproduceのInterfaceを増やす必要がある。**

## Productionへ持ち帰る設計判断

- UnityをGUI-only ToolではなくAPI / CLI / Eventを持つAutomation Surfaceとして設計する。
- Human-led / Agent-ledをTaskごとに切り替える。
- Code生成とAsset生成を同じProject Contextへ接続する。
- Generated AssetはImport / Repair / Convention適合まで含めて完成とする。
- Agentが作る機能には再現可能なTestと観測点を先に用意する。
- Debug Loopを「人が画面を見て直す」からAgentが再現・可視化・検証できる形へ変える。

## 情報境界

Unity CLIは講演時点でClosed Betaとして紹介された内容。各AI機能の製品提供状況や現在のUnity製品仕様はこの資料の範囲外であり、講演以後の一般知識で更新していない。Demoは実践例であり、同じPromptやAgent構成が全Projectへ適用できることを意味しない。
