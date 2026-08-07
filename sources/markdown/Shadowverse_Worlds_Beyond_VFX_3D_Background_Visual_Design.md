# 派手さと見やすさは両立できる — Shadowverse: Worlds Beyond エフェクト・3D背景のVisual設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: ShadowverseWorldsBeyond, VFX, 3DBackground, Readability, Shader, PostEffect, VisualDesign
level: visual design / production
engine: Shadowverse: Worlds Beyond
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

> **Extraction limitation**: このPDFは100MBを超え、現在のGoogle Drive connectorではraw本文を全取得できませんでした。原本はDriveで正本保持し、本稿の明示した「公開情報補完」部分はCEDEC公式セッション説明・公開レポートで照合しています。Sourceで確認できない実装詳細は追加していません。


- **原資料**: `派手さと見やすさは両立できるエフェクト_3D背景の超進化したビジュアル設計.pdf`

## 公開情報補完
- CEDEC2026公式: https://cedec.cesa.or.jp/2026/timetable/detail/s6980123728107/

## この資料で分かること
- 「誰もが直感的に楽しめる視認性」と「正統進化の続編」を同時に満たすVisual設計。
- 超進化、Card固有Effect、新Shader/Post Effect、Dynamic 3D Backgroundを画面全体の情報設計として統合する考え方。

![Design balance](./images/svwb_visual__design_balance_ja.svg)
*図: Visual Design Goal — **原資料タイトル・CEDEC公式説明で確認できる内容を基に日本語で再構成***

EffectではParticleSystem標準だけでは難しい複雑な色変化、新規Shader/Post Effect、立体感と緩急を使い、派手さを保ちながら重要な瞬間を読めるようにする。

![Effects](./images/svwb_visual__effects_ja.svg)
*図: Battle Effect設計 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

3D Backgroundでは戦況に応じるReal-time gimmickで没入感を上げつつ、Screen areaごとの情報量regulationを作り、Battle情報と競合しないようにする。

![Background](./images/svwb_visual__background_readability_ja.svg)
*図: 3D Background情報量 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

## 実装・設計へ持ち帰るポイント
- Visual qualityをEffect単体の豪華さで評価せず、Playerが読む情報との競合で評価する。
- 背景Detailにも画面Area別Budgetを持たせる。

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
