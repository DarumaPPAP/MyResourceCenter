# 属人化を叩き割れ！ — REALITY 8年目プロダクトのAsset Production Flow再設計

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_pdf_text_review_95_pages
coverage_status: complete
language: ja
source_id: 1szfKfyl5pDaViOhGHo3HMXSzHMMZCkAc
document_id: DOC-6AD63339658B
resource_id: RES-20260812-003
original: CEDEC2026_REALITY-asset-flow.pdf
level: production / pipeline architecture
engine: Unity / Maya / Photoshop / GitHub Actions
-->

## この資料で分かること

- 8年運営・大量Asset Productionで「制作加速」と「事故を起こさない安定化」を両立するために、Pipelineの責務をどう分解したか。
- 品質担保の安定化と管理の安定化を分け、2D / 3D / Unity / Master Data / Build / PR / ReleaseへToolingを配置する方法。
- 複雑な仕様をManualへ書き出すだけではなく、Tool側へ暗黙知を閉じ込めて「ToolがOKなら次へ進める」Contractへ変える考え方。
- Unknown Specを自動Acceptせず停止させることで、Automationが仕様逸脱を拡散するFailureを防ぐ方法。
- PR ReviewをUnity Editorでの長時間目視からCIへ移し、Binary / Data参照を含む結果をPRへ返す運用。

## 情報境界

原本PDF 95ページをText Layerで全文Reviewした。月340以上の新規Item、2800以上の新規File、月10本前後の新規Gacha、制作量約5倍、PR Review 5時間以上→5分などはREALITYのSource条件であり、他Projectの基準値へ一般化しない。本NoteはSourceが示すProduction Flow・Tooling・責任分離を整理し、未記載の内部Class / CI実装詳細は補完しない。

## 1. 量産が増えると「効率化」だけではPipelineが壊れる

REALITYは2018年Releaseの長期運営Productで、Source時点ではAvatar / Furnitureを合わせて毎月340以上の新規Item、2800以上の新規Fileを制作し、月10本前後の新規GachaをReleaseする。

事業方針の変化で制作量は過去の約5倍まで増加した。一方、Pipeline自体はRelease後長期間、大きく変わらない部分が残っていた。

```text
企画 → 2D → 3D → Master Data → Unity → Build → 実機確認 → PR Review → Release
```

長期運営ではAsset仕様・Data・例外が増え、経験者しか判断できない暗黙知が蓄積する。ここで作業を速くするだけでは、Review待ちと事故Riskが新しいBottleneckになる。

## 2. 「制作加速」と「安定化」を二者択一にしない

Sourceが置く二大命題は、**効率的に量産し続けること**と、**運用事故を起こさないこと**である。

![Quality / Management Stabilization](./images/cedec2026_003_quality_management_stabilization_ja.svg)

改善は次の2方向へ分けられる。

- **品質担保の安定化**: 誰が作っても高い水準へ到達し、手戻りを減らす。
- **管理の安定化**: Asset / Meta Data / Build / Review / Releaseでミスが起こり得ないFlowを作る。

この分離により、Artist作業を速くするToolと、Release事故を防ぐControlを同じ問題として混ぜずに設計できる。

## 3. Pipeline全体で「仕様を覚える仕事」を減らす

![REALITY Asset Pipeline](./images/cedec2026_003_reality_asset_pipeline_ja.svg)

改善の中心はManualを増やすことではない。複雑・多様な仕様をSystem側へ吸収し、作業者が創造的な作業へ集中できるようにする。

Sourceはこれを「思考の単純化」として扱う。仕様を知らなくてよいという意味ではなく、毎回すべての例外を人間が照合する必要をなくすということだ。

## 4. 2D — Senior Artistの目視規則をToolへ移す

PhotoshopのPSDでは、Item種別・Color Variation・Shader予定によってGroup / Layer構造、Opacity、Mask、色の塗り方等が変わる。以前はSenior Artistが目視で確認していた。

改善では仕様通りの構造かをCheckするToolを作り、従来のExtendScriptではなくAdobe UXPを導入して保守性・安全性・UIを改善する。

重要なのは「作業を自動化した」ことより、**正しさの判定基準を個人の記憶からExecutable Ruleへ移した**ことである。

## 5. 3D — MayaとUnityの往復を減らす

3DではMaya上でUnityの見た目を再現し、Unity組み込み後に初めて破綻が分かる往復作業を減らす。SourceではAvatar 2.0の体型変更等によって突き抜け調整が難しくなったことが背景にある。

DCCとRuntimeの差を最後の工程まで放置せず、制作中に近い見た目・Conditionを確認できるようにすることで、手戻りを早い段階へ戻す。

## 6. Unity組み込み — 約30 Category / 約50 Typeを一つの入口へ隠蔽する

Unity組み込みはItemの装着部位、Shader種別、Material Property等によって仕様が分岐する。Sourceでは約30 Category・約50 Type規模になり、Manual化しても「どの仕様へ該当するか」の照合自体が難しい状態になった。

そこで1つの画面・ButtonからItem Typeごとに分岐し、汎用処理Sectionの組み合わせでCheckを行うToolへ集約する。

運用Ruleも明確化される。

> ToolがOKを出せば問題ない。

これはToolが絶対正しいという宣言ではなく、**仕様更新時にToolも更新する責任をSystem側へ集約し、各作業者が個別判断しないContract**である。

## 7. Master Data — Unknown Specは止める

Master Data入稿では、過去Dataを含む全件Checkと、Server入稿内容とDatabaseのDiff確認を行う。

特に重要なのが、System上は動作しても過去に存在しないCombinationを「問題なし」と自動判定しないことだ。Sourceでは新規仕様に該当するCaseを検知すると処理を停止する。

Automationが知らない仕様を勝手に通すと、誤ったPatternが次の「正常例」へ混ざる。UnknownをStopさせ、人間が仕様として認定してからRuleへ戻す設計になっている。

## 8. PR Review — 5時間以上の目視をPR上のEvidenceへ変える

以前はEngineerがUnity EditorでFileを1つずつ確認し、1回のReviewに5時間以上かかることもあった。Gacha単位で約30 Item / 500 File規模となり、修正回数も含めると負荷が大きい。

![PR Review Automation](./images/cedec2026_003_pr_review_automation_ja.svg)

改善後はPRへ特定Labelを付けることでCheckを実行し、Item / File単位の結果をPR上へ返す。GitHub上では直接確認しづらいBinary DataやData間参照も、Unity Editorで行っていたCheckと同等の観点で処理する。

Sourceの結果例は**5時間以上 → 5分**。これは単なる高速化ではなく、Review EvidenceがPRへ残り、Engineerの役割を全Fileの目視から例外・設計判断へ移せることが大きい。

## 9. Build / Release — 作業依頼ではなくSelf-ServiceとCI/CDへ寄せる

最終PipelineではSlackBotから作業者自身がBuildできるFlowや、CI/CDでの詳細Check、Release対象の自動Merge等へ進む。

これにより「担当Engineerへ依頼して待つ」工程を減らしつつ、好きなTimingで何でもReleaseできるようにするのではなく、ControlをAutomation側へ置く。

```text
Self-Service
  +
Automated Validation
  +
Release Rule
  =
待ち時間を減らしながら責任境界を維持
```

## 10. 長期運営PipelineのGoalは「ベテランを増やす」ことではない

Sourceの改善は、熟練者の知識を全員へ教育して同じ判断力を持たせる方向ではない。

- 目視RuleをToolへ移す。
- Runtime確認を制作工程へ前倒しする。
- 複雑なUnity仕様を単一入口へ隠蔽する。
- Unknown Specは止める。
- PR ReviewをCI Evidenceへする。
- Build / ReleaseをSelf-Service + Controlへする。

結果として、制作量が増えても「この人しか分からない」工程を増やさず、品質と管理の両方をPipeline構造として維持する。長期運営で重要なのは、属人化したHeroic Operationを強化するのではなく、**事故しづらいDefault Pathを作ること**である。
