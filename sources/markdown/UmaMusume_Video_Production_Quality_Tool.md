# ウマ娘 プリティーダービーにおける映像制作のさらなる高品質化 — 豊富な素材出力と制作Flow改善Tool

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Unity, VideoProduction, UnityRecorder, AfterEffects, Compositing, EditorTool, Depth, Normal, Mask, OpenEXR
level: production / tooling
engine: Unity / Unity Recorder / After Effects
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料51ページを全ページ画像で確認し、Workflow → 課題 → 解決方針 → Tool機能 → Compositing素材 → 制作事例の順序を保持した詳細版です。PDFのtext layerがほぼ空のため、原資料のPage Imageを正本として読み取っています。

> **図版方針**: 主要構造は日本語SVGへ再構成していますが、映像比較そのものが意味を持つ箇所は原資料のVisual内容を文章で説明し、確認できない情報は追加していません。

- **原資料**: `ウマ娘 プリティーダービーにおける映像制作のさらなる高品質化へ.pdf`
- **登壇**: 株式会社Cygames クライアントサイド エンジニア / 嘉寺 尚也
- **ページ数**: 51
- **主題**: UnityでGame Sceneを作り、素材を撮影してAfter EffectsでCompositingする映像制作Flowを、専用Editor Toolで高品質化・高速化・安定化する

## この資料で分かること

- Game内の最終描画結果だけを撮影する方式では、映像Compositingで何が足りなくなるか。
- Unity RecorderをTakeごとに手動SetupするWorkflowがIteration Costをどう増やすか。
- Realtime Simulationの開始状態がCapture結果を変える問題を、Pre-Simulationでどう安定させるか。
- Character / Background / Prop / Effectの表示をCategory単位・Object単位で切り替える設計。
- `Depth`, `Normal`, `Outline`, `Mask`, `Shade`, `Shadow`などを**Compositing Materialとして別出力**し、After Effects側でGameでは難しい表現を作る方法。
- Depthの`Zmax`やMask Colorを制作側が調整可能にする意味。
- PNG / OpenEXR、File name tag、連番出力など、映像制作向けOutput UXの具体例。

---

# 1. Sessionの対象 — Game Runtime Renderingではなく映像制作

ウマ娘ではGame本編以外にも様々な映像が制作される。

例:

- TV放映されるCM映像
- Game外Contentで使用する映像
- Promotion用途の映像

講演の対象は、Game RuntimeのRendering Qualityそのものではなく、**Game Asset / Sceneを使って映像素材を作る制作Pipeline**。

---

# 2. 一般的な映像制作Workflow

資料で示される一般的なFlow:

```text
Scene制作
  ↓
素材の撮影（画像化）
  ↓
Compositing
  ↓
映像出力
```

ウマ娘では大きく:

- Scene制作・素材撮影 → Unity
- Compositing → After Effects

という分担。

![Workflow](./images/umamusume_video__workflow_ja.svg)

*図: 映像素材Workflow — **原資料の技術内容を基に日本語で再構成***

---

# 3. ウマ娘での従来Flow

Scene内のGame Visualを一枚の完成画像として撮るだけではなく、後段Compositing用に複数素材を扱う。

しかし従来Flowでは「素材撮影」のStageに大きな制約があった。

資料では課題を2軸で整理している。

## Quality面

**Compositing素材の少なさによる映像表現の限界**。

## Iteration面

- 撮影SetupのCostが高い
- Capture結果が安定しない

つまり課題は:

```text
Compositing素材が少ない
Setupが面倒
Resultが再現しない
```

の3本。

---

# 4. Quality課題 — Final imageしか撮れない

従来はGame上で作れる表現、つまり:

- Post Process適用済み
- Lighting適用済み
- Material shading適用済み

の**最終描画結果**しか撮影しづらかった。

映像制作ではAfter Effectsでさらに加工したいが、Final imageしかないと:

- Depthで範囲を切る
- CharacterだけMaskする
- Normalを使って疑似的なLightingを追加する
- Shadowだけ調整する

といった後工程の自由度が低い。

そこで方針は:

> Final imageだけでなく、Compositing専用の中間素材を大量に出す

へ変わる。

---

# 5. Iteration課題1 — Unity Recorder Setupが重い

撮影するたびにUnity Recorderへ必要な設定を行う必要があり、同じ作業を繰り返す。

資料では:

- Unity Recorderで撮影するまでに必要Stepが多い
- 撮影するたびに同じことをする必要がある

と整理。

映像制作はTake数が多いため、1回のSetupが数十秒でも総Costは大きくなる。

---

# 6. Iteration課題2 — Realtime要素で結果が揺れる

揺れものやEffect等がRealtime Simulationされていると、SceneのどのFrameから撮影を始めたかによって状態が変わる。

同じFrame範囲を撮っても、開始前のSimulation状態が違えば:

- Hair / Cloth
- Particle
- Effect
- その他時間依存処理

の結果が変わる。

映像素材ではTake間の差がCompositing作業を壊すため、**同じInputから同じCapture結果が出ること**が重要。

---

# 7. 3つの解決方針

資料の解決方針は非常に明快。

| 課題 | 方針 |
|---|---|
| Compositing素材が少ない | **素材を増やす** |
| Setupが大変 | **1つのEditorWindowへ集約** |
| Resultが安定しない | **撮影前にSimulation状態を揃える** |

この3本を1つのToolへまとめる。

---

# 8. 解決1 — Compositing素材を大幅に増やす

![Material outputs](./images/umamusume_video__material_outputs_ja.svg)

*図: Compositing Material Output — **原資料の技術内容を基に日本語で再構成***

Final描画結果だけでなく、専用素材を撮影可能にする。

原資料で示される主な出力例:

- 描画結果
- Depth
- Normal
- Outline
- Mask
- Shade（陰）
- Shadow（影）

これらはGame RuntimeでPlayerへ見せる画像ではなく、**映像EditorがAfter Effectsで再構成するためのData**。

## なぜ分離素材が必要か

GameではPerformance・Pipeline・Lighting条件により難しい処理でも、Offline寄りの映像Compositingなら:

- 色調整
- Mask処理
- Depth-based effect
- Lighting-like処理
- Object別補正

を自由に行える。

つまりGame Engineは「完成映像を作る場所」だけでなく、**Compositing用GBufferに近い素材Generator**として使われる。

---

# 9. 解決2 — 1つのEditorWindowへ集約

撮影専用EditorWindowを起動するだけで、必要設定からCaptureまで行えるようにする。

資料では:

- 必要設定から素材撮影まで全て実行可能
- 設定を保存
- Takeごとに同じSetupを繰り返さない

ことが示される。

結果としてSetupが大幅に快適になった。

これは単なるUI統合ではない。

**撮影条件を保存可能なDataとして扱うことで、再現性も上げる**。

---

# 10. 解決3 — Pre-SimulationでResultを安定化

![Stable capture](./images/umamusume_video__stable_capture_ja.svg)

*図: Capture setupと再現性 — **原資料の技術内容を基に日本語で再構成***

どのFrameから撮っても同じResultにするため、Capture開始前にSimulationを行い、撮影開始時点の状態を揃える。

考え方:

```text
Sceneを開く
  ↓
Tool設定をApply
  ↓
Pre-Simulation
  ↓
Capture Start Stateを統一
  ↓
Frame Capture
```

Realtime要素が「Editorをどこまで再生していたか」に依存しないようにする。

映像ToolにおけるDeterminismの重要例。

---

# 11. Toolを使った撮影までのFlow

原資料のTool操作Flowは簡潔。

1. 撮影したいSceneを開く
2. Toolを開いて各種設定を行う
3. 撮影Buttonを押す

裏では複数設定があるが、Artistの操作としてはこの程度に落とす。

**複雑な機能を持つToolほど、利用者のHappy Pathを短くする**というUI設計。

---

# 12. Toolで設定できる3カテゴリ

Tool設定は大きく3群。

## 12.1 Object設定

- 表示On / Off

## 12.2 Compositing素材設定

- どの素材を出力するか
- 素材ごとの詳細Parameter

## 12.3 Output設定

- 出力先
- File名
- Image Format
- その他出力条件

この3分割は、Authoring Toolとして責務が分かりやすい。

---

# 13. Object表示On / Off

Sceneを解析し、描画対象ObjectをCategory分けする。

資料例:

- ウマ娘（Character）
- 背景
- Prop（小物）
- Effect
- etc.

Category単位で表示を切り替えられる。

さらにObject単位でも切り替え可能。

## 使用例

同じSceneから:

- 全部表示
- Propなし
- Propのみ
- 背景のみ
- 一部Objectだけ

を別素材として撮れる。

After EffectsでLayerを組み直す際に非常に強い。

---

# 14. Compositing素材の選択と詳細設定

Tool上で撮影したい素材を選択する。

各素材には個別Parameterがある。

単純に「Depth On / Off」だけではなく、Compositing用途に合わせてRange・Mask・Color等を調整できる。

---

# 15. Depth素材

原資料ではDepth Bufferを画像化した素材を紹介。

主に**奥行き表現**へ利用する。

## 15.1 Zmaxの変更

Depthをそのまま0〜Far ClipへNormalizeすると、必要な被写体領域の差が小さくなる場合がある。

そこで`Zmax`を変更してDepth Rangeを調整できる。

原資料の比較では:

- Zmaxを小さく → 近距離のDepth差が広く表現される
- Zmaxを大きく → より遠距離までRangeに含む

Compositing後のDepth of Field等で、どの距離を強調するか調整できる。

重要なのは、Render Pipeline都合のDepth Rangeではなく、**映像Artistが欲しいRangeへ再Mapできる**こと。

---

# 16. Mask素材

MaskはObjectを特定Colorで塗り分ける素材。

主用途はCompositing時のSelection Mask。

## 16.1 Objectごとの色分け

Category全体のColorを決めた後、Object単位でもColorを変更できる。

## 16.2 Material単位でも設定可能

Object全体ではなくMaterial単位のMask分離も可能。

## 16.3 Outlineを含めるか選べる

OutlineだけにEffectをかけたいCaseに対応するため、MaskへOutlineを含む / 含まないを選べる。

Character Rendering特有のOutlineをCompositing selectionへどう扱うかまで考慮している。

---

# 17. その他の素材

原資料の例では:

## Normal

Surface NormalをColorとして出力。

後段でLighting方向・色を再構成する材料になる。

## Outline

Outline部分を分離。

Outlineだけ色・強度を調整したいCaseに使える。

## Shade（陰）

Character / Object shadingの陰成分を抽出した白黒素材。

## Shadow（影）

落ち影等のShadow成分を分離。

ShadeとShadowを分けることで、Material shadingと投影影を別々に調整可能。

---

# 18. Output設定

Output UXも映像制作向けに作り込まれている。

## 18.1 File nameのTag指定

各Frameを連番Outputするため、File name内のどこへ連番を入れるかTagで指定できる。

大量素材をAfter EffectsへImportする前提では、命名規則がWorkflow品質へ直結する。

## 18.2 Image Format

原資料で明示される対応:

- PNG
- OpenEXR

さらにOpenEXRは**3種類の圧縮形式**をSupport。

映像素材ではHDR / Linear Dataを保持したいCaseがあるため、PNGだけでなくOpenEXRが重要。

---

# 19. Tool実演画面

資料の実演Screenshotでは、Unity Game Viewと専用Rendering Tool Windowを並べて操作している。

Tool側には:

- Preset / Setting選択
- File名
- Path
- Frame Range
- Background Color
- Render Resolution
- Object / Category List
- Image Effect関連設定
- Background表示設定
- Prop表示設定

等、多数の項目が1 Windowへ集約されている。

見た目上は複雑だが、日常Flowは「Sceneを開く → Preset確認 → Capture」の短いPathにしている。

---

# 20. 制作事例1 — Normal素材で複数光源のような表現

資料の映像制作事例①では、Gameでは難しい複数方向・多色Lightingのような表現をCompositingで作っている。

Game Visualに加え:

- Normal（Base）
- Normal（照り返しA）
- Normal（照り返しB）

のような素材を使い、Characterへ複数色の照り返しを追加。

ここではNormal素材が単なるDebug Viewではなく、**After Effects側でLight responseを作るData**として使われる。

---

# 21. 制作事例2 — Shadow素材で落ち影を追加

別事例では、Final Game画面だけでは不足していた落ち影を、Shadow素材を使ってCompositingで追加している。

資料は:

- 落ち影なし
- 落ち影あり

を比較。

Character同士や手・顔周辺の接触感が増す。

Game側で全てのShadow表現を完璧に調整するのではなく、**映像用途だけ必要なVisualをPost工程で足す**。

---

# 22. Toolの本質 — Render FeatureではなくProduction Pipeline

このToolを「Depth / Normalを出すRender Feature」とだけ見ると本質を外す。

解決しているのは:

1. **Quality**: 中間素材不足
2. **Iteration**: Recorder Setup反復
3. **Determinism**: Capture結果の揺れ
4. **Pipeline UX**: After Effectsへ渡しやすいFormat / Naming

の4点。

Render技術・Editor Tool・Production Workflowが一体で設計されている。

---

# 23. 設計上の重要な判断

## 23.1 Game RenderingとVideo Renderingを同一Requirementsにしない

Game RuntimeではPerformance Budgetが厳しい。

映像素材撮影はOffline寄りで、別の価値基準を持つ。

したがって、Gameで使わないDepth / Normal / Mask等を映像Tool専用に用意する価値がある。

## 23.2 Final ColorよりIntermediate DataをAsset化する

映像表現を後から変えたいなら、Final Colorだけでは不足する。

Render Pipelineの中間Dataを制作Assetとして保存する。

## 23.3 Artistが調整できるParameterへする

Depth `Zmax`やMask Color等をCode固定せず、映像Artistが目的に合わせて設定できる。

## 23.4 Deterministic CaptureをSystem要件にする

「たまたま同じ見た目になった」ではなく、同じSettingなら同じCaptureになるようPre-Simulationする。

---

# 24. 実装・設計へ持ち帰るポイント

- Video / Screenshot Toolでは画質だけでなく**Setup CostとDeterminism**を要件化する。
- Unity Recorderを直接触らせるのではなく、Project固有のPreset / EditorWindowでHappy Pathを短くする。
- `Depth`, `Normal`, `Mask`, `Shade`, `Shadow`, `Outline`等をCompositing Assetとして設計する。
- Scene ObjectをCategory化して表示On / Offできると、一つのSceneから複数Layerを自動生成しやすい。
- Depthは固定Rangeではなく、目的に応じた`Zmax`等をArtistへ公開する。
- MaskはObject / Material / Outlineの粒度を考える。
- PNGだけでなくOpenEXR等、後工程のColor / HDR requirementsに合わせる。
- Capture前のSimulation stateを揃え、Take間の差分を無くす。
- File naming / Sequence number / Output pathもProduction Toolの重要Featureとして扱う。

---

# 25. 読むときの注意点

- このToolはGame Runtime向けRendering最適化ではなく、映像制作向けEditor Workflow。
- Normal / Depthを使ったCompositing処理の具体的なAfter Effects Node構成までは原資料で詳細実装されていない。
- Pre-Simulationの内部APIやSimulation時間の決め方も原資料ではCode levelまでは示されない。
- Tool Screenshotから多数Settingが確認できるが、UI名から内部Architectureを推測してはいけない。

---

## Knowledge Notes — 検証チェック

- [ ] Final Color以外に後工程で必要なDataを洗い出したか
- [ ] Capture SetupをPreset化できるか
- [ ] Same Setting → Same Resultを保証できるか
- [ ] Realtime SimulationをCapture前に揃えているか
- [ ] Object / Material / Category単位でLayerを分けられるか
- [ ] Depth RangeをArtistが調整できるか
- [ ] Output formatが後工程のHDR / Color requirementsを満たすか
- [ ] Naming conventionを自動化しているか

### Knowledge化するときに残すべき情報

- **従来課題**: 素材不足 / Setup Cost / Capture非決定性
- **解決**: Multi-pass素材 / Unified EditorWindow / Pre-Simulation
- **主要素材**: Final / Depth / Normal / Outline / Mask / Shade / Shadow
- **Output**: PNG / OpenEXR / 連番Tag
- **制作事例**: Normalから照り返し表現、Shadow素材から落ち影追加
