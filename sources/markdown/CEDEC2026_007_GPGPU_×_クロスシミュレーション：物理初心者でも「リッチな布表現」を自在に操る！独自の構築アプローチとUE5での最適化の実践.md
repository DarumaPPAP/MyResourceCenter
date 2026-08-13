<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, GPGPU, Cloth, PBD
level: source synthesis
source_scope: full
coverage_status: complete
language: ja
-->
# GPGPU × クロスシミュレーション

## この資料で分かること
- PBD系Constraint SolverをGPUで動かす構成とUE5での最適化を扱う。
- Jacobi型更新、SoA/AoS、Branch Divergence、Solver統合を比較する。
- Solver統合で約0.95→0.81ms、Fetch Timingで約0.81→0.65msの例を示す。

## 原資料カバレッジ
- coverage_status: `complete`

## 情報境界
数値は原資料の計測例であり、他Projectへ直接一般化しない。
