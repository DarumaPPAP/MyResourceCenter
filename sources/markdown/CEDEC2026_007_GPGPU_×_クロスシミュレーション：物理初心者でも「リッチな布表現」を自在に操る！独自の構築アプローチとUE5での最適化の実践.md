<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, GPGPU, ClothSimulation, PBD, ComputeShader, GPUOptimization
level: algorithm / optimization
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# GPGPU × Cloth Simulation — PBDをGPU向けData / Dispatchへ作り直す

## この資料で分かること

この講演の価値は「ClothをCompute Shaderへ移した」ことではない。CPU実装のAlgorithmをそのままGPUへ移しても十分な性能は出ず、**競合、Memory Layout、Branch Divergence、Dispatch回数、Data Fetch timingまでGPU向けに再設計する必要がある**ことを実測で示している。

基礎AlgorithmはPosition Based Dynamics（PBD）。布を構成するVertex間のEdgeをConstraintとして扱い、Structural / Shear / Bend等のConstraintを反復して満たすことで形状を維持する（pp.24-25）。

---

## PBDをGPUへ載せたとき最初に出る問題 — 同じVertexへの競合

Constraint単位で並列化すると、複数Constraintが同じVertexを書き換える。資料では最大12 Constraintが同じVertexを参照するCaseがあり、単純なParallel WriteではDeviceによって結果が変わったり破綻する問題を示している（p.42）。

### Jacobi型更新

Jacobi法を使うことで、各Constraintの補正を一度蓄積し、後段でまとめて反映できる。これにより競合を許容しつつParallel処理を成立させ、Dispatchを1回にまとめられる利点がある（p.51）。

一方でAtomic Operationを使う場合、その性能はDevice特性へ強く依存する。したがって「Raceが消えたから完成」ではなく、**Synchronization CostもHardware別に測る必要がある**。

---

## CPU Data Layoutを持ち込まない — AoSからSoAへ

資料では、CPU実装を愚直にGPU化しても理想の結果が得られなかった例として、Cloth Simulationが参照するData保持方法を見直している（p.67）。

`Array of Structures`より、GPUが同じAttributeを連続取得しやすい`Structure of Arrays`へ寄せることで、Memory Access PatternをCompute Shader向けにする。

重要なのは、Algorithm式だけをGPU化するのではなく、**Data LayoutをExecution Modelへ合わせる**ことである。

## Branchを減らす — 「無駄な計算をしない」が遅い場合がある

GPUではThreadごとにReturn timingが違うとWave / Warp内の足並みが崩れる。資料では、移動量0のときにBranchでSkipしていた処理を、0を乗算して同じ経路を通す方式へ変更している（p.75）。

また`length`のような重い処理を、加減乗除と逆平方根の組み込みFunctionへ分解する最適化も紹介される。

これはGPU Optimizationで頻出する逆転である。

> **計算量を減らすことより、Execution Laneを揃える方が速い場合がある。**

---

## 実測で見る最適化の積み上げ

| 変更 | 実測 | Source上の理由 |
|---|---:|---|
| 従来Solver | 約0.95 ms | 複数Solver / Dispatch |
| Solver統合 | 約0.81 ms | Dispatch 3 → 1 |
| Fetch timing最適化 | 約0.65 ms | Data Fetchの時点を見直し |

Solver統合では約0.14 ms改善（0.95→0.81 ms）が示され、Dispatchを3回から1回へ減らしたことが効果的だった（p.93）。さらにData Fetch timingを見直し、約0.16 ms改善して0.81→0.65 msとしている（p.99）。

資料には追加Caseとして0.65→0.36 ms、0.36→0.37 ms等も示されており、Optimizationが常に単調改善するわけではないことも読み取れる。

## 設計判断としてのまとめ

1. Constraint単位でParallel化するとWrite Competitionを最初に設計する。
2. Jacobi / Atomic等のSynchronization方式はDevice Costとセットで選ぶ。
3. CPU向けAoSをそのまま持ち込まず、GPU Accessに合わせてSoAを検討する。
4. Branchを減らし、Lane divergenceより多少の無駄計算を許容する。
5. AlgorithmだけでなくDispatch数とFetch timingをProfilerで見る。

## 情報境界

性能値は講演内の検証条件における値であり、GPU / Scene / Cloth規模が変われば再計測が必要。EvidenceにないHardware条件は補完していない。
