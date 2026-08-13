<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, CODEVEIN2, BulletSystem, DataDriven, ModularDesign, GameDesign, Launcher
level: architecture / gameplay system
source_format: PPTX
source_scope: partial
coverage_status: partial
language: ja
-->

# CODE VEIN II — Table + Module + Launcherで組むBullet System

## この資料で分かること

この講演は「Data-drivenにすればDesignerが自由になる」という単純な話ではない。旧Systemの**自由度が高すぎてProgramming知識・Learning Cost・役割不明瞭・安定性不足が生じる問題**と、逆に制限しすぎたData-driven Systemの**できることが少なくProgrammer実装がBottleneckになる問題**の両方を置き、Middle Groundとして`Table Management + Modular Functions + Launcher`を採用している（slides 20, 29-30）。

![CODE VEIN II Bullet System](images/cedec2026_026_bullet_system_ja.svg)

*原資料の技術内容を基に日本語で再構成（slides 7-20, 24-30）。*

> **Coverage note:** 全31 SlideのText LayerをScanし、主要Architecture SlideをReviewしたが、全Animation / FigureのVisual QAは未完了。`partial / provisional`。

---

## Problem — 「一つのBulletがPhase変化する」実装は再利用しづらい

連続落雷攻撃では、一つの雷が

1. Warning
2. Strike
3. Lingering lightning

へPhase変化する（slides 7-8）。

これを一つの特殊Bullet Classとして直接実装すると、そのAttack専用Logicが増え、他のAttackへ再利用しづらい。一方、それぞれのPhase単体なら既存Bullet機能で表現できる。

この観察から、**複雑なBulletを一つのObjectへ詰め込まず、単純なBulletを時間・消滅Eventで連結する**方向へ進む。

## Launcher — Bulletが次のBulletを生む

Launcherは「Bulletが新たなBulletを生成する」機能（slides 9-10）。Triggerは消滅時（slides 11-13）や指定時間後（slide 16）等を持つ。

落雷は次のように分けられる。

- Warning Bullet: Hitboxを持たなくてもよい。LifetimeをWarning時間として使う。
- Strike Bullet: Warning消滅時に生成。
- Lingering Bullet: Strike消滅時に生成。

`Bullet`という名前に「攻撃判定を持つProjectile」という意味を固定せず、**Timeline上のBehavior Block**として使うのがPointである。

## Empty Parent — 攻撃しないBulletも構造部品になる

空のBullet（Parent）を置き、指定時間後の生成や子BulletのTransform基準として使う（slide 17）。

これにより軌跡攻撃、連続生成、Explosion、Parent/Bone Attachment、Circular Motion等を既存Functionの組合せで作れる（slides 24, 27）。十字回転BeamのようなAttackをGame Designerが既存Functionから組んだ事例も示される（slide 25）。

---

## Adopted Architecture — Table + Module + Launcher

最終Systemは3要素で構成する（slide 20）。

| Layer | 責務 |
|---|---|
| Table Management | DataとしてParameter /構成を保持し、許可範囲を制御 |
| Module | 移動・生成・Explosion・Attachment等の汎用Behavior部品 |
| Launcher | Bullet同士を時間・Eventで連結し複合攻撃へする |

この構造ではProgrammerが「部品とSafety」を作り、Game Designerが部品を組み合わせてAttackを作る。

## Rejected extremes — 自由度と安定性の両端を避ける

資料のMatrixでは、旧方式の自由度が高すぎる側に、

- Programming knowledgeが必要
- Learning Costが高い
- 役割分担が不明瞭
- Stabilityが低い

という問題を置く（slide 29）。

一方、自由度を下げすぎると、

- できることが少ない
- Programmer実装がBottleneckになる
- Iterationが遅くなる

問題が出る。

Adopted SystemはTableでBoundaryを作り、Module / LauncherでComposabilityを戻す。つまりGoalはMaximum Freedomではなく、**Designerが自力で十分な表現を作れる範囲を、安全な部品で広げること**。

## Role Boundary

Programmerの役割はStabilityの担保、Game Designerの役割はCreativityの発揮（slide 30）。

この分担は組織論ではなくSystem Designへ埋め込まれている。DesignerがScriptへ降りなくてもAttackを作れ、Programmerは個別Attack実装ではなくReusable Moduleの品質へ集中できる。

## Productionへ持ち帰る設計原則

1. 複雑なState Machineを一Objectへ詰め込む前に、単純なBlockへ分解できるかを見る。
2. Event / LifetimeをBlock連結に使い、特殊CaseをLauncherへ吸収する。
3. Data-driven化で表現力を落としすぎない。
4. FreedomをScript開放で作らず、Reusable Moduleの組合せで作る。
5. Programmer / Designerの責任境界をSystem Capabilityへ反映する。

## 情報境界

本Noteは31 SlideのTextと主要Architecture Slideを再構成した`partial`版。Launcher内部Code、Table Schema、全Module一覧、Performance Cost等はSourceから確認できないため補完していない。
