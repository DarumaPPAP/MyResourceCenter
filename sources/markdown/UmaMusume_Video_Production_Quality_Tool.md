# ウマ娘 プリティーダービーにおける映像制作のさらなる高品質化 — 素材出力と撮影安定化

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full_raw_pdf_visual_review_51_pages
coverage_status: complete
language: ja
source_id: 17eZIHclD776Re25YT9o7CnpRtSngdgn6
document_id: DOC-AD094CAB6658
-->

## この資料で分かること

- Unityで「最終映像を完成させる」のではなく、After Effectsで自由にCompositingできる**制作素材を安定して出力する**Pipeline。
- BeautyだけでなくDepth / Normal / Outline / Mask / Shade / Shadow等を別MaterialとしてCaptureする理由。
- Unity Recorderを含む複雑な撮影設定を1つのEditorWindowへ集約し、TakeごとのSetup Costと設定漏れを減らすTool設計。
- Realtimeで動くObjectのStateをPre-Simulationで揃え、撮影開始Frameが違ってもTake間の再現性を高める方法。
- Scene内ObjectをCategory / Object単位でVisibility切替し、同一Sceneから複数Compositing Layerを作る運用。

## 情報境界

原PDFはText Layerがほぼ取得できないため、本NoteではGoogle Drive上のRaw PDF 51ページを全ページVisual ReviewしてSource内容を再構成した。図・UI・設定名・Workflowから読み取れる範囲を採用し、画面上で確認できない内部Class構成、Recorder API実装、Shader実装詳細は補完していない。Unity / After Effectsを使う全映像制作の一般解ではなく、『ウマ娘 プリティーダービー』の制作事例として扱う。

## 1. Workflow — Unityで「完成映像」ではなく素材を作る

![Video Production Workflow](./images/umamusume_video__workflow_ja.svg)

*図: UnityでScene / Material Capture、After EffectsでCompositingする既存V2 Figure。*

資料が示す基本Flowは、Unityだけで最終画を確定する方式ではない。

```text
Scene制作
   ↓
Unityで素材撮影 / Image生成
   ↓
複数のCompositing Material
   ↓
After EffectsでCompositing
   ↓
映像Output
```

この分離により、Game Runtimeでは直接得られない調整をPost Processで行える。重要なのは「Unity RecorderでMovieを書き出す」ことより、**後工程が必要とするData Productを何種類、どの条件で、再現可能に出せるか**である。

## 2. 既存Workflowの課題 — Quality / Setup / Reproducibility

資料では映像品質を上げる過程で、少なくとも3種類の課題が整理される。

1. **Compositing Material不足**: 後工程で使える情報が限られると、After Effects側で作れる表現にも上限がある。
2. **撮影Setupが複雑**: Unity Recorder、対象Object、Output等の設定Stepが多く、Takeごとに繰り返す必要がある。
3. **Realtime Stateが不安定**: Capture開始Frameが違うと、Realtime制御されるObjectの状態が変わり、撮り直しで結果が揃わない。

そこでToolは「素材種類を増やす」「Setupを集約・保存する」「Capture前にStateを揃える」という3方向へ拡張される。

この問題設定は映像Toolとして重要である。高品質化をShader品質だけに求めず、**制作Pipelineの再現性と反復Cost**もQualityの一部として扱っている。

## 3. Material Outputs — Render Dataを制作素材へ変える

![Compositing Material Outputs](./images/umamusume_video__material_outputs_ja.svg)

*図: Beauty / Depth / Normal / Outline / Mask / Shade / Shadow等の役割を整理した既存V2 Figure。*

Visual Reviewで確認できる出力には、Beautyに加えて次のようなMaterialがある。

- Depth
- Normal
- Outline
- Mask
- Shade Light / Dark
- Shadow Light / Dark

これらはDebug Viewではなく、After Effectsへ渡す**Compositing Material**として扱われる。同じScene / Takeを異なるData表現で出力し、後工程でLighting、Mask、Depth-based effect、Outline、Shadow等を独立して調整できる。

Depth MaterialではZmax等の調整UIがあり、MaskではObjectごとに異なるColorを割り当てる構成やOutlineを含めるかのOptionが確認できる。Output FormatとしてPNG / OpenEXR等を選択し、File名Tag等も設定できる。

ここでToolが提供する価値は「大量のRender Passを一律に出す」ことではない。**必要Materialを選択し、Materialごとの意味に合わせてParameterを設定し、制作側が扱えるAssetとして出力すること**にある。

## 4. Setup Tool — Recorder / Object / Outputを1 EditorWindowへ集約

![Capture EditorWindow Setup](./images/umamusume_video__editor_window_setup_ja.svg)

*図: 分散していた撮影設定を1 EditorWindowとPresetへ集約するFlowをSource UIから再構成。*

従来の撮影では複数箇所の設定を順番に行う必要があり、Takeごとに同じ準備を繰り返す。そこで撮影に必要な設定を1つのEditorWindowへまとめる。

Window内では少なくとも次のカテゴリが扱われる。

- 撮影対象 / Object表示設定。
- 出力するCompositing Materialと各Materialの詳細設定。
- Output Path / File名 / Format等の出力設定。
- Recorderに関わる撮影設定。

さらに設定を保存・再利用できるため、次回撮影時に同じ条件を再構築しやすい。SourceのFlowでは、目的Sceneを開き、Toolを起動して設定し、撮影Buttonを押すという導線へ短縮される。

これはEditor UIの見栄え改善ではない。**撮影条件を一箇所へ集約し、Presetとして再現可能にすることでHuman setup errorを減らす**Production Toolingである。

## 5. Stable Capture — Capture前にRealtime Stateを揃える

![Stable Capture by Pre-Simulation](./images/umamusume_video__stable_capture_ja.svg)

*図: Capture直前のPre-SimulationでRealtime Stateを揃える既存V2 Figure。*

Realtimeで制御されるEffectやAnimation等は、Sceneを開いてから何Frame進んだかで状態が変わり得る。そのままRecorderを開始すると、同じTimeline位置でもTakeごとに見た目が一致しない。

ToolはCapture前にPre-Simulationを行い、Realtime要素を所定Stateまで進めてから本Captureへ入る。狙いはSimulationを物理的に完全Deterministicにすることではなく、**撮影開始条件を揃えてTake間差を減らすこと**である。

```text
Scene / Timeline setup
        ↓
Pre-Simulation
        ↓
Realtime stateを揃える
        ↓
Capture start
        ↓
同条件のTakeを再取得しやすい
```

映像制作では「一度綺麗に撮れる」だけでなく、修正後に同じShotを撮り直せることが重要である。Stable Captureはこの再撮影Costへ直接効く。

## 6. Object Visibility — 1 Sceneから複数Layerを作る

![Object Visibility Layer Generation](./images/umamusume_video__object_visibility_layers_ja.svg)

*図: Scene解析 → Category / Object Visibility → Layer別CaptureのFlowをSource UIから再構成。*

ToolはScene内Objectを解析し、Character、Background、Props、Effect等のCategoryへ整理してVisibilityを切り替えられる。さらにCategory単位だけでなくObject単位のON / OFFも可能なUIが確認できる。

これにより、同一Sceneを複製して撮影用Variantを大量に作るのではなく、Visibility設定を変えて複数Layerを取得できる。

```text
1 Scene
 ├─ Character only
 ├─ Background only
 ├─ Effect only
 └─ selected objects / categories
        ↓
After Effectsで再合成
```

Mask MaterialのObject別Color割当と組み合わせると、後工程で特定Objectだけを選択して調整する余地も増える。Scene DataとCompositing Layerを1対1に固定せず、**Capture Toolが制作向けViewを生成する**構成である。

## 7. Materialごとの設定を残す

素材を増やすだけでは、後工程が使いやすいDataにならない。Source UIではMaterialごとのParameter調整が用意されている。

例として確認できるものは次の通り。

- DepthのRange / Zmax調整。
- MaskのObject Color割当。
- MaskへOutlineを含めるかの選択。
- Output File名へTagを付ける設定。
- PNG / OpenEXR等のOutput Format選択。

つまり「全Materialを同じ解像度・同じFormatで固定出力する」だけのBatch Captureではなく、**素材の意味に応じたAuthoring UI**として設計されている。

## 8. Production例 — Post側へDataを渡すことで表現を増やす

資料後半では、NormalやShadow等の素材を使ったBefore / Afterの制作例が示される。

- Normal Materialを使い、Game内Lightingだけでは作りづらいLighting表現をCompositingで追加する。
- Shadow Materialを別出力し、Cast Shadowの見せ方をAfter Effects側で調整する。
- Mask / Object Visibilityを使い、特定要素だけへPost処理を適用する。

ここでの設計思想は、Game Rendererを映像専用Rendererへ全面改造することではない。**Game側が持つRendering Dataを制作素材として露出し、After Effects側の得意なCompositingへ渡す**ことで品質上限を引き上げる。

## 9. Tool Architectureとして見ると何が重要か

| Problem | Tool側のResponse | 制作上の効果 |
|---|---|---|
| Material不足 | Depth / Normal / Mask / Shade / Shadow等を出力 | Postで調整可能な情報を増やす |
| Setup手順が多い | 1 EditorWindow + Preset | 条件再構築と操作漏れを減らす |
| Takeが揃わない | Pre-Simulation | 再撮影時のState差を減らす |
| Layer分けが面倒 | Category / Object Visibility | 1 Sceneから複数素材を作る |
| Materialごとに要件が違う | 個別Parameter / Format設定 | 後工程で扱いやすいAssetへする |

Quality Toolの中心はRendering Algorithmではなく、**制作工程をRepeatableにするData / State / UIの設計**にある。

## 10. 主要ポイント

- Unityの最終画をそのままMovieにするのではなく、After Effects用のMaterial OutputをProduction Artifactとして設計する。
- Depth / Normal / Outline / Mask / Shade / Shadow等を増やすことで、Post側で独立調整できる範囲を広げる。
- Recorder設定を含む撮影条件を1 EditorWindowへ集約し、Preset化してTake間のSetup差を減らす。
- Realtime ObjectはCapture前のPre-SimulationでStateを揃え、撮り直しの再現性を高める。
- Category / Object VisibilityをCapture Toolへ統合し、1 Sceneから複数Layerを生成する。
- MaterialごとのParameter / Formatを設定できるようにし、単なるDebug Passではなく制作素材として出力する。
- 高品質化は画作りだけでなく、同じ条件で繰り返し撮影できるWorkflow品質まで含めて考える。
