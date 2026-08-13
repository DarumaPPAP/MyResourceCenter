<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, UnrealEngine5, ChaosVehicle, Motorcycle, Physics, Gameplay, Animation
level: production / physics implementation
source_format: PPTX
source_scope: full
coverage_status: complete
language: ja
-->

# CODE VEIN II — Unreal Engine 5 Chaos Vehicleで作るバイク物理

## この資料で分かること

この講演は「Chaos VehicleのParameterを調整すればRealなMotorcycleになる」という内容ではない。バイク特有の不安定なPhysical SystemへGame ActionとAnimationを重ねるため、**まずEngine内部とReal WorldのMechanismを理解し、Force / Torqueだけで挙動を作るRuleを置き、その上でGame Designに必要な嘘を加える**Decision Trailを扱う。

講演は課題を3つへ分ける（slide 11）。

1. 物理の破綻をどう安定させるか。
2. 様々なActionをどう物理で実装するか。
3. 物理にAnimationをどう自然に組み込むか。

---

## Step 1 — Engine実装を「本物のバイク」と比較する

Chaos Vehicleの処理を調べると、実車のMechanismをそのまま完全再現しているわけではなく、簡易化された部分もある。講演例ではCamber Thrustを実装せず、摩擦力中心の簡易実装である点を確認する（slide 18）。

ここで重要なのは「Engineが間違っている」と判断することではない。**Engineが何を近似し、どのParameterへ挙動を寄せているかを理解してから調整する**。

## Step 2 — Parameterを一つずつ大きく振る

Curveが安定しないCaseでは、得たMechanism知識から関係しそうなParameterを絞り、一つずつ大きく変更して特性を掴む。他Parameterは固定し、安定点を探す（slide 21）。

Random Tuningではなく、

`Mechanism理解 → Candidate Parameter限定 → Single-variable test → Stable range`

という実験手順を採る。

---

## Physics Rule — Transform / Velocityを直接上書きしない

講演で明示されるRuleは、**座標や速度の直接上書きを避け、Force / Torqueの加算で統一する**こと（slide 30）。

Direct overwriteは、

- Wall climbing
- 空中に浮く
- 急激な変化で機械的に見える

等、不自然な挙動の原因になる。

Physics Engineへ外部から結果を押し込むのではなく、Physics Systemが次Stateを計算できるInputへ変換する。これはMotorcycle以外のPhysics Gameplayにも使える設計原則である。

## Action — Realistic ParameterだけではGameとして使えなかった

Driftを実車に近いParameter（Accelerator / Steering / Weight Shift等）の調整だけで作ろうとすると、微調整が難しく安定しない（slide 41）。

そこで「Realismを再現する」より、Game内でDriftをする目的、例えば**急Curveを気持ちよく曲がる**というPlayer Goalから必要挙動を再設計する。

Accelerator Turn等でもFriction、Rotation Force、Center of Mass等を組み合わせる（slide 48）。重要なのはActionのResultをTransform Snapで作らず、Physics Inputへ分解すること。

## RealismとGame Feelの境界

この講演から読み取れる設計順序は次の通り。

1. Real VehicleのMechanismを理解する。
2. Chaos Vehicleが何を実装 / 省略しているか確認する。
3. Base Physicsを安定させる。
4. Direct overwrite禁止Ruleを置く。
5. Game Actionの目的から追加Force / Torqueを設計する。
6. AnimationをPhysics結果と矛盾しない形で重ねる。

「Realisticであること」と「操作しやすいこと」を同じParameter調整で同時に解こうとしない点が重要である。

## 情報境界

本文は講演SlideとEvidence Workspaceで確認できるPhysics Rule / Tuning Flowを再構成した。Chaos Vehicle内部の数式、各Actionの全Parameter値、Animation連携の詳細Code等、Evidenceにない情報は追加していない。
