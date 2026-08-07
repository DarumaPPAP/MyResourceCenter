# コードレビュー支援ツール「Lyra」から学ぶ LLM業務システムの運用設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: LLM, CodeReview, StructuredOutput, MultiAgent, GitHub, CloudWatch, AIQuality
level: production / AI system operations
engine: GitHub / LLM / CloudWatch
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料82ページの章構成・失敗案・運用設計を落とさないことを優先して再構成した詳細版です。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。原本はGoogle Driveを正本として保持します。

- **原資料**: `コードレビュー支援ツール開発から学ぶ.pdf`
- **登壇**: 株式会社Cygames インフラ / 開発支援
- **ページ数**: 82
- **主題**: LLMを「使えるDemo」から「業務システムとして継続運用できるTool」へ引き上げるための設計と品質改善

## この資料で分かること

- Code Review支援にLLMを入れたとき、Promptだけでは解決できない**出力揺れ・もっともらしい誤情報・運用Cost**がどこで問題になるか。
- LLMの回答をMarkdown文字列ではなく、**Structured OutputとしてData Contract化**する理由。
- 単一LLMの出力を磨き続ける設計から、複数Agentが相互検証する**Multi-Agent Debate**へ切り替えた背景。
- Tool導入後に「どの機能を直すべきか」を感覚で決めず、Usage / Error / Model / Feedbackを観測して優先順位を決める方法。
- AI Toolでは精度だけでなく、**確認Cost、処理時間、実装複雑度、Model更新への追従性**まで含めてSystem Qualityを評価する必要があること。

---

# 1. なぜCode ReviewへLLMを導入したのか

開発現場では、Code Reviewに次のような共通課題がある。

- Review待ちで開発が止まる。
- Reviewerへ負荷が集中する。
- Reviewerごとに品質や観点がばらつく。

AI Reviewで期待したのは、単純な「人間Reviewerの置き換え」ではなく、

- 待ち時間の削減
- Reviewer負荷の軽減
- Review観点の均一化

である。

また、Game本体へAIを直接組み込む場合と比べて、Code Review支援はProduct RuntimeへAIを入れずに試せるため、Security / Governance上の導入障壁を抑えやすいという位置づけだった。

しかし、2024年4月にTool開発を始めると、すぐに次の問題が表面化した。

1. **品質のばらつき**
2. **もっともらしい誤情報**
3. **Toolをどう普及させるか**
4. **継続的にどう改善するか**

講演全体は、この4点を「Promptを工夫する」だけでなく、System ArchitectureとOperationsで解く流れになっている。

---

# 2. Lyraの基本構成

LyraはGitHub Pull Request上で完結するCode Review支援Tool。

主な機能は2つ。

## 2.1 Code Review

Pull Requestへ `/review` または `/r` とコメントすると、Lyraが差分・周辺Code・設定を取得してReviewを実行し、結果をGitHub上へ投稿する。

大まかなFlowは:

```text
Developer
  ↓ Pull Request
GitHub
  ↓ Review command検知
Lyra
  ↓ Diff / surrounding code / settings
LLM
  ↓ Review result
Lyra
  ↓ Formatting / filtering
GitHub inline comment
```

個別指摘だけでなく、Review全体のSummaryも出す。

## 2.2 Pull Request要約

`/summarize` または `/s` で、PR概要・変更箇所・詳細説明を自動生成する。

Review前に「何が変わったPRなのか」を把握しやすくする用途。

## 2.3 内製ToolとしてのCustomizability

部署・ProjectごとにReview観点が異なるため、Lyraは一律固定ではなく、

- Prompt customization
- Custom command（例: `/security-review`）
- 複数LLMの選択

を可能にした。

Version 3ではさらに:

- Multi-Agent
- Interactive response
- Feedback収集

へ拡張された。

## 2.4 Interactive Review

Lyraが修正案を提示し、DeveloperがPR上で返信すると、AIがその文脈を含めて再確認する。

`Suggested change`も使い、単なる「問題です」ではなく、その場で具体的な修正候補を確認できる。

## 2.5 指摘単位のFeedback

各指摘に対して利用者が、

- とても良い
- 良い
- よくない
- 全くダメ

と評価できる。

不要な指摘は「このPRだけ除外」「全体で除外」のようにNoise suppressionへつなげる。

重要なのは、このFeedbackをUI上の感想で終わらせず、後述する品質改善Dataとして残すこと。

---

# 3. 初期版の失敗 — LLMにMarkdownを完成させる

初期版は非常に単純だった。

```text
GitHub PR
  ↓
Prompt
  ↓ 1回のLLM呼び出し
Markdown Review文章
  ↓
GitHubへそのまま投稿
```

動くものはすぐ作れたが、業務Systemとして使うと3つの問題が出た。

## 3.1 表記が揺れる

同じ意味でも、LLMが出す見出し・記号・表現粒度が毎回変わる。

例:

- `改善点`
- `Issues`
- `指摘`

のように表記が揺れると、Application側で分類・Parseしづらい。

## 3.2 必須属性が抜ける

Reviewに必要な:

- 良い点
- 改善点
- 重要度
- File / Line
- 推奨事項

などが、回答ごとに抜けたり粒度が変わる。

人が読むだけなら何とかなるが、Systemとしては不安定。

## 3.3 Dataとして再利用できない

Markdown完成文だけを保存していると、

- 指摘数の集計
- Severity別集計
- Project別傾向
- Noise除外
- 品質変化追跡
- Feedbackとの紐付け

が難しい。

ここで設計思想を、

> LLMに「表示文章」を書かせる

から、

> LLMに「構造化Data」を返させ、表示はApplicationが担当する

へ変える。

---

# 4. Structured Output — Dataと表示を分離する

![Structured Output](./images/lyra__structured_output_ja.svg)

*図: Structured Output — **原資料の技術内容を基に日本語で再構成***

内部表現はJSONへ固定する。

例として資料では、概ね次のような構造を扱う。

```json
{
  "file": "src/service/handler.go",
  "line": 128,
  "title": "ユーザー入力の検証漏れ",
  "severity": "High",
  "problem": "入力値の検証が不足している",
  "recommendation": "検証とエラーハンドリングを追加する"
}
```

GitHubへ投稿するMarkdownは、このJSONへApplication側Templateを適用して作る。

## 4.1 Structured Outputで改善したこと

### 出力形式の揺れを抑える

表示見出しや記号はTemplate側で固定できる。

### 必須項目をSchema化できる

`file` / `line` / `severity`などを明示的なfieldにすることで、欠損をValidationできる。

### 検索・集計可能になる

Review結果が文章ではなくrecordになるため、後からAnalyticsへ使える。

### 表示形式をLLMから切り離せる

GitHub commentのFormat変更のためにPromptを調整する必要がない。

## 4.2 設計上の重要点

Structured Outputの価値は「JSONがきれい」という話ではない。

**LLMの不確定な自然言語出力と、業務Systemが必要とするDeterministicなData Contractを分離すること**にある。

これにより、LLM modelを差し替えても、System後段の検索・保存・表示・集計を安定させやすい。

---

# 5. もっともらしい誤情報が一番危険

AI Reviewで困るのは、明らかなSyntax Errorのような誤りだけではない。

むしろ、**自然なReview文として成立しているが内容が間違っている指摘**の方が厄介だった。

理由は:

- 見た目だけでは誤りだと分からない。
- DeveloperがSourceを読み直して確認する必要がある。
- AIがReview工数を減らすどころか、人間へ確認Costを移してしまう。

したがって、目標は単純な「指摘数を増やす」ではない。

> 利用者が安心して見られる指摘だけを前面に出す

必要がある。

---

# 6. 直列Pipelineの試作と限界

一時期は、人間が検証手順を決めて、LLMを直列に呼ぶ構成も試した。

```text
Plan
 ↓
Investigation
 ↓
Validation
 ↓
Post decision
```

理屈上は深掘りできるが、業務運用では次が問題になった。

- 処理時間が長い。
- 手順を固定するため実装が複雑。
- Model更新や新Agent能力を取り込みにくい。
- Pipeline全体が密結合になり、差し替えづらい。

精度を上げるだけなら成立しても、**運用可能なSystemとしてのCostが高すぎる**という判断になった。

---

# 7. Multi-Agent Debateへ方向転換

![Multi Agent](./images/lyra__multi_agent_ja.svg)

*図: Multi-Agent Review — **原資料の技術内容を基に日本語で再構成***

そこで、

> 単一の出力を磨く

のではなく、

> 複数のAI Agentに別視点でReviewさせ、相互批評させる

方向へ変更した。

## 7.1 最終Architecture

資料では4つのAgentを並列に使う構成が紹介される。

観点とModelを分け、例えば:

- Security / Claude
- Quality / Claude
- Security / Codex
- Quality / Codex

のような組み合わせで、同じPRを異なる視点から検証する。

Flowは概念的に:

```text
GitHub PR
 ├─ diff
 ├─ PR body
 └─ project rules / prompt
        ↓
  ┌───────────────┐
  │ Agent A        │ Security
  │ Agent B        │ Quality
  │ Agent C        │ Security
  │ Agent D        │ Quality
  └───────────────┘
        ↓
 mutual critique / debate
        ↓
 consensus
        ↓
 publish only accepted findings
```

## 7.2 「多数決」ではなく相互検証

重要なのは、4つの答えを単純に並べることではない。

各Agentが他Agentの指摘を確認し、根拠の弱いものを落とす。

つまりOutput volumeを増やすのではなく、**公開する指摘を絞るGate**として使っている。

## 7.3 Agent単位で差し替えやすい

直列Pipelineよりも、Agentごとの責務が明確なため:

- Model更新
- Security Agentだけ変更
- Quality Agentだけ改善
- Agent数調整

がしやすい。

## 7.4 資料中の比較値

資料内の比較Tableには、Lyraについて:

- Mean: **0.475**
- DRA: **0.560**
- FPRavg: **0.119**

が示されている。

比較対象にはClaude Haiku 4.5 / Claude Sonnet 4.6 / DeepSeek V3 / GPT-4o等が含まれる。

ただし、資料自身の注意どおり、Model世代や呼び出し方式が同一ではないため、この数値を一般的な「LyraがこのModelより何倍優秀」という比較へ使うべきではない。

見るべきなのは、**Multi-Agent合意型にしたとき、検出率だけでなく誤指摘率も評価している**点。

---

# 8. Multi-Agent設計から得た教訓

原資料のまとめは明確。

- 単一の出力を信じない。
- 複数視点で検証する。
- 誤りが出る前提で、根拠が弱いものを除外する。
- 「何を検出するか」だけでなく「何を利用者へ見せるか」まで設計する。

AI ToolではRecallだけを上げるとNoiseが増える。

業務Toolとしては、**利用者の確認Costまで含めてPrecision / Presentationを設計する必要がある**。

---

# 9. 利用拡大後に出てくる別の問題

Toolが使われ始めると、次のような要望が増える。

- 巨大RepositoryもReviewしたい。
- 特定Project向け対応が欲しい。
- 特定Modelを残してほしい。
- Errorが出たとき影響範囲を知りたい。

全部へ個別対応すると、

- 調査
- 実装
- 検証
- 保守

のCostが膨らむ。

そこで「要望が来たから作る」ではなく、**実利用Dataを見て優先順位を決める**方向へ進む。

---

# 10. Operations Dashboard — 改善判断をDataで行う

![Operations Dashboard](./images/lyra__operations_dashboard_ja.svg)

*図: 運用Dashboard — **原資料の技術内容を基に日本語で再構成***

優先順位は主に:

- 使用頻度
- 影響範囲
- 対応Cost / 継続保守Cost

で判断する。

## 10.1 Event Dataを残す

単にApplication Logを出すのではなく、集計に必要なEvent Dataを最初から残す。

Review処理は複数Stageを通るため、Unique IDを紐付けてTraceabilityを確保する。

概念的には:

```text
Request受付
  ↓ trace id
Review処理
  ↓ same trace id
Validation
  ↓ same trace id
Output
  ↓ same trace id
Log / Metrics
```

障害時に「どのRequestのどのStageで失敗したか」を追えるようにする。

## 10.2 Amazon CloudWatchを利用

原資料では:

- CloudWatch Log Groupへ蓄積
- Logs Insightsで集計
- Custom Dashboardsで可視化

という構成。

## 10.3 Dashboardで見ているもの

### Project別Review利用頻度

どのProjectが実際に使っているかを見て、機能要望の優先度を判断する。

### Organization別利用頻度

影響範囲を見る。

### LLM種類別利用数

Modelを提供し続ける価値があるか判断する。

### Error Log一元管理

障害の影響範囲・発生箇所を確認し、改善速度を上げる。

## 10.4 可視化の効果

資料では、可視化により:

- 注力すべき機能を特定しやすくなる
- 改善効果を振り返れる
- 障害原因の特定速度が上がる
- 無駄な開発・保守Costを抑えられる

ことが整理されている。

---

# 11. Lyra全体から見える設計原則

## 11.1 LLM OutputはUIではなくDataとして扱う

Promptが最終Markdownまで責任を持つ設計は、最初は速いが運用で詰まりやすい。

StableなSchemaをSystem boundaryに置く。

## 11.2 Hallucination対策はPrompt強化だけでは足りない

「正しいことだけ答えて」と書くのではなく、

- 別Agentによる検証
- Consensus Gate
- 公開前Filter
- Human feedback

をSystemとして持つ。

## 11.3 AI QualityはOffline Accuracyだけでは測れない

必要なのは:

- 誤指摘率
- User feedback
- 実利用頻度
- Error rate
- Processing cost
- Maintenance cost

まで含む運用品質。

## 11.4 Model更新を前提にArchitectureを疎結合にする

AI Modelは変化が速い。

固定された長いChainより、AgentやProviderを差し替えられる構造の方が長期運用しやすい。

---

# 12. 実装・設計へ持ち帰るポイント

- LLMへ最終表示文章を直接作らせず、**Schema付きStructured Output → Application Template**を基本形にする。
- `severity` / `file` / `line` / `category` / `evidence` / `recommendation`等、後から分析したい属性は最初からData modelへ入れる。
- 誤指摘対策では、Recall最大化ではなく**False PositiveとHuman verification cost**を同時に測る。
- Multi-Agentは「Agent数を増やす」こと自体が目的ではない。異なる観点を持たせ、**相互検証で公開Outputを減らす**使い方に価値がある。
- OperationsではFeature usage / Model usage / Error / FeedbackをTrace ID付きで残す。
- Feature requestは声の大きさではなく、Usage × Impact × Costで優先順位を決める。

---

# 13. 読むときの注意点

- Lyraの性能値は特定の評価条件での値で、一般的なLLM rankingではない。
- Multi-AgentはCostとLatencyを増やすため、全Requestへ無条件適用すればよいわけではない。
- Structured OutputもSchema設計が悪ければ改善しない。何を後段で検索・集計・Filterしたいかから逆算する必要がある。
- Feedback buttonがあるだけでは改善にならない。指摘ID / Model / Prompt version / Project / timestamp等と紐付けて初めて分析可能になる。

---

## Knowledge Notes — 検証チェック

- [ ] 最終表示文章と内部Data modelを分離しているか
- [ ] 必須field欠損をValidationできるか
- [ ] False Positiveを測っているか
- [ ] Human確認CostをQuality指標に入れているか
- [ ] Agentごとの責務が分かれているか
- [ ] Model差し替えで後段Systemが壊れないか
- [ ] Feedbackが個別FindingへTraceできるか
- [ ] Usage / Error / Model / ProjectをDashboardで追えるか

### Knowledge化するときに残すべき情報

- **初期失敗案**: LLMにMarkdownを直接完成させる方式
- **改善1**: Structured OutputによるData / Presentation分離
- **改善2**: 直列深掘りからMulti-Agent Debateへ変更
- **改善3**: Operations Dashboardによる継続改善
- **評価軸**: AccuracyだけでなくFalse Positive / Usage / Error / Maintenance Cost
