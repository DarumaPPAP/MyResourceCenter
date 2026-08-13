<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, Unity, URP, RenderGraph, Stencil, AssetPipeline, EditorTools, AICentric, ClaudeCode, Codex
level: production / architecture
source_format: PDF
source_scope: partial
coverage_status: partial
language: ja
-->

# LIVING with LIVLIESを支える技術 — 制作者の負担を技術側で引き受ける

## この資料で分かること

『LIVING with LIVLIES』はUnity 6000.3.13f1 / URPで開発され、最大8匹のMultiplayer、数千を超えるAvatar / House Asset、継続運用を前提にしている（pp.7-8）。講演は4つの技術領域を扱う。

1. 世界観を守るGraphics Design
2. C3D Asset Mass-production Pipeline
3. Editor Tool群
4. AI Centric Development

一見別々の話だが、最後に共通原則としてまとめられるのは、**「制作者の負担を技術で引き受け、人間を本質に集中させる」**こと（p.53）。

> **Coverage note:** 全54 PDF PageのText LayerをScanし、主要Architecture / Code / Result Pageを重点Review。全Screenshot / FigureのVisual QAは未完了のため`partial / provisional`。

---

# 1. 世界観を守るGraphics Design

## Requirement — Livlyは「重なってはいけない」

Areaには最大8匹のLivlyが共存するが、世界観上「生き物なので重なってはいけない」という表示Requirementがある（p.12）。

素直な案はArea Mapへ8つのZ laneを作ることだった（p.13）。しかしこの案は、

- Map Layoutが8 lane前提に固定
- 各Laneで手前 / 通常 / 奥を意識
- Terrain / Obstacle / DecorationがRendering都合に引っ張られる
- 人数増加や特殊な重なりへ弱い

という制作制約を生む。

### Rejected — Asset側へ8 laneを背負わせる

本当に欲しいのは8 laneではなく、**1 laneのまま最大8匹が重なっても表示時に前後関係が破綻しないこと**（p.14）。

そこで責任をArea MapからRuntime Renderingへ移す（p.15）。

![Livly専用Stencil 3-pass](images/cedec2026_027_livly_stencil_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.12-19）。*

## Adopted — WriteStencil → Color → ClearStencil

Unity URP RenderGraphへArea専用3 passを`BeforeRenderingOpaques`で挿入し、LayerMaskでLivly layerだけを対象にする（p.16）。

1. **WriteStencil**: Colorは出さず、各Livlyの識別値を奥から順にStencilへ書く。Z Testを無効にして対象領域へ書く。
2. **Color**: Stencil `Comp=Equal`で自分の識別値と一致するPixelだけColorを描く。UniversalForward / SRPDefaultUnlitを通す。
3. **ClearStencil**: 後続Pass / 次Frameへ影響を残さないようStencilをClearする。

さらにMaterial RenderQueueを奥→手前の順序へ設定し、Stencil Ref + RenderQueueで優先度を作る（pp.16-18）。

結果としてArea Mapは1 laneのまま保ち、最大8匹の前後関係をRendering側で吸収する（p.19）。

この事例の本質はStencil Technique自体より、**Graphics ConstraintをContent Authoring Ruleへ漏らさずRuntimeへ閉じ込めた責任移動**にある。

---

# 2. C3D Asset Mass-production Pipeline

## Problem — Unity手SetupがMass Productionを止める

C3D（Cocone 3D）はMaya DataをUnity完成Prefabへ変換する内製Pipeline（p.21）。目的はAsset大量生産とDesigner負担を増やさないことの両立。

ManualではMaterial / Texture / Prefab / Variant / Component設定が毎回発生し、数が増えるほど設定漏れ、品質差、確認往復、依頼待ちが増える（p.22）。作業者人数だけ増やしてもSetup手順が残る限りBottleneckは消えない。

![C3D Maya→Unity完成Prefab](images/cedec2026_027_c3d_asset_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.21-27）。*

## Setup ParameterをJSONへ移す

Shader Type / RenderQueue、Texture、Material、Prefab等のSetup ParameterをJSONとNaming Ruleへ移す（p.24）。例では`ShaderType`、`Surface`、`RenderQueue`、BaseMap参照、Wrap設定等をDataとして保持する。

重要なのは「Importを自動化」ではなく、**Unity Inspectorで人が覚えていた設定を再実行可能なDataへ変える**こと。

## Variant — 見た目だけ増やし、意味付けは継承する

Color Variationでは元Prefabを複製し、Materialだけ差し替えつつ、Component設定・Reference・Layer等は元PrefabVariantから引き継ぐ（p.26）。

見た目VariationのたびにGameplay Componentを再設定させない。Visual VariationとSemantic Setupを疎結合にする。

---

# 3. Editor Tool群 — 「美しい汎用化」を捨てて量産する

## Thumbnail — 6,980枚をManualで作らない

Thumbnailは合計6,980枚（Avatar 3,663 / House 2,302 / Others 1,015）まで増え、追加・差替えのたびにManual Costが発生する（p.32）。

単純Batchでは、Avatarの装着部位、Animation、揺れ物、Particle、Houseの形状 / Size / Hierarchy等で実用画像にならない（p.33）。

### Adopted — Tool側が泥臭い個別判断を全部引き受ける

資料は「美しい汎用化を諦め、泥臭い個別対応を徹底する」と明言する（p.34）。

- Avatar: ItemTypeから画角判定
- Particle: Seed固定で連番撮影
- House: Code名から種別判定
- Bounds破綻時: Vertex-based計算へ自動切替

内部は条件分岐が増えるが、Designerから見れば「一発で実用画像が出る」。

| Metric | Before | After |
|---|---:|---:|
| Thumbnail 1枚 | 約5分 | 約5秒 |
| 削減率 | — | 約98% |
| Avatar + House手作業換算 | — | 約400時間超削減 |

Performance / Code Eleganceではなく、**Human Decision CostをSystemへ移したこと**が成功条件である。

## Area Editor — BackgroundとGame Logicを一つのWorkflowへする

Area制作はBackground Artだけでは成立せず、Route / Cell Attribute / Minimap / Master Dataを統合する必要がある（p.36）。Workflowは（p.37）、

`Background作成 → Route作成 → Placement Check → Minimap作成 → Data Output`

へ整備する。

Minimap Editorは3D Route / Cell接続から2D配置を自動生成し、InspectorでTerrainやVignette Parameter、特定Cell到達時Method Call等を設定する（pp.38-39）。見た目とGame Behaviorを同じEditorへ統合する。

Placement Check ToolはMonster / Livly Ghost / Light / Power SpotのTerrain penetration、Ceiling distance、Cell間Height difference等をSceneView BoundsでColor表示し、Clickで問題箇所へJumpできる（p.40）。

「勘や記憶で守るRule」を**Scene上で見ながら直せるRule**へ変える。

---

# 4. AI Centric Development

## Tool導入ではなくDevelopment FlowをAI前提へ変える

Company方針としてAI Firstを置き、新規ProjectはAI Centric、既存ProjectはAI-Readyという考え方を採用する（p.43）。LIVING with LIVLIESは新規TitleとしてAI Centric寄りのWorkflowへ進む。

TeamではClaude Codeが実装・Task実行の主軸へ自然に定着し、CodexはPR Reviewや並列調査等の別視点へ使う。Claude / Codex / Copilotのどれでも同じContextを読めるようRepository内`ai/`へRules / Skillsを集約する（pp.44-45）。

![AI Centric Unity Development Flow](images/cedec2026_027_ai_centric_loop_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.43-51）。*

## New Bottleneck — AIが速くなるとHuman Confirmationが詰まる

AI実装が速くなると、Compile、Log確認、PR Review、Approve等のHuman waitingがBottleneck化した（p.46）。

そこで「AI Toolを導入する」から、**AIが自分で確認まで進められるEnvironmentを作る**へGoalを変える。

### Rules / SkillsをShared Assetへ

`ai/rules/shared/*.instructions.md`へProject Ruleを集約し、`ai/skills/`へ16のShared Skillを用意する（p.47）。例は`unity-compile`、`fix-github-pr-review`、`self-review`。

人が繰り返していた確認手順を「知識」と「行動」に分け、AIが再利用できるRepository Assetへする。

### MCPからCLIへ — Execution Permissionを分ける

講演時点のMCP運用でInjection RiskとToken増大を課題とし、CLI方式へ移行する（p.48）。`unity-cli`は`status / --compile / console / play / exec`等を扱い、`exec`でEditor C#を実行してPrefab / Asset調査・修正・検証まで進める。

ここでのDecisionは「CLIがMCPより常に優れる」ではない。**AIの提案とSystem Execution権限を明確に分け、Projectに必要な操作SurfaceだけをControlする**ことが目的である。

## PR Flow — Multi-AI Review → Feedback → Auto Approve

CI/CDには（pp.49-50）、

- Multi-AI Code Review
- AI Review Feedback
- Auto Approve

を組み込む。

Codex / Copilotの個別ReviewをClaudeがMeta-analysisして統合Reviewへまとめ、AI指摘対応後は自作PR監視ToolがPushごとに検証し、安全なPRはApproveする。Human介入が必要なCaseだけSlack通知する構成を目指す。

Review Error / ImprovementをAI自身のRulesへFeedbackする点も重要で、Reviewを一回の判定で終わらせず**Shared Ruleの改善Loop**へ接続する。

---

## 4つの技術を貫く共通設計

| 領域 | 人に背負わせないもの | 技術側で引き受けたもの |
|---|---|---|
| Graphics | 8 lane前提のArea layout | Stencil + RenderQueue 3-pass |
| C3D | Unity Inspector Setup | JSON / Naming / Prefab generation |
| Editor Tools | 個別Thumbnail判断 / hidden placement rule | Custom branching / Validator / Editor |
| AI Centric | Compile / Log / Review / Approveの反復確認 | Rules / Skills / unity-cli / AI Review Flow |

この講演を一つのDesign Principleに圧縮するなら、**制作速度を上げるために人を急がせるのではなく、制作上の制約・判断・反復確認をTechnology Layerへ移す**ことである。

## 情報境界

Unity 6000.3.13f1、URP、AI Tool名、16 Skills、MCP→CLI移行理由、Auto Approve等は講演時点のProject事例。これらを一般的なUnity / AI Best Practiceとして無条件に推奨していない。全FigureのVisual QAは未完了のため`partial`。
