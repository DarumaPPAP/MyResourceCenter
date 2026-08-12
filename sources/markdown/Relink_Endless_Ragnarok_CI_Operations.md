<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CI, Datadog, Jenkins, StaticAnalysis, SnapshotQA, VisualRegression, AssetValidation
level: production / CI quality
engine: Jenkins / Datadog / Cygames console pipeline
source_format: PDF
source_scope: partial
coverage_status: partial
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Relink: Endless Ragnarok — CIをInfrastructure / Data / Final Imageの3 Layerで守る

## この資料で分かること

- 大型Expansionで増えるCI Riskを、Build Infrastructure / Source Asset・Data / Final Product Imageへ分解する考え方。
- 約50 Build Machine・約500 Jenkins Job規模をDatadogで可視化し、遅延やController障害を時間軸で原因へ結びつける運用。
- Naming / LOD / Texture分布 / Shader assignment等を35のStatic Analysis Toolへ蓄積する方法。
- 実機Final ImageをReferenceと比較する`SnapshotQA`をBlack-box Testとして使う理由。
- Production BugをPattern→Project-wide Scan→CI Ruleへ変換し、失敗知識を自動検査へ蓄積するLoop。

## 3 Layerへ分ける

![Three pillars](./images/relink_ci__three_pillars_ja.svg)

*原資料/公開Sourceで確認済みの内容を基に日本語で再構成。*

| Layer | Failure | Mechanism |
|---|---|---|
| CI Infrastructure | Build delay / Controller failure | Datadog observability |
| Asset / Data | Setting omission / inconsistency | Static Analysis |
| Final Image | Unintended visual change | SnapshotQA |

1つのValidationへ全部押し込まず、Failureが生まれるLayerごとに検査方式を変える。

## Datadog — 「遅い」を時間軸のEvidenceへ変える

![Datadog CI visibility](./images/relink_ci__datadog_ja.svg)

*原資料/公開講演レポートで確認済みの内容を基に日本語で再構成。*

Source-derived/publicly verified valuesでは約50 Build Machine、約500 Jenkins Job。Build durationだけでなく同時間帯のMachine/Job状態を関連付け、PR集中やCache枯渇等の原因を絞る。

Jenkins ControllerではDisk I/OとNIC起因のUnresponsive stateという障害例があり、保存Metricから原因特定後、Metric送信停止/Log Warning等を次のAlertへ追加した。Observabilityを**障害解析→監視Rule更新**のLoopとして使う。

## Static Analysis — Failure PatternをDetectorへ変える

Naming、LOD設定、Texture Resolution/Setting分布、Shader assignment等を機械的に横断確認する。Source-derived materialでは最終的に35 Analysis Toolが運用された。

Hard thresholdだけでなく、他AssetとのDistribution/Outlierを見る。1件のProduction Bugを直して終わらず、同種AssetをProject-wide scanし、Batch Fixし、Detection conditionをCIへ追加する。

## SnapshotQA — Final ImageをBlack-boxで検査する

![SnapshotQA](./images/relink_ci__snapshotqa_ja.svg)

*原資料/公開講演レポートで確認済みの内容を基に日本語で再構成。*

実機でReproducible conditionのImageをCaptureし、Referenceと比較、Result/Metadata/Historyを保存して可視化する。Renderer内部のUnit Testでは拾いにくいShader/Asset/Data変更の最終Visual impactをProduct boundaryで見る。

Image comparisonはCamera/Animation/Particle/Random/Time等が安定して初めて意味を持つため、**Visual Regressionより先にReproducibilityがRequirement**になる。

## CIをProduction Knowledge Baseへする

`Bug → Failure Pattern → Project-wide Scan → Batch Fix → CI Rule`の循環により、CI Tool数は単なるCheck数ではなく、Projectが過去に経験したFailureの機械化されたKnowledgeになる。

## 情報境界

- 原本PDFは100MB超で、今回のMigration turnではDrive ConnectorからRaw全ページを再取得できなかった。
- 本文は以前の登録時に原本/公開講演レポートから確認済みのSource-derived Factを再構成したもの。
- したがって`source_scope: partial` / `coverage_status: partial`。Slide固有の未確認数値やTool implementationを追加していない。
- 既存3図はThree Layers / Observability / SnapshotQAというCritical Clusterとして継続採用した。
