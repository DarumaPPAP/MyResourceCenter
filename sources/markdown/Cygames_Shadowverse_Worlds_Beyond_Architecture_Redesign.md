# Cygames流 最新スマートフォンゲームの技術設計 — Shadowverse: Worlds Beyond アーキテクチャ再設計

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Unity, MagicOnion, ServerAuthoritative, Architecture, Automation, Mobile, ShadowverseWorldsBeyond
level: architecture / production
engine: Unity / MagicOnion / Shadowverse: Worlds Beyond
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

- **原資料**: `Cygames流 最新スマートフォンゲームの技術設計 〜Shadowverse Worlds Beyondにおけるアーキテクチャ再設計の挑戦～.pdf`

## この資料で分かること
- 長期運用を前提に旧作の設計をそのまま流用せず、Park / Battleを再設計した判断。
- UnityとC# Serverの親和性を生かしたMagicOnion採用とReal-time space構成。
- Server-authoritative Battle LogicがSecurity、UX、Automated Testへ与えた効果。

## 1. 開発方針
Cygamesの現行例としてuGUI / URP / GitHub / Jenkins・GitHub Actions / MagicOnion / MasterMemory / Wwise / R3・UniTask等が紹介される。Editor拡張、自動Test、MVPでLogicをUnity外へ分離するなど、開発・運用Costを抑える基盤を前提にする。

![Park server](./images/svwb_arch__park_magic_onion_ja.svg)
*図: Park Server — **原資料の技術内容を基に日本語で再構成***

Parkは多数Playerが交流するReal-time空間。Photon / Node.js等との比較から、C# code共有、Unityとの親和性、拡張性を評価してMagicOnionを採用。1 serverで複数Spaceを管理し、Spaceごとの処理を並列化する。Park→Battle連携はRelay経由HTTPでRuleや対戦者情報を渡す。

![Battle streaming](./images/svwb_arch__battle_streaming_ja.svg)
*図: Park内Battle配信 — **原資料の技術内容を基に日本語で再構成***

Battle動画を配るのではなく、Battle情報をPark server経由でClientへ送り、各ClientでBattleを描画。専用`Battle3DObj` LayerとCameraでRenderTextureへ出す。通常Battle約12ms / 500MBに対し、Park共存時は約2ms / 100MBを目標とし、背景やSpine静止画化、解像度低下、Post削減、3D Model/VFX簡略化等を行った。100人相当の状況はDFrameで自動化し計測する。

![Server battle logic](./images/svwb_arch__server_battle_logic_ja.svg)
*図: Battle Logic再設計 — **原資料の技術内容を基に日本語で再構成***

## 2. Server-authoritative Battle
旧作ではClient/Server双方がBattle Logicを持ち、不正対策・非公開情報・AI処理・相手通信の影響が複雑だった。Worlds BeyondではBattle LogicをServerへ完全移行し、Presentationと分離。通信待ちによる操作感悪化はHit領域可視化や処理計測、演出Timing調整で隠す。

Server単体の自動Debugは資料例で1 battle約10ms、Client自動操作では数分。2か月間隔のCard pack開発にも寄与した。

## 実装・設計へ持ち帰るポイント
- Architecture変更はSecurityだけでなくTestability / UX / Content cadenceまで含めて評価する。
- Remote rendering/streamingは「品質を下げる」ではなく用途別Budgetを定義して再設計する。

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
