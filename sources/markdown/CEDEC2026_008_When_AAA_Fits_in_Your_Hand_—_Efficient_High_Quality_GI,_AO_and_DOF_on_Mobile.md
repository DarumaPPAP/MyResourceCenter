<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, MobileRendering, UE5, RTXGI, GTAO, DOF, Thermal
level: architecture / optimization
source_format: PDF
source_scope: partial
coverage_status: partial
language: ja
-->

# When AAA Fits in Your Hand — MobileでGI / AO / DOFを成立させるBudget設計

## この資料で分かること

確認済みEvidenceから読み取れる中心は、AAA向けRendering TechniqueをそのままMobileへ縮小するのではなく、**UE5 Mobile RendererへPlugin主体で差し込み、Engine改変を最小化しながらThermalを含む持続可能なBudgetへ落とす**というArchitecture方針である。

対象TechniqueはRTXGI、GTAO、Diaphragm DOF。性能評価ではiPhone 14 Pro、1452×670 Render → 1704×788 Outputを条件とし、最大性能状態では60 FPSをTargetにする一方、製品では長時間安定性のため30 FPS capを想定している。

> **Coverage note:** 原資料全体のVisual Reviewが未完了のため、各Algorithm内部の詳細はこのNoteでは断定しない。

---

## Engine ForkではなくPlugin-firstを選ぶ

UE5 Mobile Renderer上へ実装する際、基本方針はPlugin主体とし、Engine Sourceの変更を最小化する。どうしても必要な箇所だけInjection PointをHookする。

この判断はAlgorithm性能とは別にProduction Costを扱っている。

- Engine Upgrade時のMerge Costを下げる。
- Rendering Feature単位でOn / Offや検証をしやすくする。
- Engine本体へ広いPatchを持たず、必要な接点だけを管理する。

Mobile向け高度Renderingでは「速いShader」だけでなく、**継続運用できるIntegration形態**がRequirementになる。

## 比較条件を落とさない

| 条件 | Evidenceで確認できる値 |
|---|---|
| Device | iPhone 14 Pro |
| Internal Render | 1452 × 670 |
| Output | 1704 × 788 |
| Maximum-performance test | 60 FPS target |
| Product assumption | 30 FPS cap |
| 対象 | RTXGI / GTAO / Diaphragm DOF |

性能値を読むとき、60 FPSだけを抜き出すと誤解する。資料では最大性能状態と製品運用を分け、**Thermal Throttlingを避ける長時間Budget**を前提に30 FPS capを置いている。

## Mobile Renderingでの本質 — Peak性能ではなくSustained性能

Mobile SoCでは短時間Benchmarkで60 FPSを出せても、その状態が長時間継続できるとは限らない。資料の設計は、瞬間的なPeakではなくSustained Performanceを製品側のBudgetへ置く。

したがってGI / AO / DOFの採用判断は次の順番になる。

1. Technique単体が動くか。
2. Mobile Rendererへ保守可能な形で統合できるか。
3. Target ResolutionでFrame Budgetに入るか。
4. 長時間実行時のThermal Budgetでも成立するか。

## 情報境界

RTXGI / GTAO / Diaphragm DOFそれぞれの具体的Algorithm、Pass構成、ms値は現在のEvidence Ledgerでは十分に確認できないため補完していない。ここでのNoteはArchitecture・測定条件・Thermal方針までの`partial` Knowledgeである。
