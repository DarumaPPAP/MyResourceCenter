# Engineering Delivery & Technical Art

> 高頻度Deliveryを支える組織運営と、Artist／Engineer間のProduction gapを埋めるTechnical Artを、普遍的な正解ではなく異なる成功事例から抽出する。

- Knowledge ID: `organization.engineering_delivery_ta`
- Evidence maturity: **High**
- Context: Case-study dependent
- Primary resources: `RES-20260724-012`, `RES-20260724-014`

---
## Source-derived facts

- 龍が如くStudio資料は40本以上のReleaseを支えた方針として、細かいRuleを決めない、将来より目の前の完成、属人化を悪としない、ProgrammerをDirectorに、並行開発、自家製Engineを挙げる。
- 同方針は組織の歴史・人材・信頼関係に依存し、一般的なBest Practiceとして無条件適用できない。
- Cygames TA資料はTAの本質を「できないをできるに変える」「専門領域間のGapを埋める」とし、聞く・伝えることを主要業務とする。
- TAの仕事はShaderだけでなく、Motion/Rig/UI/VFX/Procedural、Pipeline、Workflow、DCC/Engine Tool、Asset specification checkerまで含む。

## Two complementary perspectives

| 視点 | 強み | リスク |
| --- | --- | --- |
| Delivery autonomy | 経験者の判断速度、Parallel development、Owner明確化。 | 文化が無い組織での無秩序化。 |
| Technical Art bridge | 専門家が専門性を維持しつつProduction gapを埋める。 | TAが全問題の窓口になりBottleneck化。 |
| Tool/Pipeline | 手戻り削減、仕様順守、再現性。 | 過剰な中央集権と更新停止。 |
| Specialization | 経験・感覚を高速に活用。 | Bus factor、Review不能、知識孤立。 |

## Organization contract

- Rule数ではなく、Decision owner、Escalation、Integration point、Quality gateを明確にする。
- 属人知識は排除ではなく、相談経路・Evidence・再現Toolで補強する。
- TAはRequirement translation、Prototype、Tool、Guide、Trainingのどこを担当するかScope化する。
- 共通基盤はProject固有表現を奪わず、Import/Validation/Preview等の摩擦を減らす。

## Failure signatures

### Ruleを減らして混乱する

経験、信頼、Owner、Release cadenceを無視して表面だけ模倣している。

### TAへ依頼が集中

Self-service Tool、Guide、Priority、Support boundaryを確認。

### 共通Toolが使われない

現場Requirement、導入Cost、DCC/Engine Version、Feedback loop不足。

## Validation

Release lead time、Defect、手戻り、Tool adoption、Support負荷、Onboarding、Decision latencyを測り、単なるDocument数やRule数を成功指標にしない。

## Primary resources

RES-20260724-012、RES-20260724-014
