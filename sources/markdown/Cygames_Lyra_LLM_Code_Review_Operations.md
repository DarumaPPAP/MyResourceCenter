# コードレビュー支援ツール「Lyra」から学ぶ LLM業務システムの運用設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_82_pages
coverage_status: complete
language: ja
source_id: 1dCKTpbDYHrv9LipzJI7trBFUEXdw2Ysf
document_id: DOC-33076D59B43A
-->

## この資料で分かること

- LLMに「完成したレビュー文章」を直接書かせる設計が、なぜ業務システムでは不安定になるのか。
- Structured Outputを使い、LLMの出力を文章ではなく**Machine-readableなData Contract**として扱う設計。
- もっともらしい誤指摘を1回のGenerationで確定せず、複数Agentの相互検証と合意で公開対象を絞る考え方。
- GitHub PR上の自然な操作、Interactiveな再確認、指摘単位Feedbackをどう運用改善へつなげるか。
- 利用頻度・利用Model・Error・TraceをCloudWatchへ集約し、改善優先度を感覚ではなく観測Dataから決める方法。

## 情報境界

本NoteはCygamesのコードレビュー支援ツール「Lyra」の講演資料82ページをSourceとする。講演で示された構成・運用・比較値を、一般的なLLM Code Review製品の普遍的ベストプラクティスへ拡張しない。特に比較表のMean / DRA / FPRavgは、比較対象のModel世代・呼び出し方式・評価条件が同一ではないため、Lyraの絶対性能や他Modelへの恒常的優位を意味しない。

## 1. Problem — 「1 CallでMarkdownレビュー」はDemoとしては速い

Lyraの初期版は単純だった。GitHub Pull Requestの差分や周辺CodeをLLMへ渡し、整ったMarkdownのレビュー文章を1回で生成し、そのままGitHubへ投稿する。Prototypeとしては非常に速く、最初の価値検証には向いている。

しかし業務利用を始めると、問題は文章の「見た目」ではなく、**出力を後段Systemが扱えないこと**として現れた。

- 「改善点」「Issues」「指摘」など表現が揺れ、分類・Parserが不安定になる。
- 良い点 / 改善点 / 重要度 / File / Line / 推奨事項など、必要Attributeが回ごとに欠落する。
- Markdownを直接完成品として受け取ると、指摘数・傾向・品質変化を安定して集計できない。
- 誤指摘にFeedbackを付けても、Findingを一意に追跡できなければ改善Evidenceとして利用しづらい。

Sourceの重要な転換点は、Promptをさらに厳しくしてMarkdownを矯正するのではなく、**LLM OutputとUI Renderingを分離したこと**にある。

## 2. Structured Output — LLM出力をAPI Contractにする

![LyraのStructured Output Data Flow](./images/lyra__structured_output_ja.svg)

*図: PR入力 → JSON Schema → Application Template → GitHub Comment。既存V2 Figureを再QAして採用。*

Lyraは内部表現をStructured JSONへ変更した。Source例では、少なくとも次のようなFieldがレビューFindingのDataとして扱われる。

```json
{
  "file": "src/service/handler.go",
  "line": 128,
  "title": "ユーザー入力の検証漏れ",
  "severity": "High",
  "problem": "入力値の検証が不足している",
  "recommendation": "入力値の検証とエラーハンドリングを追加する"
}
```

運用Data側には`finding_id`、`status`、`feedback`、`posted_at`等も保持される。重要なのはJSONというFormat自体ではなく、**LLMが担う責務を「Dataを埋める」に限定し、表示責務をApplication Templateへ戻したこと**である。

この分離により、次の性質を同時に得られる。

1. 必須Fieldの存在をProgram側で検証できる。
2. GitHub Commentの見た目をLLMの文体揺れから切り離せる。
3. Severity / File / Line / Finding単位で検索・集計できる。
4. FeedbackとFindingを結びつけ、後から品質分析へ使える。

つまりStructured Outputは単なるFormatting対策ではなく、**LLMを業務Systemへ組み込むためのContract化**である。

## 3. Lyraの利用導線 — GitHub PRから離れない

LyraはGitHub Appとして提供され、Pull Request上のCommentをTriggerにする。

- `/review` または `/r` でReviewを依頼。
- LyraがDiff・周辺Code・設定を取得して解析。
- Review Summaryと個別FindingをGitHubへ投稿。
- `/summarize` または `/s` ではPR概要・詳細・変更一覧を生成。

Version3ではSuggested change、Comment返信による追加確認、対応後の再ReviewといったInteractive Flowも導入されている。利用者に別Dashboardや専用Editorを強制するのではなく、**開発者がすでに存在するPR Conversationの中でAIとやり取りする**ことが普及の前提になっている。

同時に、ProjectごとのPrompt customizationやCustom Command、複数LLMの選択も許容する。内製Toolの強みを「一つの正しいPromptを全社へ固定すること」ではなく、Team固有のReview観点へ適応できることに置いている。

## 4. Failure — もっともらしい誤指摘はHumanの確認Costへ変わる

LLM Code Reviewで厄介なのは、明らかなSyntax Errorだけではない。自然な文章で、根拠が弱い指摘が提示されると、利用者はそれが正しいかを調査しなければならない。

Sourceはこの問題を「LLMが間違う」だけでなく、**確認Costが利用者へ移る**問題として扱う。Review Toolが指摘数を増やしても、False Positiveの確認で人間の時間を消費すれば、業務Systemとしての価値は下がる。

初期には、Plan → Research → Validation → 投稿判定のように処理を直列に深掘りする方式も試された。しかし、処理時間が伸び、実装が複雑になり、新しいModelへ差し替えにくいという運用上のCostが現れた。

## 5. Multi-Agent — 「単一出力を磨く」から「複数視点で合意する」へ

![LyraのMulti-Agent Review Architecture](./images/lyra__multi_agent_ja.svg)

*図: 複数Agentが独立に検討し、相互検証・合意を経て公開Findingを絞る既存V2 Figure。*

Version3では、複数のAgentを並列に動かしてDebateさせる方向へ移る。講演例ではSecurity / Qualityという観点とClaude / CodexというModelを組み合わせた4 Agentが示される。

```text
PR diff / context / rules
        ↓
Security × Claude ─┐
Quality  × Claude ─┼─→ Debate / mutual validation → agreed findings
Security × Codex  ─┤                         ↓
Quality  × Codex  ─┘                  publish / suppress
```

ここでの設計意図は多数決を取ることではない。**独立した視点でCandidateを出し、相互批評によって根拠の弱いFindingを公開前に落とす**ことである。

またAgent単位で差し替えられるため、直列の固定PipelineよりもModel更新を取り込みやすい。精度だけでなく、処理時間・実装の見通し・将来のModel更新まで含めてArchitectureを選んでいる点がProduction設計として重要である。

## 6. Feedback — 指摘単位の評価を改善Evidenceへ戻す

![LyraのReview Feedback Loop](./images/lyra__review_feedback_loop_ja.svg)

*図: Review生成からFinding単位Feedback、除外、Log、運用改善までのLoopをSourceから再構成。*

Version3では、利用者がFinding単位で「とても良い / 良い / よくない / 全くダメ」を評価できる。またPR単位または全体で除外し、繰り返し出るNoiseを抑える導線も用意されている。

このFeedbackは単なるLike/Dislike UIではない。Structured Outputに`finding_id`を持たせているため、**どのFindingが、どの状態で、いつ投稿され、どう評価されたか**をTraceできる。

Interactiveな返信と再Reviewも含め、Humanは最終判断から外されていない。AIが修正案を出し、Developerが返信し、AIが再確認する。Humanの判断を置き換えるより、PR Conversationの中で確認Round Tripを短くする構成である。

## 7. Operations Dashboard — AI品質は「Model精度」だけでは運用できない

![Lyra Operations Dashboard](./images/lyra__operations_dashboard_ja.svg)

*図: Event / Trace → CloudWatch Logs → Logs Insights → Custom Dashboardという既存V2 Figure。*

利用が広がると、巨大Repository対応、特定Projectの要望、Model追加、Error調査など改善候補が増える。すべて個別対応すると、調査・実装・検証・保守Costが膨らむ。

Lyraは改善優先度を**使用頻度・影響範囲・Cost**で判断できるよう、Event DataをLogへ出し、Trace IDを紐づける。SourceではAmazon CloudWatchを使い、Log Groupへ蓄積し、Logs Insightsで集計し、Custom Dashboardsで可視化している。

Dashboardの用途として示されるのは次のようなものだ。

- Project / Organization別Review利用頻度 → 要望対応の優先度判断。
- LLM種類別利用数 → どのModelを提供し続けるか判断。
- Error Logの一元管理 → 障害影響範囲と原因の特定。
- 改善前後の利用状況 → 対応の効果を振り返る。

重要なのは「Dashboardを作った」ことより、**改善判断に必要なDataを最初から集計可能な形でLogへ残す**ことにある。

## 8. Reference Comparison — 数値は条件付きで読む

![LyraのReference Quality Comparison](./images/lyra__quality_comparison_ja.svg)

*図: 講演内Table 8で示されたMean / DRA / FPRavgを、比較条件の差を明記した上で可視化。*

講演内の比較表ではLyraについてMean `0.475`、DRA `0.560`、FPRavg `0.119`が掲載される。一方、Claude Haiku 4.5、Claude Sonnet 4.6、DeepSeek V3、GPT-4o等の行も示されるが、Model世代や呼び出し方式は異なる。

したがってこの数字から「Multi-Agentなら常に特定Modelより高精度」と一般化してはいけない。Sourceが示しているのは、**Lyraの評価条件において、合意型Multi-Agent設計を品質指標とFalse Positiveの両面から検証した**という事実までである。

## 9. Productionで残すべき設計境界

Lyraの変遷をArchitectureとして見ると、次の境界が明確になる。

| 境界 | LLMへ任せる | Application / Humanへ残す |
|---|---|---|
| Output | Finding内容の生成 | Schema validation / Template rendering |
| Review | 複数視点のCandidate・批評 | 公開条件・除外Policy |
| Interaction | 修正案・再確認 | Developerの採否・追加情報 |
| Operations | Review生成 | Trace / Metrics / Dashboard / 優先度判断 |
| Improvement | Prompt / Model候補 | 実利用Dataを基にした採用判断 |

この構造では、LLMの揺らぎをゼロにしようとしていない。揺らぐこと、誤ること、Modelが更新されることを前提に、**出力Contract・相互検証・Human Feedback・Observabilityを周囲に置く**ことで業務Systemとして制御している。

## 10. 主要ポイント

- Freeform Markdownを直接業務Contractにしない。内部Dataと表示を分離する。
- Structured OutputはFormattingではなく、検索・集計・Feedback・Traceを成立させる基盤である。
- もっともらしい誤指摘は利用者の確認Costになるため、公開前のValidationが必要になる。
- Lyra Version3は固定した直列Prompt Chainから、並列Agentの相互検証・合意へ転換した。
- Human FeedbackをFinding単位でData化し、除外・改善へ戻す。
- 改善要求が増えた後は、利用頻度・影響範囲・CostをLog / Dashboardから判断する。
- 比較数値は講演内Reference Caseであり、異なるModel世代・実行条件を跨いだ普遍的順位として扱わない。
