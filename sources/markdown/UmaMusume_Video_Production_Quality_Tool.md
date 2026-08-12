<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Unity, VideoProduction, UnityRecorder, AfterEffects, Compositing, EditorTool, OpenEXR
level: production / tooling
engine: Unity / Unity Recorder / After Effects
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# ウマ娘 — Game SceneをCompositing素材Generatorへ変える映像制作Tool

## この資料で分かること

- Final imageしかCaptureできないとAfter Effects側の表現自由度が低い理由。
- Depth / Normal / Outline / Mask / Shade / Shadow等をCompositing Materialとして別出力する設計。
- Unity Recorderの反復Setupを1 EditorWindowへ集約し、撮影条件をDataとして保存する考え方。
- Realtime Simulationの開始状態でTake結果が揺れる問題をPre-Simulationで安定化する方法。
- Character / Background / Prop / EffectをCategory/Object単位で出し分け、Post ProductionのLayer再構成を支えるWorkflow。

## Workflow — Unityで「完成映像」ではなく素材を作る

Scene制作と素材CaptureをUnity、CompositingをAfter Effectsが担当する。

![Video production workflow](./images/umamusume_video__workflow_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Game Runtimeの最終画面だけではDepth-based effect、Object別補正、Lighting-like加工等ができない。そこでUnityを**Compositing用Intermediateを出すRenderer**として使う。

## Material Outputs — Render Pipeline Dataを制作素材へ変換する

![Material outputs](./images/umamusume_video__material_outputs_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

主な出力例:

- Final render
- Depth
- Normal
- Outline
- Mask
- Shade
- Shadow

Depthは`Zmax`を映像Artistが変更でき、必要距離へRangeをRemapする。MaskはCategory/Object/Material単位でColorを変え、Outlineを含めるかも選べる。

Game用GBufferをそのままExportするのではなく、**Post Productionで扱いやすい意味へ再Encodeする**。

## Setupを1 EditorWindowへ集約する

毎Take Unity Recorderを手作業SetupするCostを減らし、Object visibility、Material output、File format/path/name等を1 Windowへ集約。設定を保存できるようにすることでUXだけでなくReproducibilityも上げる。

PNG / OpenEXR、File name tag、連番等、映像Pipeline側で必要なOutput contractをToolへ持たせる。

## Stable Capture — Realtime stateを揃える

Hair / Cloth / Particle等はCapture開始前にEditorをどう再生していたかで状態が変わる。同じFrame範囲でもTakeごとに結果が違えばCompositingが壊れる。

![Stable capture](./images/umamusume_video__stable_capture_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Capture前にPre-Simulationし、Start Stateを統一する。

`Apply Settings → Pre-Simulation → Stable Start State → Capture`

映像ToolではAverage FPSより**Deterministic output**が品質要件になる。

## Object Visibility — 1 Sceneから複数Layerを作る

Character / Background / Prop / Effect等へScene Objectを分類し、Category単位・Object単位でVisibilityを切り替える。同じSceneから背景のみ、Propのみ、特定Characterのみ等をCaptureし、After Effects側で再合成できる。

## 情報境界

- 原本51ページPDFはText Layerがほぼ空だったためRaw PDFを取得し、全ページ画像を範囲別にRenderしてVisual Sourceとして再確認した。
- Visual comparison自体が意味を持つ箇所はSource Imageを基準とし、読めない細部を推測で補っていない。
- 既存3図はWorkflow / Material Outputs / Stable CaptureというCritical Clusterとして継続採用した。
