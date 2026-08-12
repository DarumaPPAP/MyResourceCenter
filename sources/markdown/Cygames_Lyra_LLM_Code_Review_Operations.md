<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: LLM, CodeReview, StructuredOutput, MultiAgent, GitHub, CloudWatch, AIQuality
level: production / AI system operations
engine: GitHub / LLM / CloudWatch
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Lyra — LLM Code Reviewを「一回のPrompt」から業務Systemへ変える

## この資料で分かること

- GitHub PRへLLM Reviewを組み込むとき、Markdown自由出力がParsing/Classification/運用で壊れる理由。
- Structured Outputで指摘をMachine-readable contractへ変える設計。
- 1 Agentの判断を鵜呑みにせずMulti-Agentで誤情報/過剰指摘を減らす考え方。
- Human feedbackをReview quality改善へ戻すInteractive loop。
- CloudWatch等のDashboardでQuality/Cost/Failureを継続観測し、Model更新やPrompt変更を運用する方法。

## Problem — Demoの「1 Callでレビュー」は運用できない

最初のPrototypeではDiff/ContextをLLMへ渡してMarkdownでReviewを返せる。しかし業務Systemでは、Severity分類、Line mapping、重複排除、集計、再試行、Feedback紐付けが必要になる。

自由文出力は「読める」だけで、**後段Programが安定して扱えるContractになっていない**。

## Structured Output — LLM出力をAPI Contractにする

![Structured output](./images/lyra__structured_output_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

指摘をSchemaへ固定し、種類、Location、Description、Confidence/Category等を明示的Fieldへ分ける。これにより:

- Parse失敗を検知できる。
- 指摘単位でFilter/Aggregateできる。
- UI表示と分析を同じDataから作れる。
- Model/Promptが変わってもDownstream Contractを維持できる。

LLMを「文章生成器」ではなく**Typed component**としてSystemへ組み込む。

## Multi-Agent — 誤情報を1回のGenerationで確定しない

![Multi-agent review](./images/lyra__multi_agent_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Code ReviewはFalse PositiveのCostが高い。複数Role/AgentでCandidate generation、検証、集約を分け、1 Model callの誤りをそのままDeveloperへ送らない。

重要なのはAgent数を増やすこと自体ではなく、**各段階の責務とOutput contractを分ける**こと。

## Human-in-the-Loop

DeveloperがUseful/Not useful等のFeedbackを返せるようにし、指摘の受容率や失敗Patternを追う。Review qualityはBenchmarkだけでなく「実際に開発者がActionしたか」で見る。

Interactive correctionは、そのPRだけを直す機能ではなく、Prompt/System tuningのEvidenceになる。

## Operations Dashboard — AI Qualityを継続観測する

![Operations dashboard](./images/lyra__operations_dashboard_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Monitor対象は単純なAPI uptimeだけではない。

- Request/Failure
- Latency
- Token/Cost
- Review件数
- Category分布
- Feedback/Quality signal
- Model/Prompt version change前後

AI SystemはModelの挙動が完全固定ではないため、**Quality RegressionをObservabilityの対象にする**必要がある。

## Production Principle

Lyraの中心は「LLMがCode Reviewできる」ことではなく、Structured Output、Multi-Agent、Feedback、Observabilityによって、非決定的なComponentをSoftware Systemへ閉じ込めること。

## 情報境界

- Google Drive原本82ページPDFのText Layerを直接再取得して再構成した。
- Model固有の現行性能や外部Best Practiceは補完していない。
- 既存3図はStructured Contract / Multi-Agent / Operationsという独立Critical Clusterとして継続採用した。
