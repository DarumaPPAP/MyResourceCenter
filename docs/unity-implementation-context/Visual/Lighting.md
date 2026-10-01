# Lighting

> LightingをLight数やIntensityの調整ではなく、Environment、直接光、間接光、反射、Character専用光、Decal／Emission、Post Processの役割分担として設計する。

- Knowledge ID: `visual.lighting`
- Evidence maturity: **High**
- Context: Visual + Rendering contract / Mobile case studies
- Primary resources: `RES-20260714-002`, `RES-20260714-004`, `RES-20260714-005`, `RES-20260724-019`, `RES-20260726-001`

---
## Source-derived facts

- Driveのライティング戦略資料は、環境、光源種類、Realtime／Baked／Mixed、GI、Light Probe、Reflection Probe、Shadow、Post Process、Color Spaceを一つの設計Matrixとして扱っている。ただしUnity 2018–2019中心のためUnity 6 APIへ直訳しない。
- 学園アイドルマスター関連資料では、背景Deferred LightingとCharacter Forwardを分離し、Scene内多数Lightを画面内・Pixel重複数で制御する。
- Monitor用HDR TextureからEmission MeshとDecal Lightを連動させ、ライブ演出の内容とScene Lightingを同期する事例がある。
- ReflectionはPlanar、SSR、Reflection Probeを用途と可視範囲で合成し、単一方式へ依存しない。

## Lighting layers

| Layer | 役割 | 設計質問 |
| --- | --- | --- |
| Environment | Sky、Ambient、Exposure、Fog、Color Spaceの土台。 | Sceneの基準輝度と色温度は何か。 |
| Primary light | 時間帯、形状、主要Shadow、視線誘導。 | 何を読ませるための光か。 |
| Character light | 顔、髪、衣装、Silhouette、肌の読みやすさ。 | 背景Lightingと独立制御する必要があるか。 |
| Indirect / Probe | 接地感、空間色、屋内外遷移。 | Lightmap、Light Probe、APV、Dynamic GIのどれを正本にするか。 |
| Reflection | 床、鏡、金属、濡れ、舞台の奥行き。 | Planar、SSR、ProbeのCoverageをどう分けるか。 |
| Local accent | Decal Light、Rim、Monitor連動、Emission。 | 演出情報とLightingをどう同期するか。 |
| Post | Bloom、Tonemap、Color Grading、Diffusion。 | Lightで作るべき差とPostで作る差を混同していないか。 |

## Mobile / constrained platform design

### Light budget

Scene内総数ではなく、画面内数、同一Pixel重複、Shadow付き数、Culling／Buffer更新を予算化する。

### Hybrid rendering

背景Deferred、透明Forward+、Character Forwardのように表現要件と帯域を分離する。

### Reflection budget

PlanarはCamera再描画、SSRはScreen coverageとHistory、Probeは更新・Atlasを計測する。

### Attachment budget

Tile GPUではGBuffer Format、Memoryless、Load/Store、SubPass切替をbit単位で検討する。

> 公開されたモバイル事例のLight数やAttachment構成は、そのProject・端末・独自Pipelineの結果である。Unity 6 URP標準環境の保証値として使わない。

## Art-direction questions

1. 主役は背景、Character、VFX、UIのどれか。
2. Key／Fill／Rim／Environmentの役割が重複していないか。
3. MaterialのRoughness／Normal／RampとLight調整を混同していないか。
4. Reflectionが空間説明か、演出か、材質表現か。
5. 明部の魅力と暗部の情報量を同時に確認したか。
6. Color Grading OFFでもLighting設計が成立しているか。

## Failure signatures

### 全体が黒い

LightmapだけでなくEnvironment、Exposure、Reflection、Post、Lighting Dataの適用状態を分離する。

### Characterが背景に埋もれる

背景Lightを強くする前に、Character専用Key／Rim、Material response、Silhouette contrastを確認。

### ライトを増やすほど平坦

Fillの重複でShadowと方向性を消していないか、同一Pixel重複を可視化する。

### 反射がノイジー

SSRにNormal Map高周波を直接使わず、Face Normal、Roughness、Planar／Probe fallbackを検討。

### Bloomだけ派手

Emissionの形状・階調・色関係がなく、Postで輝度を増やしていないか確認。

## Validation

| Gate | Evidence |
| --- | --- |
| Neutral | Color Grading／Bloom OFFのLighting Capture。 |
| Material | Diffuse、Specular、Roughness、Normal、EmissionのDebug。 |
| Coverage | Light overlap、Shadow coverage、Probe／Reflection source。 |
| Visual | 固定CameraのBefore／AfterとHuman Review。 |
| Performance | GPU Time、Shadow、Reflection、Buffer更新、DrawCall。 |
| Platform | Target PlayerのPrecision、Format、Driver差。 |

## Primary sources

### RES-20260714-002 / 004 / 005

学園アイドルマスターのライブ・Character Lighting、Ramp／CubeMap、制作事例。

### RES-20260724-019 — Unity Lighting Strategy

Environment、Light、GI、Probe、Post、Color Spaceの体系。Legacy情報はUnity 6で再確認。

### RES-20260726-001

Hybrid Lighting、Light budget、Decal Light、Monitor連動、Reflection統合。

### RES-20260714-015

Lighting変更の画像比較・PSNR・回帰検証基盤。
