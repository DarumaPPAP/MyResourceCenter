# アートとゲームデザインをつなぐVFX設計 — Endless Ragnarokにおける表現と可読性

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_raw_pdf_visual_review_125_pages
coverage_status: complete
language: ja
source_id: 11Ujh25yFFp_yk6-Z6qwYhiGonlq696fz
document_id: DOC-EC2B2C7B6514
original: アートとゲームデザインを繋ぐVFX設計.pdf
level: visual design / game design
engine: GRANBLUE FANTASY: Relink - Endless Ragnarok
-->

## この資料で分かること

- VFXを「派手な演出」ではなく、Playerが見る・判断する・入力するための**補助情報**として設計する考え方。
- 感覚語だけのReviewを避け、Hard / Soft Edge、Anchor、明度配分といった操作可能な軸へ分解する方法。
- Anchorを位置・方向・タイミングの3要素として設計し、攻撃範囲や進行方向、発生Timingを一瞬で読ませる方法。
- Effect単体では成立していてもFinal Screenでは破綻するため、表示時間・画面の圧・空間密度で画面全体を整理する方法。
- 多人数Battleで、危険情報・自分の攻撃・他PlayerのVFXを同じ優先度で表示しない理由。

## 情報境界

原本は約123MB・125ページの画像主体PDFでText Layerが実用にならないため、全125ページをRenderしてVisual Reviewした。本NoteはEndless RagnarokのVFX制作事例をSource Factとして整理する。Hard / Soft Edge、Anchor、明度配分、表示時間、画面の圧、空間密度はこの講演で提示された設計・整理軸であり、他Titleへそのまま適用できる万能Ruleとして扱わない。

## 1. VFXを「補助情報」として定義する

![VFX Support Information](./images/relink_vfx__support_information_ja.svg)

本講演の起点は、VFXを見栄えの追加要素ではなく、PlayerがGameplayを成立させるための情報として扱うことにある。

Playerは画面から「何が起こったか」「範囲はどこまでか」「性質は何か」「どれくらい続くか」「いつ発生するか」を読み、判断し、入力する。VFXはこのLoopを支える。

```text
見る
  ↓
状況を理解する
  ↓
判断する
  ↓
入力する
```

Effectが美しくても、必要な情報が読めなければGameplay上の責務を果たしていない。一方、情報記号を強くしすぎれば世界観から浮く。したがって目標は「情報として成立すること」と「世界の中で自然に見えること」を同時に守ることである。

## 2. 感覚語だけのReviewは修正点を曖昧にする

「派手すぎる」「地味」「見づらい」「もっと格好良く」といった感覚語だけでVFXをReviewすると、何を直すべきかが人によって変わる。

Sourceでは、VFXを情報として整理することで、Reviewを「どの情報を、どの強度で、どこに、いつ見せるか」という設計問題へ変える。これは品質を数値だけで決めるという話ではなく、修正対象を共有可能な言葉へ落とすための手段である。

![Art and Readability](./images/relink_vfx__art_readability_ja.svg)

ArtとReadabilityのどちらか一方を最大化するのではなく、GameplayとVisualの両方が成立する地点を探す。

## 3. VFX設計を3つの操作軸へ分解する

SourceでVFX単体の設計軸として整理されるのが、**Hard / Soft Edge、Anchor、明度配分**である。

![VFX Design Axes](./images/relink_vfx__design_axes_ja.svg)

### Hard / Soft Edge

Hard Edgeは視線を止めやすく、情報の芯として強い。Soft Edgeは周囲へ馴染みやすく、背景・余韻・空気感へ回しやすい。

すべてをHardにすると画面中が主役になり、すべてをSoftにすると何を見るべきか分からない。Sourceでは「読む場所を立て、周辺を世界観へ馴染ませる」という関係として扱う。

### Anchor

Anchorは抽象的なEffectをPlayerが解釈するための手掛かりである。Sourceでは位置・方向・タイミングへ分解される。

### 明度配分

画面内のすべてが同じ明るさだと視線が散る。読ませたい箇所へ明度を集め、起点・主役・余韻の関係を作ることでVFX内の読む順番を作る。

## 4. Anchor — 位置・方向・タイミングを読ませる

![Anchor Design](./images/relink_vfx__anchor_position_direction_timing_ja.svg)

### 位置

曖昧な立体表現だけでは範囲や奥行きを誤読しやすい。地面との接点、Point Light的な手掛かり、透視変形するPartなどを足し、ゲーム空間上の位置を推測できるようにする。

### 方向

移動方向に伸びるPartや指向性のある形状を追加し、「どちらへ進む攻撃か」を瞬間的に読ませる。形が派手でも方向が分からない場合、Playerは避ける判断へ接続できない。

### タイミング

予兆と発生の関係が読みづらい場合、発生Timingを示す変化を持たせる。Sourceでは「位置・方向・タイミング」が揃うほど、現象の意味をPlayer側で補完する負担が減るという設計になっている。

## 5. 明度配分 — VFXの中にも主従関係を作る

Sourceの例では、全Partが同じ強さだと視線が散り、どこを読むべきか分からなくなる。読ませたい場所へ明度を集め、その他を下げることで主従関係を作る。

ここでの目的は単純な減光ではない。

- 起点を読む。
- 攻撃の主役を読む。
- 余韻を背景へ逃がす。
- Playerの視線を次の判断へ戻す。

明度はArt Directionだけではなく、情報の入口を作るための設計Parameterとして使われる。

## 6. Effect単体の完成度とFinal Screenの完成度は別物

4人Battleでは、自分のVFXだけでなく他Player、敵、危険範囲、UI、Background、Camera演出が同時に画面へ入る。Effect単体のPreviewで成立していても、実戦では情報が重なって破綻する。

Sourceはこの問題を、**表示時間・画面の圧・空間密度**の3方向から整理する。

![Screen Density Control](./images/relink_vfx__three_axis_density_ja.svg)

## 7. 表示時間 — 余韻が重なると次の情報を隠す

攻撃VFXの寿命が長いと、単発では美しくても連撃・複数攻撃時に余韻が積み重なる。Sourceでは攻撃Patternを確認し、単発・連続・複数が重なった時に画面がどうなるかを見て寿命を再調整する。

重要なのは「VFXの見栄えを保つ最大寿命」ではなく、**次の判断に必要な画面をいつ返すか**である。

## 8. 画面の圧 — 強い光を距離とReview工程で制御する

Cameraが近づいた時、Effectが画面を占有した時、強い明度が大面積へ広がった時は眩しさが急増する。Sourceでは距離に連動する明度Clampを導入した例や、複数段階で眩しさを確認するReview体制が示される。

これは「派手さを削る」だけではない。必要な強度を残したまま、Camera条件で破綻する領域を抑える。

## 9. 空間密度 — 優先度の低いVFXを間引く

SourceではFinal Screenの優先順位を、危険範囲・Skill効果範囲、自分の攻撃、他PlayerのVFXのように分ける。

すべてを残すと画面全体が一気に混雑するため、優先度が低いVFXは間引く。Effect表示量Optionも用意され、「普通 / やや少ない / 少ない」といった段階で表示量を変える。

この設計で重要なのは、単純なParticle削減ではなく**Gameplay上必要な情報を残して低優先度のVisualを落とす**ことである。

## 10. ArtとGame Designの共通言語として使う

Sourceのまとめは「VFXを情報として捉えて設計する」に集約される。

- Hard / Soft Edgeで視線を止める場所を決める。
- Anchorで位置・方向・タイミングを伝える。
- 明度配分で読む順番を作る。
- 表示時間で次の情報へ画面を返す。
- 画面の圧をCamera条件まで含めて制御する。
- 空間密度ではGameplay優先度に応じて間引く。

これらはVFX Artistだけの作業規則ではない。Designer / Director / Programmerと「何をPlayerへ伝えるVFXなのか」を共有するためのReview Languageになる。VFXを整理できれば、TeamはVisualの修正理由を「好み」ではなく「Gameplay上の情報責務」として議論できる。
