# 学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン

> **CEDEC 2024 / Source-faithful Rebuild v2**  
> Primary Source: `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`  
> Google Drive ID: `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft`  
> Source Units: **69 pages**  
> Source SHA-256: `a8f6699d4bd52f3b9bb91219f17ad664118c216e853808ffae5ee6ad03f03d94`  
> Document ID: `DOC-927F89DA3F32`  
> Speaker: **QualiArts 渡邉俊光**

このノートは原PDF **69ページすべてを再確認**し、講演のページ順、数値、Buffer format、コード、比較画像の意味、端末固有問題を保ったまま、後から実装検討に使いやすい形へ再構成したものです。Unity最新版への読み替えや一般論への拡張は行いません。

---

## この講演の核心

この講演の主題は「モバイルだから機能を削る」ことではない。**Tile-based GPUの性質を前提に、Bufferを使い回し、解像度を処理ごとに落とし、Deferred / Forward / Screen-space / Planarを組み合わせることで、限られた帯域とMemoryの中へ画面情報量を詰め込む**設計である。

特に重要なのは次の5点。

1. **背景OpaqueはDeferred、キャラクターはForward**に分離する。
2. GBufferを処理終了後に**別用途へ再利用**し、固定されたMemory budgetの中でMotion Vector / Depth / Emissionまで通す。
3. SSR単独に固執せず、**SSR + Planar Reflection + Reflection Probe**を役割分担させる。
4. 高負荷なTransparent系を**1/4解像度**へ落とし、TAAとFSRを前提に最終画へ戻す。
5. 数百個のLightをそのまま扱うのではなく、**Monitor Texture + Decal Light**でライブ演出とLightingを結び付ける。

この5点が、p.7以降の全設計をつないでいる。

![Source p.15を再構築した描画機能の全体フロー](images/gakumas__015_ja.svg)

---

## 1. セッション背景と前提（p.1-10）

### 1.1 タイトル / 発表者 / プロダクト

発表タイトルは「学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン」。発表者はQualiArtsの渡邉俊光氏。

自己紹介では、2012年CyberAgent新卒入社、QualiArtsテクニカルアーティスト室所属、『オルタナティブガールズ』『IDOLY PRIDE』などを経て『学園アイドルマスター』の描画周りを担当したことが説明される。

『学園アイドルマスター』は2024年5月16日サービス開始。p.4-5はライブ中の完成画を提示し、この後に説明する発光、反射、被写界深度、キャラクター描画などの品質目標を先に見せている。

### 1.2 講演構成

講演は以下の順。

- レンダリングパイプライン
- 反射表現
- ライティング
- 機種依存問題
- まとめ

### 1.3 実行環境

| 項目 | Source記載 |
|---|---|
| Unity | **2022.3.21f1** |
| Universal Render Pipeline | **14.0.10** |
| Android | Vulkan |
| iOS | Metal / iOS GPU Family 4 |
| 1キャラクター | **約6万ポリゴン** |
| 1シーン | **約100万ポリゴン** |

### 1.4 実装方針

p.9で示される方針は、単純な低負荷化よりも**画面の情報量とリアルタイム描画の自然さを増やす**ことに寄っている。

- 現実と同じLightingを行いたいためDeferred Lighting。
- Texture sizeを節約しながら情報量を増やすため、全機能を備えたDecal。
- 可能な限り直接光のReflectionを実装。
- 高品質なAnti Aliasing。
- Noise感の低減。
- 品質の高いPost Effect。
- 端末差は解像度調整で吸収し、幅広い端末で動かす。

### 1.5 解像度を処理ごとに変える

p.10の考え方は明快で、**Geometry complexityは最低端末に合わせる一方、Pixel costは内部解像度を下げて吸収する**。

- 通常の重い3D描画: 低い内部解像度 + FSR Upscaling。
- さらに高負荷な処理: **1/4解像度**で描画し、後からUpscaleして合成。

ここが後段のDownscale TransparentやFSRの前提になる。

---

## 2. Tile-based Deferred Rendering（p.11-12）

### 2.1 Tile Memoryを中心に考える

SourceはモバイルGPUのTile-based構成を前提に、画面をTileへ分割し、外部Textureへ頻繁にStore/Loadするより、**Tile Memory上で複数SubPassをつなぐ**方向を取る。

Unity上の対応は以下。

| 概念 | Source内のUnity用語 |
|---|---|
| 複数処理を束ねる単位 | RenderPass |
| RenderPass内の個別処理 | SubPass |
| 描画対象 | Attachments |
| Tile Memoryから読む | `LOAD_FRAMEBUFFER_INPUT` |
| Tile内だけに置くBuffer | Memoryless |

講演時点ではURP14のNativeRenderPassについて「使用しない方がいい」とし、URP17ではRenderGraphによって実装しやすくなっていると述べる。これはSource当時の評価として保持する。

### 2.2 Tile Memoryにも制約がある

- 隣接Pixelを自由に読めないため、歪みなどには不向き。
- モバイルでは描画Target合計を**256bit以内**に抑える。
- SubPass切り替えにも負荷があり、少ない方がよい。
- 何でも同一RenderPassへ詰めれば速くなるわけではなく、場合によってはRenderPassを分けTexture sampleした方が速い。

つまり設計目的は「RenderPass数の最小化」ではなく、**外部Memory trafficとSubPass overheadのバランスを取ること**。

---

## 3. レンダリングパイプライン全体像（p.13-15）

### 3.1 採用機能

- 不透過: Deferred
- 透過: Forward+
- キャラクター: Forward
- Decal Light
- GBuffer Decal
- Hi-Z Screen Space Reflection
- Planar Reflection
- GTAO（Amplify Occlusion）
- Bokeh Depth Of Field
- Temporal Anti Aliasing
- FSR Upscaling

### 3.2 Passの大きな流れ

p.15の図を機能群として整理すると次のようになる。

```text
MainLight Shadow / AdditiveLight Shadow / Actor Shadow
                        ↓
DepthID → Screen Shadow → GTAO → Capsule AO
                        ↓
Planar Reflection → SSR
                        ↓
Geometry → Decal → Full Planar Reflection
                        ↓
Indirect Reflection → Lighting
                        ↓
Actor → Motion Vector → Actor Decal → Full Transparent
                        ↓
Downscale Transparent → Downscale Distortion → Upscale Transparent
                        ↓
TAA → Bokeh DOF → Motion Blur → Bloom
                        ↓
FSR Upscaling → Diffusion → UI
```

この構成で重要なのは、すべてを同じRendering pathへ押し込んでいないこと。**背景・キャラクター・反射・高負荷Transparentを、それぞれ最も都合のよい方式へ分離している。**

---

## 4. DepthID / Shadow / Occlusion / Reflection（p.16-20）

### 4.1 DepthID

DepthIDはSSR、GTAO、Decalで共通利用する補助Buffer。

- Normal mapを含まない**Face Normal**を保存。
- Ray march時のNoiseを減らす。
- Shader負荷を簡略化。
- MaterialID / SSR MaskをAlphaへ持つ。
- SSR MaskはSmoothness閾値以上のMaterial識別に使う。

| Buffer | Format | R | G | B | A |
|---|---|---|---|---|---|
| DepthID | `R8G8B8A8_UNorm` | Face Normal | Face Normal | Face Normal | MaterialID / SSR Mask |

### 4.2 Shadow / AO / Reflectionを同じ大区分で処理

p.18-20ではScreen Shadow、GTAO、Capsule AO、Planar Reflection、SSRを近い位置で処理する。

p.19の構成:

| Buffer | Format | R | G | B | A |
|---|---|---|---|---|---|
| Trace Buffer (Memoryless) | `R16G16B16A16_SFloat` | Planar R / Trace X | Planar G / Trace Y | Planar B / Trace Weight | Planar Weight |
| Reflection Buffer | `R16G16B16A16_SFloat` | Reflection | Reflection | Reflection | Reflection Weight |
| Shadow And Occlusion | `R8G8_UNorm` | Main Light Shadow | GTAO / Capsule AO | - | - |

p.20はShadow/AOとReflectionを画像で並べ、最終Lighting前に必要な可視性・反射情報を揃えていることを示す。

---

## 5. GBuffer / Geometry / Decal / Deferred Lighting（p.21-29）

### 5.1 GBuffer layout

| Buffer | Format | R | G | B | A |
|---|---|---|---|---|---|
| GBuffer 0 (Memoryless) | `R8G8B8A8_SRGB` | Albedo | Albedo | Albedo | MainShadow + ShadowMask R |
| GBuffer 1 (Memoryless) | `R8G8B8A8_UNorm` | Metallic | Occlusion | Smoothness | ShadowMask GBA (3:3:2) |
| GBuffer 2 | `R16G16B16A16_SFloat` | Normal | Normal | Normal | MaterialID |
| GBuffer 3 | `B10G11R11_UFloatPack32` | Environment Emission | Environment Emission | Environment Emission | - |
| GBuffer 4 | `B10G11R11_UFloatPack32` | GI | GI | GI | - |

GBuffer 0/1はMemoryless。GBuffer 2-4は後段でも使うため保持する。

### 5.2 Geometry

Geometry PassではAlbedo / Metallic / Occlusion / Smoothness / Normal / Emission / GIを出力する。

- GIは計算済みLightmap / LightProbe情報。
- 加算LightのShadowMaskは**Ditherして8bitへPack**。
- p.23では各Buffer成分を個別に表示し、構成を視覚的に確認できる。

### 5.3 Decal

このDecalはAlbedo/Emissionだけを上書きする簡易方式ではなく、**PBR要素へ作用できるGBuffer Decal**。

- PBR表現を保てる。
- Decalが無いPixelには追加負荷を発生させない。
- 下地Textureへ細部を書き込む必要を減らせる。

モバイルで「Texture容量」と「画面情報量」の両方を扱うための仕組みとして配置されている。

### 5.4 背景を先にLightingする

キャラクターを含まない背景を先にLightingし、Decal適用後の結果へReflectionを合成する。

- Planar Reflection
- Screen Space Reflection
- Reflection Probe

その後Stencilを使ったDeferred Lightingへ進む。

![GBufferとActor ForwardでBufferを再利用する構成](images/gakumas__026_ja.svg)

### 5.5 ActorをForwardへ分離し、GBufferを使い回す

キャラクターはForward描画。ここに入る時点では背景Deferredが終わっているため、GBufferの一部を別用途に上書きできる。

| 既存Buffer | Actor段階での再利用 |
|---|---|
| GBuffer 2 `R16G16B16A16_SFloat` | Motion Vector / Depth / MaterialID |
| GBuffer 4 `B10G11R11_UFloatPack32` | Emission最終出力 |

この**Lifetimeを見てBufferの意味を入れ替える**設計が、講演中でも特にモバイル向けらしい部分。

### 5.6 Emission / Full Transparent

高い解像度が必要な透明表現はここで描画する。

- 高解像度が必要なTransparent Mesh
- キャラクター用Decal（青ざめ、チーク等）
- Depth Fog
- Sphere Fog

---

## 6. Downscale Transparent / TAA / FSR前提の画づくり（p.30-35, p.69）

### 6.1 1/4解像度Transparent

高負荷Transparentは**1/4解像度**。

- 高負荷Particle
- Lens Flare
- Volumetric Light

低解像度Bufferで処理してからUpscaleし、Full-resolution側へ合成する。

### 6.2 TAA

SourceはUnityのVariance ClippingベースTAAを利用。

- 過去Frameを参照してJaggiesを減らす。
- Emissionが溶けないよう**Exclude TAA**対応。
- 鏡ではJitter自体を止める**NoJitter** flag。
- GBuffer2からDepth / Velocity / MaterialIDを取れるよう調整。

Source p.33の要点:

```hlsl
half4 depth4 = GATHER_BLUE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv);
half2 velocity = -SAMPLE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv).xy;
half materialID = SAMPLE_TEXTURE2D(_GBuffer2, sampler_PointClamp, uv).w;

// 2: ExcludeTAA / 4: NoJitter
if (((uint)materialID & 6u) > 0u)
{
    return ((uint)materialID >> 2 & 1u)
        ? half4(colorCenter, 1.0h)
        : nonJitterColor;
}
```

p.34はTAA適用前後、p.35はFXAAとTAAを比較する。

### 6.3 FSRとの関係（p.69）

Sourceのおまけでは、FSRは単体技術としてではなく**入力画像のAA品質とセット**で語られる。

- Ultra Quality / Quality / Balanced / Performanceに応じてScale調整。
- FXAAとの組み合わせでは効果が薄かった。
- 高品質TAAと組み合わせると高い効果があった。
- JaggiesやNoiseも一緒に強調されるため、Sourceは「とにかく柔らかい画」を作る必要があると説明する。

---

## 7. 反射表現 - SSR + Planar Reflection + Reflection Probe（p.36-51）

![反射系の役割分担](images/gakumas__037_ja.svg)

### 7.1 SSRを画面情報量の中心に置く

SourceはSSRを「画面の情報量を増やす手段として一番力を入れて実装した」と説明する。

基本処理:

1. NormalDepthからWorld PositionとWorld Reflection Vectorを計算。
2. Reflection Vector方向へDepth collisionを繰り返す。
3. HitしたUVから**1 Frame前の色**を取得する。

### 7.2 長所

- 現在のLighting結果をReflectionへリアルタイム反映しやすい。
- SceneのObject数ではなくScreen-space処理なので、Scene complexityに直接依存しにくい。

### 7.3 短所

- 高解像度になるほどDepth check回数が必要。
- Screen外の情報を取れない。
- 他Objectに隠れたPixelを取れない。
- 複雑なNormalではsample位置がずれ、穴が出る。

### 7.4 Hi-Z trace

- Hi-Z Depth利用。
- 解像度依存を減らす。
- SourceはUnity HDRP実装を参考にしたとする。
- ComputeShader + RandomWrite。

### 7.5 SSRからキャラクターを除外する

キャラクターがTrace失敗を起こしやすいため、SSR用Textureにキャラクターを含めない。

結果:

- 床の黒い欠損を改善。
- ただしキャラクターはSSRへ映らなくなる。

そこで次のPlanar Reflectionへ役割を渡す。

### 7.6 Planar Reflectionとの統合

Planar Reflectionはキャラクターや一部Emission Meshを反転描画する。

- 高負荷処理を省いたForward。
- 画面外にあるMonitor等のEmission MeshもReflectionへ入れられる。
- AlphaにPlanar領域Mask。
- SSR側では既にPlanarがある領域と低Smoothness領域をTrace対象から外す。

Trace Bufferは`RG = TraceUV`、`B = SSRWeight`。

### 7.7 Resolve

```hlsl
half4 ResolveReflectionFragment(Varyings input) : SV_Target
{
    half4 trace = LOAD_FRAMEBUFFER_INPUT(0, input.positionCS.xy);

    // Planar Reflection
    if (trace.a > 0.0h)
        return trace;

    if (trace.z < 0.001h)
        discard;

    half4 output = ResolveSSR(data, _LitColorTexture, sampler_LinearClamp);
    return output;
}
```

Planar MaskがあるPixelはPlanarを採用、SSR Weightが無ければdiscard、残りをSSR Resolveへ回す。

### 7.8 Normal差分で歪ませる

Reflectionの引き伸ばしを弱めるため、Face NormalとNormal Map Normalの差分から疑似Offsetを作る。

```hlsl
half3 faceNormalWS = SampleSceneNormals(normalizedScreenSpaceUV);
half3 faceNormalVS = mul(faceNormalWS, (half3x3)UNITY_MATRIX_I_V);
half3 normalVS = mul(normalWS, (half3x3)UNITY_MATRIX_I_V);
float2 offset = (normalVS - faceNormalVS).xz * float2(0.1, -0.1);
```

p.51ではReflection Probe単独と、**SSR + Planar Reflection + Reflection Probe**統合結果を比較する。

---

## 8. ライティング - 280 Lightsをそのまま描かない（p.52-62）

### 8.1 Unity Light配置ルール

SourceのSceneには**約280個**のUnity Lightが存在する。

ただし実行時は制限する。

- 画面内Unity Light: **32個まで**。
- `LightCookieManager`は32個以上で描画Bugがあるため注意。
- Light overlapは**4個程度**を目標。
- Debug viewで重なりを確認。

### 8.2 Monitor System

ライブ背景のMonitorとEmissionを一つのTexture駆動へまとめる。

- 専用CameraでUIを撮影。
- UI結果をMonitor Textureへ出力。
- HDR値もUI側から制御。
- Emission MeshがMonitor Textureをsample。
- UVでsample領域を指定。

p.58はNode Graphを提示するが、Source本文に各Nodeの詳細説明はないため、ここでは見える構造以上の補完はしない。

### 8.3 Decal Light

同じMonitor TextureをLightingにも使う。

- Monitor表示とLight colorを同期しやすい。
- 初期UV配置は手作業が必要。
- Unity Lightと同等のLighting計算を行いつつ不要処理を省く。
- Instancingでまとめて描画。
- Sourceの対象Sceneでは**約110個**。

種類:

| Type | 形状 / Sampling |
|---|---|
| Point | Point Light相当。Monitor Textureの1点をsample |
| Capsule | 線分から放射。Monitor Textureを線としてsample |
| Area | 面から台形状へ照射。Monitor Textureを面としてsample |

ここでは「Lightを増やす」より、**Stage演出データとLightを同じSourceから駆動する**ことが重要。

---

## 9. 機種依存問題（p.63-65）

この章は講演時点でSourceが遭遇した具体例であり、現在のOS/GPU一般へ拡張しない。

### 9.1 iOS

SourceがiOS全般として挙げる項目:

- ReflectionProbe Atlas拡張時、Clearが失敗する場合がある。
- ShaderVariantCollectionが大量Memoryを使用する場合がある（Offscreen Rendering時）。
- 同じGraphicsBufferへ`SetData`を複数回呼ぶと、その都度別Bufferが生成される。

**A14 Bionic / iPhone 12**

- bit範囲外Checkを厳密にする必要。
- Unity Forward+で多くのBug。Sourceは範囲外Accessが中心と説明。
- 画面回転時Crash。DPI Factorが特定値の場合のみ。

**A9 / A10 / iPhone 7**

- Tile Memory最大**256bit**。
- Source注記では「32bit HDRは64bit扱いなので注意」。

### 9.2 Android

**Android全般**

- 一部`half`演算で精度不足により値が壊れる。
- 古いGPUではMRT最大4枚のためDeferred不可という例。

**Pixel 6a / 7a**

- `x == 0`判定を`x < 0.004`へ変更。
- Android 14でbit shiftが正常動作しないBug。Sourceでは3月Patchで修正と記載。

**Pixel 8a**

- OS Bugで高負荷時にFrameが飛ぶ。Sourceでは6月Patchで修正と記載。

**Xperia Ace II**

- Vulkan Driver Bugがあり、Unity側で起動拒否。

---

## 10. まとめ / おまけ（p.66-69）

### 10.1 講演のまとめ

p.67の結論:

- 次世代を見据えた新しいRendering Pipelineを構築できた。
- LightingとDecalにこだわることでモバイルでも画面情報量を増やせる。
- Decal方式のLightは様々な応用が可能。
- Reflectionは物理的に正しくなくても、アニメ調では高品質に見える場合がある。
- 問題が発生しやすい端末へ注意する。

端末についてSourceはproduction experienceとして、Snapdragon端末、Pixel 6以降、iPhone 12世代に関する確認方針を挙げている。ここも一般保証には読み替えない。

p.68は「ご清聴ありがとうございました」のみで、新しい技術情報はない。

### 10.2 キャラクターがForwardになった理由（p.69）

1. 最初はDeferred。
2. GBufferが足りなくなった。
3. Forward+も試したが、Sourceでは負荷が高く実用的ではなかった。
4. 最終的にForwardへ変更。
5. Light数も制限して高速化。

つまり「背景Deferred / Actor Forward」は最初から理念的に決めた構成ではなく、**GBuffer容量と実測負荷を踏まえて到達した構成**。

---

## 11. Buffer lifetimeで見る設計

SourceのパイプラインをMemoryの使い方として読むと、以下の流れになる。

| 時点 | 主用途 | 終了後の扱い |
|---|---|---|
| DepthID | Face Normal / MaterialID / SSR Mask | SSR / GTAO / Decalから参照 |
| GBuffer 0 / 1 | Albedo / Metallic / Occlusion / Smoothness / ShadowMask | Memoryless中心 |
| GBuffer 2 | Normal / MaterialID | Actor段階でMotionVector / Depth / MaterialIDへ再利用 |
| GBuffer 3 | Environment Emission | 背景Lighting / Reflection系へ利用 |
| GBuffer 4 | GI | Actor段階でEmission出力へ再利用 |
| Trace Buffer | Planar / SSR trace情報 | Reflection Resolve後は不要 |
| Shadow/AO Buffer | Main Shadow / GTAO / Capsule AO | Lightingで消費 |

この講演をモバイル最適化資料として読むとき、最も重要なのはPass名よりも**「そのBufferはいつまで生きる必要があるか」**という視点である。

---

## 12. Source page coverage

| Pages | 内容 | Preservation |
|---|---|---|
| 1-3 | Title / Speaker / Product | normalized |
| 4-5 | ライブ完成画 | visual-preserved |
| 6 | 目次 | merged-with-adjacent |
| 7-10 | Rendering Pipeline導入 / 環境 / 方針 / 解像度 | normalized |
| 11-12 | Tile-based Deferred Rendering | normalized |
| 13-15 | 描画概要 / 実画 / 全体Pass flow | normalized + visual-preserved |
| 16-20 | DepthID / Shadow / AO / Reflection buffers | normalized |
| 21-29 | GBuffer / Geometry / Decal / Environment Emission / Actor / Emission | normalized |
| 30-35 | Downscale Transparent / TAA / FXAA比較 | normalized + visual-preserved |
| 36 | 反射章扉 | merged-with-adjacent |
| 37-51 | SSR / Hi-Z / Trace failure / Planar / Resolve / Normal distortion / 比較 | normalized + visual-preserved |
| 52 | Lighting章扉 | merged-with-adjacent |
| 53-62 | Scene lights / Monitor / Emission / Decal Light | normalized + visual-preserved |
| 63 | 機種依存章扉 | merged-with-adjacent |
| 64-65 | iOS / Android機種依存問題 | normalized |
| 66 | まとめ章扉 | merged-with-adjacent |
| 67 | まとめ | normalized |
| 68 | Closing | omitted-with-reason |
| 69 | Actor Forward理由 / FSR補足 | normalized |

**69 / 69 pages accounted.**

---

## Source-faithful boundary

- Unity / URP API評価は講演時点のSource記述。
- OS / GPU / Driver Bugは講演で観測された端末条件に限定。
- 「現在も同じBugがある」「現行Unityでも同じ実装が最適」とはしない。
- Sourceにない処理順、内部式、Node Graphの意味は補完しない。
- 反射・TAA・FSRの評価は、講演者が示した対象Scene / Production条件の範囲で保持する。
