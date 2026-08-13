<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, VHDX, COW, CAS, AIWorkflow
level: source synthesis
source_scope: full
coverage_status: complete
language: ja
-->
# TB級アセット時代の開発基盤再構成

## この資料で分かること
- 約600GB・230万File規模のWorkspaceを前提にVHDX SnapshotとCoWを利用する。
- Content Addressable Storageで差分をChunk配布し、Agentごとに隔離Workspaceを提供する。
- 個別File配布よりMount可能なWorkspace Snapshotを重視する。

## 原資料カバレッジ
- coverage_status: `complete`

## 情報境界
規模・数値は講演事例。
