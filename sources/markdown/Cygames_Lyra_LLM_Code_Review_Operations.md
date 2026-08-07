# コードレビュー支援ツール「Lyra」から学ぶ LLM業務システムの運用設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: LLM, CodeReview, StructuredOutput, MultiAgent, GitHub, CloudWatch, AIQuality
level: production / AI system operations
engine: GitHub / LLM / CloudWatch
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

- **原資料**: `コードレビュー支援ツール開発から学ぶ.pdf`

## この資料で分かること
- LLMの出力揺れをPromptだけで抑えず、**Structured Output**を内部契約にする設計。
- plausibleな誤指摘を単一modelへ任せず、複数Agentの相互批評で減らす考え方。
- AI Toolを継続改善するためにUsage / Error / Model / Feedbackを観測する運用基盤。

## 1. Lyra
GitHub Pull Request上で `/review` / `/r` によりAI code review、`/summarize` / `/s` によりPR要約を実行する内製Tool。Prompt customization、custom command、複数LLM選択を持ち、Version 3ではinteractive feedbackとmulti-agent reviewへ拡張された。

![Structured Output](./images/lyra__structured_output_ja.svg)
*図: Structured Output — **原資料の技術内容を基に日本語で再構成***

## 2. Structured Output
初期版はLLMへ整ったMarkdownを直接生成させたが、見出し・記号・粒度が揺れ、必須属性の欠落、parse不能、集計不能が起きた。そこで内部表現をJSONへ固定し、`file` / `line` / `title` / `severity` / `problem` / `recommendation`等をSchemaとして受け取る。表示はApplication側Templateで生成する。

これにより「文章生成」と「業務Data」を分離でき、検索・分類・除外・品質分析へ再利用可能になった。

![Multi Agent](./images/lyra__multi_agent_ja.svg)
*図: Multi-Agent Review — **原資料の技術内容を基に日本語で再構成***

## 3. 誤出力とMulti-Agent
自然な誤指摘ほど利用者の確認Costを増やす。直列にPlan→調査→検証→投稿判定する試作は処理が長く、実装も複雑でmodel更新を取り込みにくかった。最終的にはSecurity / Qualityなど異なる観点をClaude / Codex系Agentへ並列に持たせ、debateして**合意した指摘だけ**を公開する方針へ移行した。

資料内の比較TableではLyraが Mean 0.475 / DRA 0.560 / FPRavg 0.119 と示される。ただし比較対象LLMは世代・呼び出し方式が異なるため、単純なmodel性能比較には使わない。

![Operations Dashboard](./images/lyra__operations_dashboard_ja.svg)
*図: 運用Dashboard — **原資料の技術内容を基に日本語で再構成***

## 4. 継続改善
Event dataをLogへ出し、Unique IDで処理をtrace可能にする。Amazon CloudWatch Logs Insights / Custom DashboardsでPJ別利用頻度、Organization別利用、LLM種類、Errorを可視化し、**使用頻度 × 影響範囲 × 保守Cost**で改善優先度を決定する。

## 実装・設計へ持ち帰るポイント
- LLM OutputをUI文字列ではなくSchema付きDataとして扱う。
- 誤りをゼロにするより、公開前の検証Gateを設計する。
- AI featureの品質評価にUsage / Feedback / Failure telemetryを含める。

---

## Knowledge Notes — 検証チェック
- [ ] Source由来の事実と、再構成・外部補完を区別したか
- [ ] 数値は条件・出典とセットで残したか
- [ ] 導入時の失敗条件・運用Cost・Human reviewを確認したか
- [ ] 自分の環境へ適用する際にAPI / Platform / Team process差を洗い出したか

### Knowledge化するときに残すべき情報
- **採用理由**: なぜその設計を選んだか
- **捨てた案**: 何が不安定・高Cost・保守困難だったか
- **観測指標**: Quality / Performance / Usage / Failureを何で測ったか
- **制約**: Sourceで確認できる範囲と、外部補完の範囲
