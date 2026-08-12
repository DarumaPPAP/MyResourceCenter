<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: LLM, Dify, ScenarioWriting, PromptEngineering, StructuredOutput, HumanInTheLoop
level: production / AI tooling
engine: Dify / Cygames internal tools
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# ゲームシナリオライターを支援するAI Tool — Dify / Prompt / Human Judgment

## この資料で分かること

- 「文章を書かせるAI」ではなく、Character consistency、Dialogue support、Dialect review、Typo detection等の個別Toolへ仕事を分解した理由。
- Long HTML/Scenario contextをそのままPromptへ詰めず、BeautifulSoup等で必要Dataを抽出してNoiseを減らす設計。
- JSON等のStructured Outputを使い、AI結果をEditor/Toolへ戻す方法。
- Character設定を最大10件等に制限し、Context lengthだけでなくAttention/Accuracyを守る考え方。
- Prototype精度が高くても「厳しすぎる判定」はHuman Writerの意図とズレるため、最終判断をHumanへ残す必要性。

## Problem — Writerの仕事を1 Promptへまとめない

Scenario Writingは生成だけでなく、Character口調、設定Consistency、Dialect、Typo、Reference確認等の異なるTaskを含む。これを1つの巨大Promptへ入れるとEvaluation基準もOutputも曖昧になる。

![AI tool suite](./images/scenario_ai__tool_suite_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

各Taskを小さいToolとして分け、Input/Output/Validationを固定する。LLMをGeneral Writerではなく**局所的な編集支援Function**として使う。

## Context Reduction — 情報を増やすよりNoiseを減らす

HTML等のSourceをそのままPromptへ入れず、BeautifulSoup等で必要Text/Structureを抽出する。Promptを短くし、Taskに不要なMarkup/情報を除く。

Character consistencyでは一度に扱う設定数を最大10件等へ制限し、Relevant settingを絞る。Context windowへ入るかではなく、**Modelが比較すべき情報量を制御する**。

## Structured Output — Toolへ戻せる形にする

AIからJSON等でExact fieldを返し、対象箇所・判定・理由をProgram側で扱えるようにする。自由文だけだとScenario Editor上のHighlightや修正候補へ安定して紐付けられない。

![Character consistency flow](./images/scenario_ai__character_consistency_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

## Dify — Prototype速度とPlatform制約

![Dify constraints](./images/scenario_ai__dify_constraints_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

DifyでWorkflow/Promptを素早く試せる一方、ComplexなData処理、UI統合、Output制御等ではPlatform上の制約も出る。Prototypeの便利さとProduction Toolの要件を同一視せず、必要箇所は外部処理/専用Toolへ分ける。

## Human-in-the-Loop — 正しすぎるCheckも使いにくい

Character consistency Prototypeは高精度でも、Writerが意図的に例外表現を使うCaseを「不整合」と厳しく判定しすぎることがある。ToolのGoalはStoryを自動決定することではなく、**Humanが見落としやすい候補を提示し、判断Costを下げる**こと。

## 情報境界

- Google Drive原本81ページPDFのText Layerを直接再取得して再構成した。
- Prompt/Tool設計はSource時点のDify/LLM環境を前提とし、現在のModel性能で再評価していない。
- 既存3図はTool Suite / Character Consistency / Dify Constraintという独立Clusterとして継続採用した。
