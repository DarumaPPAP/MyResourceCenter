# Scene Look Development

> Scene LookDevを「綺麗なAssetとLightを置く作業」から、Visual Intent、Reference、Camera、Lighting、Material response、Atmosphere、Post、Performanceを反復して収束させる検証工程へ変える。

- Knowledge ID: `visual.scene_look_development`
- Evidence maturity: **Medium**
- Context: Human visual review required / Process synthesis
- Primary resources: `RES-20260714-002`, `RES-20260714-005`, `RES-20260714-015`, `RES-20260724-019`, `RES-20260726-001`

---
> Source boundary: Driveには個別作品のLighting・Character表現・ライブ演出・画像比較資料はあるが、包括的なScene LookDev標準はまだ少ない。本ページはそれらから再利用可能な制作・検証Loopを抽出した初期版である。

## What LookDev must decide

### Visual intent

主役、感情、時間帯、Genre、現実度、色、情報密度、動きの印象。

### Camera intent

画角、距離、Perspective、視線誘導、前景／中景／背景の関係。

### Lighting intent

Key、Fill、Rim、Environment、Reflection、Fog、Emissionの役割。

### Material intent

肌、髪、布、金属、床、空気のResponseと距離別の読みやすさ。

### Temporal intent

静止画だけでなく、Camera・Character・VFXが動いた時のちらつき、残像、階調。

### Platform intent

Target解像度、GPU／CPU／Memory、Light／Reflection／Transparent予算。

## LookDev loop

1. **1. Brief**感情、主役、禁止、Platformを1枚に固定。
2. **2. Reference**画像を光、色、構図、材質、空気へ分解。
3. **3. Neutral blockout**Postを抑え、Camera・形状・基準Lightingを作る。
4. **4. Material response**主要材質をNeutral環境と本番環境で確認。
5. **5. Layered lighting**Environment→Key→Character→Accent→Reflection。
6. **6. Atmosphere / Post**Fog、Bloom、Color Gradingを目的別に追加。
7. **7. Motion review**TAA、VFX、Camera、Animationの時間品質を確認。
8. **8. Evidence**固定Capture、差分、性能、Human verdictを保存。

## Minimum visual brief

```
visual_intent:
genre:
emotional_target:
primary_subject:
visual_hierarchy:
lighting_mood:
color_relationship:
material_priorities:
camera_language:
temporal_risks:
target_platform:
performance_budget:
prohibited_shortcuts:
reference_ids: []
human_approval_required: true
```

Referenceは「この画像のようにする」だけで終わらせず、再現対象を明確にする。例: 顔の明暗比、床反射の幅、FogのDepth分離、EmissionとBloomの形、背景の色温度。

## Source-derived patterns

- 学園アイドルマスター関連資料では、Character Lighting、Ramp／CubeMap、Decal、Reflection、Monitor連動Lightなどを分業し、ライブの臨場感を複数要素の協調で作る。
- 高品質な見た目はLightingだけでなく、Materialデータ設計、Animation、Camera、Reflection、Temporal AA、Upscaleまで連鎖する。
- 画像比較Toolの事例は、変更前後画像、PSNR、色差分を動画化し、制作上の回帰確認を高速化する。LookDevでは数値だけでなくHuman Reviewを併用する。
- 旧Unity Lighting資料は概念Matrixとして有用だが、API・GI方式・Pipeline名はUnity 6で再確認する。

## Review gates

| Gate | 質問 | Evidence |
| --- | --- | --- |
| Composition | 最初の1秒で主役が分かるか。 | Thumbnail、Grayscale、Silhouette。 |
| Lighting | 光源の役割と方向が読めるか。 | Lighting-only、Shadow、Light overlap。 |
| Material | 材質差がLightの強さだけに依存していないか。 | Roughness／Normal／Specular Debug。 |
| Color | 主役と背景のHue／Value／Saturation関係が意図通りか。 | Histogram、False Color、Grayscale。 |
| Atmosphere | Fog／Bloomが奥行きと焦点を支えているか。 | Post ON/OFF、Depth Slice。 |
| Temporal | 髪、細線、反射、発光、VFXが動いても安定するか。 | 固定Path動画、TAA Debug。 |
| Performance | 見た目の寄与がコストに見合うか。 | 機能別ON/OFF Capture。 |
| Human approval | 意図と作品性を満たしたか。 | Adopt／Reject／Reviseと理由。 |

## Failure signatures

### 全部高品質なのに印象が弱い

主役とVisual hierarchyが未定義。全要素が同じ強さで競合している。

### Postを切ると破綻

Lighting／Materialで作るべき階調をBloom、LUT、Exposureだけで補っている。

### Referenceに似ない

Assetの形より、Camera distance、FOV、Light direction、Value structureの差を先に確認。

### 静止画は良いが動画で安っぽい

Temporal aliasing、Animation、Camera easing、Reflection更新、VFX Timingを確認。

### 最適化すると魅力が消える

機能単位ではなく、Visual contributionを測定してQuality Profileへ落とす。

## Primary sources

### RES-20260714-002 / 004 / 005

ライブ・Characterの魅力をLighting、Material、Reflection、制作データで構築する事例。

### RES-20260714-015

画像差分、PSNR、動画化によるVisual regression運用。

### RES-20260724-019

Unity LightingをEnvironment／GI／Probe／Postへ分解する概念Matrix。

### RES-20260726-001

Camera、Lighting、Reflection、Temporal、Upscale、UIまで含むライブSceneの統合Pipeline。
