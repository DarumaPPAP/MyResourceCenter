<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, UI, UITA, InteractionDesign, Animation, Tooling, AIWorkflow
level: production / UI implementation
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# UIの実装に強くなる！ゲームでUIを動かすための知識と考え方

## この資料で分かること

この講演はUI実装を「Designerが苦手なProgramming部分」として切り離さず、**Visualを言葉・Hierarchy・数値・Interactionへ変換する能力**として捉える。UI Productionは設計→Visual Design→Implementationの3工程で完成し、特にImplementationではComputer Science的な構造理解まで必要になる（pp.8-10）。

後半ではこの考えをAI Workflowへ延長し、Deterministicに解ける処理はProgram、目視判断のようにLogic化しにくい箇所だけAIへ任せるBoundaryを示す（p.76）。

---

## UIは「右脳」と「左脳」の仕事を往復する

Visual DesignはColor / Shape / Layoutで美しさと分かりやすさを作る。一方、設計・実装は情報を構造化し、どう動かすかを組み立てる（p.10）。Game UIではさらにComputer Science知識も必要になる。

つまりUI Implementerは完成ImageをそのままCodeへ写すのではなく、

- 何がContainerか
- 何がStateか
- 何が可変値か
- どのInputで何が変化するか

へ分解する必要がある。

## Previewだけ見ない — Hierarchy / Inspector / 数字を読む

EditorにはHierarchy、Inspector、Previewがあるが、苦手な人ほどPreviewばかりを見る傾向があるという指摘がある（p.29）。

Implementationでは似た名前が並ぶHierarchyからPurposeを読み、Position / Size / Parameterを数値として扱う必要がある。大量の文字や数字から目を背けないことが、VisualをSystemへ変換する入口になる。

---

## Animation — 「イメージできる」と「数値化できる」は別Skill

Ball Bounceのような単純なAnimationでも、TrajectoryがParabolaにならない、Floor反射角が違う等、頭の中のMotionを正しい数値へ落とすのは難しい（p.41）。

研修では実写Motionを再現する等、Observation→Numeric Representationの練習を行う。

さらに「上がる / 落ちる / 振る / 来る / 行く / 跳ねる / ぶつける」といったMetaphorからMotionを探し、与えたい印象と自然なAnimationを組み合わせる（p.56）。

重要なのはTween Curveの暗記ではなく、**Requirementを言語化し、Motion Metaphorへ変換し、Parameterへ落とす**能力である。

## UITA — DesignとEngineeringの間ではなく両方を持つ

UI Technical Artistに必要なSkillとして、Design素養、Implementation知識、Interaction、Tool Programming、Problem Finding / Solving、Designer / Engineer間Communicationが挙げられる（p.63）。

これらはバラバラな専門ではなく、「絵を言葉と数字に変える」Switchから地続きであると説明される。

---

## AI Workflow — Deterministic処理とInferenceを混ぜない

資料はAI活用を将来の話ではなく、既にWorkflowを組める段階として扱う（p.70）。最初のTargetは「誰がやっても差が出ないのに時間がかかっていた作業」のEfficiency改善。

ただしAIへ全部を任せることは推奨していない。

> **期待するものが出るまで無限Retryする運任せはWorkflowではない。**

p.76では明確に、

- 計算で決定できるDeterministic処理 → Program
- 正解はあるがLogic化しにくく、人が目で判断していた箇所 → AI Inference
- Flow設計 / Final Check / Continuous Improvement → Skilled Human

という分担を示す。

これはUIに限らずAI Toolingの重要なBoundaryである。

### UI実装を強くする学習順序

1. VisualをHierarchyへ分解する。
2. Inspector / Numeric Parameterを読む。
3. Motionを言語 / Metaphorへ変える。
4. AnimationをParameterで再現する。
5. 繰り返し作業をTool化する。
6. Deterministic処理とAI推論のBoundaryを設計する。

## 情報境界

本NoteはUI Implementation / UITA / AI Workflowの講演内容を再構成した。特定UI FrameworkのBest PracticeやUnity UI Toolkit / UGUIの実装詳細を一般知識から追加していない。
