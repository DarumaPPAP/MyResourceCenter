# Relinkを拡張せよ — Endless Ragnarokの開発速度と品質を守るCI運用

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: CI, CD, Datadog, Jenkins, StaticAnalysis, SnapshotQA, VisualRegression
level: production / CI quality
engine: Jenkins / Datadog / Cygames console pipeline
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

> **Extraction limitation**: このPDFは100MBを超え、現在のGoogle Drive connectorではraw本文を全取得できませんでした。原本はDriveで正本保持し、本稿の明示した「公開情報補完」部分はCEDEC公式セッション説明・公開レポートで照合しています。Sourceで確認できない実装詳細は追加していません。


- **原資料**: `Relinkを拡張せよ _GRANBLUE FANTASY Relink_Endless Ragnarokの開発速度と品質を守るCI運用.pdf`

## 公開情報補完
- CEDEC2026公式: https://cedec.cesa.or.jp/2026/timetable/detail/s69801c8a627d7/
- 詳細な講演レポートで、Build farm規模・Static analyzer数・SnapshotQA構成を照合。

## この資料で分かること
品質と開発速度を守るため、(1) DatadogによるCI環境観測、(2) Asset static analysis、(3) 実機画像比較`SnapshotQA`の3軸を使う。

![Three pillars](./images/relink_ci__three_pillars_ja.svg)
*図: CI Quality Strategy — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

![Datadog](./images/relink_ci__datadog_ja.svg)
*図: CI Visibility — **公開講演レポートで確認できる数値・内容を基に日本語で再構成***

公開レポートでは約50台のBuild machine、約500 Jenkins build-related jobs。Infrastructure metricsとCI job結果を合わせて、PR集中やBuild cache枯渇、ControllerのDisk I/O / NIC異常を特定し、AlertとMachine配分改善につなげた。

Static analysisは35 tool。Mesh命名、LOD欠損、Texture resolution/settings、Shader assignment、LOD mesh size mismatch等を検査し、同種Assetの傾向からRuleを増やす。

![SnapshotQA](./images/relink_ci__snapshotqa_ja.svg)
*図: SnapshotQA — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

SnapshotQAは実機でRenderしたSnapshotをReferenceと比較し、Jenkins / SQLite / Kibana等で結果・履歴を管理する。Renderer内部ではなくFinal ImageをBlack-box testし、「変わった」だけでなく「変わらなかった」証拠を継続保存する。

## 実装・設計へ持ち帰るポイント
- CI自身のCapacity/FailureをObservability対象にする。
- Asset lintとVisual regressionを分け、Source dataとFinal imageの両方を守る。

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
