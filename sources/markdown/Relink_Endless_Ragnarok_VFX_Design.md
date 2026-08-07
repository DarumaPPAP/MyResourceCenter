# アートとゲームデザインをつなぐVFX設計 — Endless Ragnarokにおける表現と可読性

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: VFX, Readability, CombatDesign, InformationDensity, ArtDirection, Relink
level: visual design / game design
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

> **Extraction limitation**: このPDFは100MBを超え、現在のGoogle Drive connectorではraw本文を全取得できませんでした。原本はDriveで正本保持し、本稿の明示した「公開情報補完」部分はCEDEC公式セッション説明・公開レポートで照合しています。Sourceで確認できない実装詳細は追加していません。


- **原資料**: `アートとゲームデザインを繋ぐVFX設計.pdf`

## 公開情報補完
- CEDEC2026公式: https://cedec.cesa.or.jp/2026/timetable/detail/s698020b3129f2/

## この資料で分かること
- VFXを単なる「演出」ではなく、Playerの**見る→判断する→入力する**を支える補助情報として扱う。
- 4人同時・高密度3D Actionで世界観への調和と可読性を両立する判断軸。
- Endless Ragnarokで導入した空間方向・Energy量・時間方向の3軸による情報密度Control。

![Support information](./images/relink_vfx__support_information_ja.svg)
*図: VFXは補助情報 — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

世界観へ馴染ませすぎると重要Signalが背景へ埋もれ、可読性だけを強調するとEffectがArtから浮く。このConflictを「眩しい/読めない」の感覚論で終わらせず、VFXのRoleをGame Design側と共有可能な設計Layerへ変える。

![Three axis](./images/relink_vfx__three_axis_density_ja.svg)
*図: 3軸情報密度Control — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

Endless Ragnarokでは前作の情報過密問題に対し、**空間方向 / Energy量 / 時間方向**へ分解してVFX強度を調整する。何が重なって読めないかをParameter spaceへ落とすことで、華やかさを残しながら重要Signalを保護する。

![Art readability](./images/relink_vfx__art_readability_ja.svg)
*図: Art Harmony × Readability — **CEDEC公式説明で確認できる内容を基に日本語で再構成***

## 実装・設計へ持ち帰るポイント
- VFX reviewを「見た目の好み」ではなく情報のRoleとPriorityで行う。
- Character/VFX/Background/UIを別々に最適化せず、画面全体の情報密度として見る。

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
