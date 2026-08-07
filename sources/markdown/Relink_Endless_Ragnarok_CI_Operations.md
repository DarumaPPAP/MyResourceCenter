# 『Relink』を拡張せよ — Endless Ragnarokの開発速度と品質を守るCI運用

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: CI, CD, Datadog, Jenkins, StaticAnalysis, SnapshotQA, VisualRegression, QA, AssetValidation
level: production / CI quality
engine: Jenkins / Datadog / Cygames console pipeline
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: Google Drive原本PDFは100MBを超え、現在のConnectorではraw本文を全取得できません。このため本稿は、原本を正本として保持しつつ、**CEDEC 2026公式セッション説明と公開講演レポートで確認できた内容だけ**を詳細化しています。Slide固有の未確認情報は追加していません。

> **情報境界**: 以下の具体数値・事例（約50 Build Machine、約500 Jenkins Job、35 Static Analysis Tool、Controller障害、SnapshotQA構成等）は公開講演レポートで確認済みです。原本全Slideの章構成を再現したものではありません。

- **原資料**: `Relinkを拡張せよ _GRANBLUE FANTASY Relink_Endless Ragnarokの開発速度と品質を守るCI運用.pdf`
- **公式セッション**: CEDEC 2026
- **講演者**: 藤井 章暢 / 德松 航大 / 朝重 宏紀
- **対象**: Console / PC
- **公開情報で確認できる3本柱**:
  1. DatadogによるCI Environment可視化
  2. Asset / Data Static Analysis
  3. 実機Rendering ResultのAutomated Image Comparison `SnapshotQA`

## この資料で分かること

- 大型ExpansionでSource / Asset / Product Dataが増えたとき、CIの問題を「Jobが遅い」でまとめず、**Build Infrastructure / Source Data / Final Visual**の3 Layerへ分解する方法。
- 約50 Build Machine / 約500 Jenkins Job規模で、どのMachine・どの時間帯・どのBuildが遅いのかをDatadogで相関させる考え方。
- Asset Qualityを単一閾値だけで判定せず、Naming / LOD / Texture distribution / Shader assignment等を機械的に横断確認する方法。
- Visual RegressionをRenderer内部のUnit Testではなく、**実機Final ImageのBlack-box Test**として扱う価値。
- 「何かが変わった」だけでなく「何も変わっていなかった履歴」をQuality evidenceとして保存する考え方。

---

# 1. Endless Ragnarokで増えた3種類のRisk

Endless RagnarokはRelinkの大型Expansionとして:

- 新規Platform対応
- Character追加
- 遊び / Content追加

が行われ、Source Code・Asset・製品Dataが増えた。

CEDEC公式説明と公開レポートでは、その結果として3つの課題が整理されている。

## 1.1 Build Timeの増加

Project規模が増えるほどCI処理量も増える。

しかし「Buildが遅い」という現象だけ見ても:

- Machine resource不足
- PRの同時集中
- Cache枯渇
- Jenkins側障害
- Network / Disk問題

のどれか分からない。

## 1.2 Data設定漏れ・不整合

Asset数が増えると、個別Reviewだけでは:

- Naming規約違反
- LOD設定漏れ
- Texture設定の異常
- Shader誤設定

等を取りこぼしやすい。

## 1.3 意図しない見た目変更

Source / Assetが正しく見えても、最終Rendering Imageが変わるCaseがある。

Graphics Qualityでは「CodeがCompileした」だけではProduct保証にならない。

![Three pillars](./images/relink_ci__three_pillars_ja.svg)

*図: CI Quality Strategy — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

---

# 2. Qualityを3 Layerへ分ける

3つの対策は、それぞれ守る対象が違う。

| Layer | 問題 | 対策 |
|---|---|---|
| CI Infrastructure | Buildが遅い / 壊れる | Datadog observability |
| Source Asset / Data | 設定漏れ / 不整合 | Static Analysis |
| Final Product Image | 意図しないVisual差分 | SnapshotQA |

この分離が重要。

例えばVisual Regressionだけ入れても、Build Machine自体が不安定ならCIは回らない。Static Analysisだけでも、Shader内部変更による最終Image破綻は拾えない。

---

# 3. DatadogによるCI Environment可視化

![Datadog](./images/relink_ci__datadog_ja.svg)

*図: CI Visibility — **公開講演レポートで確認できる数値・内容を基に日本語で再構成***

公開レポートで確認できる規模:

- Build Machine: **約50台**
- Build関連Jenkins Job: **約500 Job**
- Machine / Job構成は常に変化

この規模では、人間が「最近遅いMachineはどれか」を記憶で追うのは難しい。

## 3.1 Infrastructure Metrics

各Build MachineのInfrastructure状態をDatadogへ記録する。

観測対象の具体Field全ては公開されていないが、ReportではMachine状態とBuild結果を時間軸で関連付けられるようにしたことが説明される。

## 3.2 Jenkins実行結果をCI Visibilityへ

Jenkins側のExecution ResultもDatadog CI Visibilityで記録。

これにより:

```text
Build duration spike
  ↓
同時間帯のMachine状態
  ↓
同時間帯のJob / PR集中
  ↓
原因候補を絞る
```

という調査ができる。

---

# 4. 実際に見つかったBuild遅延要因

公開レポートでは具体例として:

- 予想外のPull Request集中
- Build Cache枯渇

が挙げられる。

これらを可視化できたことで、Build Machineの割り当てを見直した。

重要なのは、Machine数を闇雲に増やすのではなく、**実際のJob distribution / Cache状態を見てCapacityを調整する**こと。

---

# 5. Jenkins Controller障害もObservability対象

開発中、Jenkins Controllerで大きな障害が2回発生したと公開レポートにある。

## 5.1 Disk I/O Failure

ControllerのDisk I/O異常。

## 5.2 NIC起因のUnresponsive State

Network Interface関連で応答不能状態になったCase。

いずれも保存していたMetricから原因を特定できた。

## 5.3 再発防止

その後:

- Metric送信停止の検知
- Log Warningの検知

等をAlert条件へ追加。

つまりObservabilityは「障害の原因を後で見る」だけではなく、**一度起きたFailureを次の監視Ruleへ変換するLoop**として使う。

---

# 6. Static Analysis — Asset Qualityを機械的に守る

Projectが大きくなると、Asset QualityをFile sizeの上限だけで判定できない。

例えばTextureが4Kでも妥当なAssetはあるし、1Kでも他Assetと比べて不自然に重い場合がある。

公開レポートでは:

> Asset単体だけでなく、他Assetとの比較や設定分布を見る

方向が説明される。

---

# 7. Analysis File + Analysis Tool

Static Analysis用のDataとToolをCI Pipelineへ組み込む。

公開レポートで確認できる検査例:

- Mesh Naming convention違反
- LOD設定漏れ
- Texture Resolution分布
- Texture Setting分布
- 平均より重いDataの検出

最終的に**35個のAnalysis Tool**が運用された。

これは1つの巨大Linterを作るより、現場で見つかったFailure patternを小さなDetectorとして増やしていく運用と読める。

---

# 8. 「異常値」をDistributionで見る

単純なRule:

```text
Texture > 2048 → Error
```

では、Asset roleによってFalse Positiveが多くなる。

公開レポートではTexture resolution / settingを集計し、他Dataより重いものを見つける使い方が紹介される。

つまりStatic Analysisを:

- Hard rule validation
- Distribution / outlier detection

の両方へ使う。

---

# 9. 実際のData Failure例

公開レポートでは2つの具体例が紹介される。

## 9.1 意図しないShaderがCharacterへ適用

誤ったShader assignmentによりVisualが崩れた。

この種のFailureはFileが存在しCompileも通るため、単純なBuild validationでは見つけにくい。

## 9.2 LOD間Mesh Sizeが不自然

LOD Levelを切り替えたとき、Mesh size / shapeの関係が不自然になるCase。

Data自体は存在するが、**Cross-LOD consistency**が壊れている。

---

# 10. FailureをRuleへ還元する

問題が1 Assetで見つかったら、その1件だけ手修正して終わらない。

公開レポートでは:

1. 同種AssetをBatch検出
2. 同じ問題をまとめてFix
3. Detection conditionへ追加
4. 次回から早期検出

というLoopが説明される。

```text
Production Bug
  ↓
Pattern抽出
  ↓
Project-wide Scan
  ↓
Batch Fix
  ↓
CI Rule追加
```

CI ToolがProduction knowledgeを蓄積する構造。

---

# 11. Manual Visual Checkの3つの限界

Final Visual確認を人間だけで続けると、規模拡大に対して:

- Verification Cost
- Coverage
- Sustainability

の3点で追いつかなくなる。

特に大型Projectでは、毎Buildで全Scene / 全Platformを人間が目視できない。

---

# 12. SnapshotQA — 実機Final ImageのBlack-box Test

![SnapshotQA](./images/relink_ci__snapshotqa_ja.svg)

*図: SnapshotQA — **CEDEC公式説明・公開講演レポートで確認できる内容を基に日本語で再構成***

`SnapshotQA`は、実機でRenderingした結果をSnapshotとしてCaptureし、Reference Imageと比較するSystem。

公開レポートで確認できる構成要素:

- Jenkins
- SQLite
- Kibana
- 実機Capture
- Reference Image
- Reproducible Condition Input

---

# 13. SnapshotQAのFlow

概念的には4 Stage。

```text
1. Capture
実機で決められた条件のImageを取得

2. Evaluate
Referenceと比較

3. Store
Result / Metadata / Historyを保存

4. Visualize
差分・履歴を確認
```

公開レポートでは「再現可能な条件をInputにする」ことで、意味のある差分だけ扱えるようにしたと説明される。

---

# 14. ReproducibilityがVisual Regressionの前提

Image Comparisonは、Camera / Animation / Particle / Random / Timeが毎回違えばNoiseだらけになる。

SnapshotQAで重要なのはComparator Algorithmそのものだけでなく、**同じ条件で同じSceneをCaptureできること**。

公開情報ではその入力仕様の詳細までは公開されていないため、具体Parameterは推測しない。

ただしArchitectureとして:

```text
Reproducible Input
  ↓
Deterministic-ish Capture
  ↓
Meaningful Difference
```

が前提になっていることは確認できる。

---

# 15. 差分検出からFixまでLoopを閉じる

SnapshotQAにより:

1. Differenceを検出
2. 原因を特定
3. Fix
4. 再Capture
5. Reference / Resultを確認

までのCycleを回せる。

Visual Regression Testは「赤くなったら人が見る」だけでなく、**原因究明と修正確認を継続可能にする履歴System**。

---

# 16. 「変わらなかった記録」に価値がある

公開講演レポートで特に強調される考え方。

Regression Testは普通「壊れた変更」を見つけるためのものと考えがち。

しかしSnapshotQAでは:

> この変更を入れてもVisualは変わらなかった

というEvidenceも価値を持つ。

## 利用例

- Refactoring
- Final verification
- Risky内部変更
- Rendering pipeline変更

で、意図した「非変更」を証明できる。

---

# 17. Black-box Testとしての位置づけ

Static AnalysisはSource Dataを見るWhite-box寄りのTest。

SnapshotQAは最終Output Imageだけを見るBlack-box Test。

```text
Source Asset
  ↓ Static Analysis
Engine / Shader / Runtime
  ↓
Actual Hardware Rendering
  ↓ SnapshotQA
Final Product Image
```

両方を持つことで:

- Data設定不備
- Renderer内部Bug
- Shader変更
- Platform差

の異なるFailure classをCoverしやすい。

---

# 18. 3本柱を組み合わせる意味

## Datadog

**CIが回り続けること**を守る。

## Static Analysis

**Input Dataが期待条件を満たすこと**を守る。

## SnapshotQA

**最終Visualが期待どおりであること**を守る。

この3つは代替関係ではなく、Pipelineの異なるLayerを守る。

---

# 19. 実装・設計へ持ち帰るポイント

- CI Jobの結果だけでなく、**CI Infrastructure自身をMonitoring対象**にする。
- Build durationをMachine Metrics / Queue / Cacheと同じTime axisで見られるようにする。
- Production障害を一度直して終わらず、Metric Alert / Static Ruleへ変換する。
- Asset validationはHard Thresholdだけでなく、同種AssetのDistribution / Outlierも見る。
- Static Analysis Ruleを実際のProduction failureから育てる。
- Visual RegressionはEditor Screenshotではなく、可能ならActual Hardware / Final Product pathでTestする。
- Image Comparison前にReproducible Capture条件を作る。
- DifferenceだけでなくNo-change historyも保存する。
- White-boxのAsset validationとBlack-boxのFinal Image testを併用する。

---

# 20. 読むときの注意点

- 本稿の詳細はCEDEC公式説明とDevelopersIOの公開講演レポートに基づく補完であり、Drive原本全Slideの文字起こしではない。
- Datadogで記録した全Metric名やDashboard設計は公開情報からは確認できない。
- 35 Analysis Toolの全一覧は公開情報では確認できない。
- SnapshotQAのImage Difference Algorithm / Threshold / PlatformごとのToleranceは公開情報では確認できない。
- `Jenkins / SQLite / Kibana`は公開レポートで確認できる構成要素だが、各Component間の完全なSchema / APIまでは公開されていない。

---

## Knowledge Notes — 検証チェック

- [ ] CI machine / Controller自身のHealthを取っているか
- [ ] Build durationとMachine状態を相関できるか
- [ ] Asset failureをRuleとしてCIへ還元できるか
- [ ] Cross-asset / Cross-LOD consistencyを検査しているか
- [ ] Visual Regressionを実際のTarget hardwareで回せるか
- [ ] Capture conditionを再現可能にしているか
- [ ] Difference履歴とNo-change履歴の両方を保存しているか
- [ ] Static AnalysisとFinal Image Testの責務を分けているか

### Knowledge化するときに残すべき情報

- **Scale**: 約50 Build Machine / 約500 Jenkins Build Job
- **Observability**: Datadog Infrastructure Metrics + CI Visibility
- **Static Analysis**: 35 Tool、Naming / LOD / Texture / Shader等
- **Regression**: SnapshotQA / Actual Hardware / Jenkins + SQLite + Kibana
- **重要思想**: Production Failure → Rule / Alertへ還元
- **価値**: 「変わった」だけでなく「変わらなかった」ことを証明する
