<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, REALITY, TechnicalArt, AssetPipeline, Unity, Validation, GitHub
level: production / pipeline
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# REALITY asset flow — 品質担保と管理を分離して制作Pipelineを安定化する

## この資料で分かること

REALITYのAvatar Asset制作で起きていた問題は、単に「Check Toolが足りない」ことではない。資料では制作Pipelineの不安定さを、**品質担保の安定化**と**管理の安定化**という2つの問題へ分解し、2D / 3D / Master Data / Unity組み込み / PR / Releaseの各工程へ対策を入れている。

重要なのは、熟練者の暗黙知をManualへ書き起こすだけで終わらせず、**ToolがOKなら次工程へ進めるContract**へ変えたこと。そして「既知の仕様に合うか」だけでなく、過去に存在しない構成を検出した場合は処理を止め、人間へ戻すBoundaryを持たせたことである。

![REALITY Asset Pipelineの安定化](images/cedec2026_003_reality_asset_pipeline_ja.svg)

*原資料の技術内容を基に日本語で再構成（pp.16, 23, 40, 51, 58, 71, 88）。*

---

## 問題を「品質」と「管理」に分解する

制作工程は2D、3D、Master Data、Unity組み込み、Build、PR、Releaseまで横断する（p.16）。同じPipelineでも、発生する事故は二種類ある。

| 軸 | 典型的な問題 | 目標 |
|---|---|---|
| 品質担保 | Layer構造、塗り、Shader / Material設定、組み込み仕様の誤り | 正しいAssetを安定して作る |
| 管理 | 入稿差分、過去Dataとの矛盾、PR Review、Release順序 | 正しいAssetを正しい状態で流す |

2DではPSDのGroup / Layer構造やColoring Ruleの確認をSenior Artistの目視へ依存していた（p.23）。この状態では品質は人に紐づき、制作量が増えるほどReviewerがBottleneckになる。

## Unity組み込み — Manualだけでは組合せ爆発を解けない

Unity組み込みでは、Shader種別・Material Property・装着部位などの違いが重なり、約30カテゴリ、約50種別という大きな仕様空間を持っていた（p.40）。

問題は「Manualを書けば解決」ではない。対象Itemがどの仕様へ該当するかを人が照合する作業自体が難しくなるからである。

そこでCheck Toolは、Item種別ごとの分岐と汎用処理Sectionの組合せとして構築され、**「ToolがOKを出せば問題ない」**という運用Ruleへ接続された（p.51）。

この設計により、Check Logicを個別Item専用Scriptへ分散させず、共通のValidation Componentとして再利用できる。

---

## Master Data — 未知の仕様を「正しい」と決めつけない

Master Data入稿では、過去Dataを含む全件Checkと、Server入稿時の差分確認を導入している（p.58）。

特に重要なのが、System上は許容可能でも過去事例が存在しない構成を、新規仕様として検出して処理を止める点である。資料例では「RightHandが存在しないセット服」がこれに該当する。

これはValidation Toolの責務を明確にしている。

- 既知のRule違反は自動でRejectする。
- 既知のRuleにない新しいCaseは勝手にAcceptせず、人間のDecisionへEscalateする。

つまりToolは万能な仕様決定者ではなく、**既知仕様のGuardと未知仕様のDetector**である。

---

## PR Review — GitHub上で見えないものまでReview可能にする

Asset PipelineではBinary DataやData間参照など、GitHubのDiffだけでは確認しづらい情報がある。資料ではそれらも含めたCheck結果をPR上へ表示し、Review工程へ接続した（p.71）。

結果として、5時間以上かかっていた作業が**約5分**まで短縮された例が示されている。

| Before | After |
|---|---|
| 人手で複数仕様・Binary・参照関係を確認 | Toolが全仕様を検査しPRへ結果を表示 |
| Review知識がSenior / Engineerへ集中 | PR上で担当者が結果を追える |
| 5時間以上の確認 | 約5分 |

この改善は単なる高速化ではない。**Review可能な情報をPRへ投影し、責任境界を変えた**ことが本質である。

---

## Release — 制作Dataと運用Scheduleを接続する

Release工程では、Avatar / Room / World / Giftなど複数領域の担当Engineerが、PdM定義ScheduleとPR状態を見ながらMerge / Buildを調整していた（p.78）。最終PipelineではToolの一本化やSlackBotからの操作などを組み込み、制作側とRelease側の手戻りを減らしている（p.88）。

### この事例の設計原則

1. 人の暗黙知をManualへ移すだけで終わらせない。
2. Validationを汎用Sectionへ分解し、Item種別に応じてComposeする。
3. 既知の正しさと未知の仕様を区別し、未知は止める。
4. Binary / Reference等、GitHub Diffに乗らないEvidenceもPRへ投影する。
5. Tool結果を次工程のContractへし、制作Pipelineそのものを安定化する。

## 情報境界

本文は原資料の事例をPipeline設計として再構成した。約30カテゴリ / 約50種別、5時間以上→約5分等は講演内事例の値であり、他Projectで同じ改善率を保証するものではない。
