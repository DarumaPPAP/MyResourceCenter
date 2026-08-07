# ウマ娘 プリティーダービーにおける映像制作のさらなる高品質化 — 素材出力と撮影安定化

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Unity, VideoProduction, UnityRecorder, AfterEffects, Compositing, EditorTool
level: production / tooling
engine: Unity / Unity Recorder / After Effects
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料を日本語で検索・再利用しやすい形へ再構成しています。API、class、function、variable、framework、algorithm等のtechnical identifierは検索性を優先して英語表記を残します。

> **図版方針**: 主要構造は原資料の技術内容を基に日本語SVGとして再構成しています。今回の新規9資料は元スライド画像そのものをGitHubへ複製せず、原本はGoogle Driveで保持します。

> **Source extraction note**: PDFのtext layerがほぼ空だったため、全51ページをpage imageとして確認して再構成しています。図中・本文に原資料で目視確認できない数値は追加していません。


- **原資料**: `ウマ娘 プリティーダービーにおける映像制作のさらなる高品質化へ.pdf`

## この資料で分かること
- Unityでの映像素材撮影とAfter Effects compositingを前提にした制作支援Tool。
- 素材不足、Recorder設定の反復、Simulation起点差による不安定さをまとめて改善する方法。
- Render resultを用途別Passとして出力し、後工程の表現自由度を増やす考え方。

![Workflow](./images/umamusume_video__workflow_ja.svg)
*図: 映像素材Workflow — **原資料の技術内容を基に日本語で再構成***

従来はScene作成→素材撮影→Compositing→Video output。Unity Recorder設定をTakeごとに繰り返し、Game Viewだけでは後工程で調整できる材料が足りず、さらに実時間Simulationにより開始位置で結果が揺れる問題があった。

![Material outputs](./images/umamusume_video__material_outputs_ja.svg)
*図: Compositing Material Output — **原資料の技術内容を基に日本語で再構成***

## Output Material
EditorWindowからObject表示/非表示、出力素材、各素材Settings、Output形式を一括管理。Baseに加えDepth / Normal / Outline / Mask / Shade / Shadow等を用途別に出す。DepthはZ range、MaskはObject/Material単位の色、Outlineを含めるか等を調整できる。これによりAfter Effects側でLightingや選択範囲を再構成しやすくなる。

![Stable capture](./images/umamusume_video__stable_capture_ja.svg)
*図: Capture setupと再現性 — **原資料の技術内容を基に日本語で再構成***

OutputはPNG / OpenEXR等を扱い、File name tagで連番位置を管理。最重要なのはCapture前のPre-Simulationで、撮影開始Frameに依存せず同じ状態から素材を得る。

## 実装・設計へ持ち帰るポイント
- 映像ToolではRender品質と同じくらい**再現性**とTake反復Costが重要。
- Final imageだけでなくDepth/Normal/Mask等の中間情報を制作Assetとして扱う。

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
