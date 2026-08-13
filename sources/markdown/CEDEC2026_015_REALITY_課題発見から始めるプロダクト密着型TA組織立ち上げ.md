<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, REALITY, TechnicalArt, Organization, Automation, Production
level: production / organization
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# REALITY — 課題発見から始めるProduct密着型TA組織

## この資料で分かること

この資料が示すTechnical Art組織は、ArtとEngineeringの間を受け身で仲介するTeamではない。Production量が急増した現場へ入り、**どこがScaleしないかを測り、必要ならApp Feature実装まで踏み込み、AutomationとToolingでProduction Capacityを作る**組織として描かれている。

象徴的なのが、Gacha生産が月2本から月10本へ増え、Art Teamも1→3 Teamへ広がった局面である（p.21）。Asset量が5倍になると、人手ReviewやBranch Mergeを同じやり方で増やすだけではScaleしない。

---

## Scaling Problem — Production量が5倍でもHuman Workを5倍にしない

Gacha数増加に対して、資料ではBranch MergeとAsset ReviewのAutomationを進めている。

### Branch Merge

BeforeはBranch Treeを手動でMergeし、Conflict対応も人手だった。Afterでは**Notion上の定義をSourceとしてBranch Treeを構築し、順次自動Merge**する（p.28）。

ここでのAutomationはGit操作の省力化だけでなく、「どのBranchをいつMergeするか」というProduction PlanをMachine-readableな定義へ接続している。

### Avatar Validator

Asset Review増加に対してAvatar Validatorを開発し、**最大15時間分のCheckを自動化**、再Checkと手戻りを大幅削減した例が示される（p.35）。

| Production pressure | Before | Automation後 |
|---|---|---|
| Gacha | 月2本 | 月10本 |
| Art Team | 1 Team | 3 Team |
| Branch Merge | 手動 + Conflict対応 | Notion定義から順次自動Merge |
| Avatar Check | 高いReview負担 | 最大15時間相当を自動化 |

この関係から、TA TeamのKPIは「Toolを何個作ったか」ではなく、Production増加に対して人のCritical Workをどこまで増やさず済んだかで見るべきだと分かる。

---

## Senior KnowledgeをToolへ移し、Juniorでも完結できるようにする

資料では高度な知見が必要な作業をToolへ移し、Seniorしかできなかった作業をJuniorでも完結できる状態へ変える例を示す（p.52）。

これは単純なAutomationより組織的な効果が大きい。

- Seniorが毎回同じCheckをする必要が減る。
- JuniorがSelf-serviceで完結できる。
- Seniorは新しいRuleやTool改善へ時間を使える。
- 現場から次の効率化要望が出るFeedback Loopが生まれる。

## 成果を「雰囲気」でなく実測する

TA Teamでは成果計測を重視し、Art Teamの実測値をBaseに、見込みと実測を比較して改善点を探す（p.43）。

「Teamの雰囲気が良い」「Challengeできている」といった定性成果もあるが、Automation効果についてはActualを取る。この姿勢により、Toolingを目的化せずProduction Outcomeへ接続できる。

## Efficiencyを押し付けない

最後のPrincipleとして、資料は**効率化を押し付けず、現場が望むことをやる**、**効率化は目的ではなく成果へ近づくための手段**と整理する（p.63）。

TA組織の立ち上げで重要なのは「自動化できそうな作業」を外から探すことではなく、Product TeamのPainを理解し、Production Goalと結びつく改善を選ぶことになる。

## 組織設計として持ち帰ること

1. Production量の増加率とHuman Work増加率を分けて見る。
2. Manual operationを自動化するだけでなくSchedule / RuleのSource of Truthへ接続する。
3. Senior KnowledgeをValidator / Toolへ移してCapabilityを分散する。
4. Tool数ではなく実測Outcomeを取る。
5. 現場のPainからBacklogを作り、Automation自体をGoalにしない。

## 情報境界

月2→10本、1→3 Team、最大15時間Check等はREALITYの事例値。TA Teamの人員数、全Tool構成、費用対効果などEvidenceに無い情報は補完していない。
