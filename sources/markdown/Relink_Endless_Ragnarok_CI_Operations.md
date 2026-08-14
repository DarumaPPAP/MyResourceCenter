# Relinkを拡張せよ — Endless Ragnarokの開発速度と品質を守るCI運用

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_raw_pdf_visual_review_172_pages
coverage_status: complete
language: ja
source_id: 1CRGQj2V5SKozAcQ0raotcmG5c3FSm8Sr
document_id: DOC-197D9EECCD46
-->

## この資料で分かること

- 大規模DLC / 拡張開発で、Build時間・Asset Data・最終Imageの品質問題を同じCI Problemとして混ぜない設計。
- JenkinsのJob結果とBuild Machineの状態をDatadog上で同じ時間軸へ重ね、Bottleneckを推測ではなくEvidenceで特定する運用。
- Product Dataと分離したAnalysis Fileを作り、Asset Conversionの設定・Error・Size・Tool Versionを後から分析可能にする仕組み。
- Static AnalysisでProject全体のFailure Patternを検知し、発見したBugをDetectorへ変えて再発防止へ戻す方法。
- SnapshotQAでFinal Imageを比較する前にRandom / Time / Jitter / Framerateを固定し、「説明可能な差分」を作る重要性。

## 情報境界

原本は165MB超・172ページの画像主体PDFでText Layerが利用できないため、本Noteは全172ページをRenderしてVisual Reviewした。Datadog / Jenkins / Kibana / SnapshotQAの構成や数値はEndless Ragnarok開発環境の事例であり、別Projectの推奨ThresholdやMachine台数へ一般化しない。

## 1. Scale Problem — 量が増えると3種類のFailureが増える

![CI Three Quality Layers](./images/relink_ci__three_pillars_ja.svg)

Endless RagnarokではRelink本編を拡張しながら大量のDataとPlatform Buildを扱う。Sourceが最初に分けるProblemは3つある。

1. Data / Platformの増加で**Build時間が増える**。
2. 新規要素と既存Dataの組み合わせで**Asset / Data不整合が増える**。
3. 変更の影響が広がり、**最終Imageの意図しない破損を見逃しやすくなる**。

これらへ同じValidationを当てるのではなく、Infrastructure、Asset/Data、Final Imageの3 Layerへ分離する。

## 2. Datadog — Build Failureを時間軸のEvidenceへ変える

![Datadog Observability](./images/relink_ci__datadog_ja.svg)

開発環境にはPerforce / Subversion / Git / Jenkins / Slack等があり、Pull Requestを起点に複数種類のBuild Testが動く。資料ではBuild種類がPlatform組み合わせで増え、Machine群と多数Jobの状態を人手で追うことが難しくなった経緯が示される。

Datadogには次を同じ時間軸で集約する。

- CPU / Disk / Cache等のBuild Machine側Metric。
- Jenkins CI VisibilityのJob結果。
- Waiting / Execution time。
- Failure / Alert。

これにより「Buildが遅い」を、どのMachine状態・どのJob・どの時間帯に対応する現象かへ分解できる。

## 3. Observability Loop — Alertを改善完了判定まで使う

Source例ではPR Buildが20分を超える、Build Machine待ちが3分を超える、といったMonitorを運用する。Alertは通知だけで終わらず、Cache容量不足やLTO Job allocationの偏りを特定する入口になる。

Cache追加やJob配分改善後は、同じDashboard / Alert量で改善を確認する。つまりObservabilityは原因特定だけでなく、**Fixが本当にSystem全体へ効いたかを測る検証系**でもある。

## 4. Analysis File — Product Dataを汚さず検査情報を残す

![Static Analysis Pipeline](./images/relink_ci__static_analysis_pipeline_ja.svg)

Asset数が増えると、個々のAssetが正しいかだけでなく「全体で何が外れ値か」「いつ設定が変わったか」を見たい。しかしProduct Dataへ分析用情報を混ぜるとRuntime側へ影響する。

そこでConversion時にProduct Dataと並行してAnalysis Fileを出力する。資料で扱われる情報にはData Size、Comment、Import / Convert Setting、Error情報、Tool Version等が含まれる。

この分離により、Runtime Productを変えずにProduction Evidenceを蓄積できる。

## 5. Static Analysis — Asset数が増えても全体を見る

Analysis ToolはAnalysis Fileを読み、Naming、LOD、Material、Texture等のDefectやDistributionを検査する。CIで定期実行し、Kibana等へ集約することで、個別AssetのInspector確認からProject-wideなQuality Scanへ移る。

資料では最終的に多数のAnalysis Toolが開発・運用され、Shader Settingの不備、LOD比率、Fade Setting等の異常をBulk Detectionしている。

## 6. Failure → Rule — BugをDetectorへ変換する

重要なのはStatic Analysisを最初から完全設計しないことだ。実際のFailureが見つかったら、

```text
Bug
 ↓
Pattern抽出
 ↓
Project-wide Scan
 ↓
Batch Fix
 ↓
Detector / CI Rule追加
```

という順でProduction Knowledgeへ変換する。

一度直したAssetだけを正常化するのではなく、同じ失敗がProject全体にないかを確認し、将来の再発も機械検知できるようにする。

## 7. SnapshotQA — Pixel Diffより先にReproducibilityを作る

![Snapshot Reproducibility](./images/relink_ci__snapshot_reproducibility_ja.svg)

Final ImageのAutomatic Comparisonは、単に2枚の画像を引けば成立するわけではない。Random、Time、Jitter、Variable Framerate、Previous Frame依存等が残っていると、正しい変更でも大量Diffになる。

Sourceはまず同一Inputから同じ状態を再現することを重視する。FramerateやRandom Seed等を固定し、Input条件を記録して、**差分が出た理由を説明できる状態**を作る。

SnapshotQAの本質はPixel ComparatorよりDeterministic Capture Contractにある。

## 8. SnapshotQA Operations — Final Imageを継続的なBlack-box Testへする

![SnapshotQA](./images/relink_ci__snapshotqa_ja.svg)

Operational FlowはCapture → Evaluate → Store → Visualize。Jenkins / AutoPlay / SnapshotQAを通じて画像を取得し、Comparison結果や履歴をDB / Dashboardへ残す。

Diffが出たら、

1. Alertを確認する。
2. Before / After / Diffから原因を特定する。
3. 意図しない変更なら修正を依頼する。
4. Fix後に再Captureして差分消失を確認する。
5. 意図した変更なら履歴として残す。

これによりFinal Imageが「リリース直前に人間が見るもの」から、継続的なBlack-box Testへ変わる。

## 9. 3 Layerは互いの代替ではない

Datadogが緑でもAsset設定は壊れ得る。Static Analysisが通っても最終Imageは壊れ得る。SnapshotQAだけではBuild Bottleneckの原因は分からない。

```text
Infrastructure  → Datadog
Asset / Data    → Analysis File + Static Analysis
Final Image     → SnapshotQA
```

異なるFailureへ異なる観測手段を置き、見つかった失敗を次のRuleへ戻す。この分離とFeedback Loopが、規模拡張時のCIを単なる「Build自動化」からProduction Knowledge Systemへ変えている。
