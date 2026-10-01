# Development Agent Adoption

> Unity向けAI導入を、Code生成だけでなく実行環境、知識注入、検証Loop、組織定着、安全境界の複合施策として設計する。

- Knowledge ID: `ai.development_agent_adoption`
- Evidence maturity: **High**
- Context: Unity development + organization adoption
- Primary resources: `RES-20260724-010`, `RES-20260724-013`, `RES-20260729-001`

---
## Source-derived facts

- QualiArts資料はAI Agent活用を「環境整備」「知識注入」「開発効率化」の3本柱に分け、UnityではCompile、Play、Test、Log、Screenshot、動的実行が開発Loopに必要とする。
- 同資料はToolが多すぎると説明文がContextを消費しAgentが混乱するため、Unity操作を最低限かつ強力なToolへ集約する考えを示す。
- AppBot資料ではTool/MCPのWhite list、予算、Hands-onを整えても定着せず、熱意あるTeamと停滞Teamの二極化が起きた。
- 個人が使えることと、組織全体で日常的に使うことは別課題であり、現場Taskへの埋込み、推進責任、継続支援、成功事例の横展開が必要となる。

## Adoption pillars

| 柱 | 目的 | 成果物 |
| --- | --- | --- |
| Environment | AgentがCompile・Run・Validateできる。 | 最小Command surface、Capability manifest。 |
| Knowledge | 内製基盤・規約・Domain logicを必要量だけ渡す。 | Task Contract、Knowledge ID、Context routing。 |
| Workflow | Hypothesis→Mutation→Evidenceを反復する。 | State、Stop condition、Verifier。 |
| Organization | 利用を個人SkillからTeam標準へ変える。 | Owner、Support、Metrics、Practice。 |
| Security | Project/Company情報の流出を防ぐ。 | Personal Full-ControlとTeam Safe Importの分離。 |

## Minimal Unity tool surface

- Compile status、Console snapshot、Targeted tests、Play control、Scene/Asset validationを小さな型付きCommandとして提供する。
- 万能な自然言語Tool Catalogを肥大化させず、動的実行は許可範囲とAuditを持つ。
- ScreenshotやProject探索はPersonal用Optional機能とし、Team Safe Importerには実装しない。
- Capabilityが無い場合も計画は継続し、Gateをunavailableとして残す。

## Organization contract

- Hands-on参加数ではなく、実Task利用率、Accepted変更、手戻り、Security incident、Token/時間を測る。
- Teamごとに推進担当を置き、日常TaskへAgent利用を組み込む。
- 成功例だけでなく失敗・非適用Task・Tool overloadも共有する。
- 承認済ToolとData境界を明確化し、会社Projectで外部AIへFull Contextを送らない。

## Failure signatures

### Demoでは動くが業務で使われない

Task接続、既存Workflow、Support、責任者、権限が不足。

### Tool呼出しだけでTokenを消費

Tool Catalog過多、説明重複、Capability discovery不足。

### 検証前に完了する

Unity実行Loop、Evidence gate、Stop conditionが欠けている。

## Primary resources

RES-20260724-010、RES-20260724-013、RES-20260729-001
