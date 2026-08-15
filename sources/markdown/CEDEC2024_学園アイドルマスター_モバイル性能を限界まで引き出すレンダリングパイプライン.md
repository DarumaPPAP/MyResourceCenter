# 学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン

> Primary Source: `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`  
> Google Drive ID: `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft`  
> Source Units: **69 pages**  
> Document ID: `DOC-927F89DA3F32`  
> Speaker: QualiArts 渡邉俊光

このMarkdownはPrimary Source PDFの**69ページすべてをページ順に確認**し、本文、数値、コード、比較、実装上の制約、機種依存問題、画像だけで示された比較をSource-faithfulに再構築したものです。Sourceにない一般化やUnity最新版への読み替えは行いません。

![描画機能の全体フロー](images/gakumas__015_ja.svg)

## 1. セッション背景と実装方針（p.1-10）

### 1.1 発表者とタイトル

発表タイトルは「学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン」。発表者はQualiArtsの渡邉俊光氏。

自己紹介では次の経歴が示される。

- 2012年 CyberAgent 新卒入社。
- 株式会社QualiArts テクニカルアーティスト室。
- 『オルタナティブガールズ』『IDOLY PRIDE』等の開発を経て、『学園アイドルマスター』の描画周りの実装を担当。

『学園アイドルマスター』は2024年5月16日にサービス開始した「歌とダンスが上手くなるアイドル育成シミュレーション」と説明される。p.4-5はライブシーンの画面例で、画面内の発光、ボケ、反射、キャラクター表現など、この後に説明するレンダリング品質の到達イメージを提示している。

### 1.2 目次

講演は次の順に進む。

1. レンダリングパイプライン
2. 反射表現
3. ライティング
4. 機種依存問題
5. まとめ

### 1.3 実行環境

リリース時点の環境は次の通り。

| 項目 | Source記載 |
|---|---|
| Unity | **2022.3.21f1** |
| Universal Render Pipeline | **14.0.10** |
| Android | Vulkan |
| iOS | Metal / iOS GPU Family 4 |
| 1キャラクター | **6万ポリゴン** |
| シーン | **100万ポリゴン** |

### 1.4 実装方針

レンダリングパイプラインの方針は、単純な低負荷化ではなく「モバイルで情報量を増やし、リアルタイムレンダリング特有の違和感を減らす」ことに置かれている。

- 現実と同じライティングを行いたいため **Deferred Lighting** を採用。
- 画面の情報量を増やす。
  - テクスチャサイズ節約のため、全機能を備えたデカール対応。
  - 可能な限り直接光反射を実現。
- リアルタイムレンダリングの違和感を減らす。
  - 高品質なアンチエイリアス。
  - ノイズ感の低減。
  - 高品質なポストエフェクト。
- 解像度は落ちても幅広い端末で動作することを優先。

### 1.5 描画解像度

- ポリゴン数は最低端末に合わせて制限。
- 負荷の高い3D描画は解像度を落としてFSRでアップスケール。
- さらに負荷の高い処理は**1/4解像度**で実行してからアップスケール。

p.10の図は、重い処理ほど内部解像度を下げ、最終出力へアップスケールする考え方を視覚化している。

## 2. Tile-based Deferred Rendering（p.11-12）

### 2.1 タイルメモリを利用する構成

SourceではTile-based Deferred Renderingを次のように説明する。

- 画面を分割し、**タイルメモリ**という高速領域で処理する。
- 複数のパスを1つにまとめ、タイルメモリ上のピクセルを取得できる。
- タイルメモリ内だけに存在する **Memoryless** という概念がある。

Unity用語との対応は次の通り。

| 概念 | SourceのUnity用語 |
|---|---|
| 結合パス | RenderPass |
| 個別パス | SubPass |
| 描画ターゲット | Attachments |
| サンプル | `LOAD_FRAMEBUFFER_INPUT` |

Sourceは、URP14の`NativeRenderPass`について「使用しない方がいい」と述べ、URP17ではRenderGraphにより簡単に実装できるようになっているとする。これは講演時点のSource判断として保持する。

### 2.2 制約

- 隣のピクセル情報を取得できないため、歪みのような表現はそのままでは行えない。
- モバイルでは**描画ターゲットの合計メモリを256bit以内**に抑える。
- SubPass切り替えは高速とはいえ負荷が高く、少ない方がよい。
- 無理にRenderPassへまとめるより、RenderPassを分割してテクスチャサンプルした方が速い場合もある。

p.12では、通常TextureへStore/Loadする経路と、同一RenderPass中にTile MemoryをSubPass間で使う経路の差を図示している。

## 3. レンダリングパイプライン全体像（p.13-15）

### 3.1 採用した描画機能

Sourceの描画概要は次の通り。

- 不透過: Deferred
- 透過: Forward+
- キャラクター: Forward
- デカールライト
- GBufferデカール
- Hi-Z Screen Space Reflection
- Planar Reflection
- GTAO（Amplify Occlusion）
- Bokeh Depth Of Field
- Temporal Anti Alias
- FSR Upscaling

p.14は実際のキャラクター/教室シーンを提示し、p.15で各Passを一本の描画機能フローとして並べる。

![Source p.15を読みやすく再構築した描画フロー](images/gakumas__015_ja.svg)

Sourceの並びは概ね次の流れ。

```text
Shadow / Depth / AO / Reflection
        ↓
Geometry / Decal / Reflection / Lighting
        ↓
Actor / MotionVector / Actor Decal / Transparent
        ↓
Downscale Transparent / Distortion / Upscale
        ↓
TAA / Bokeh DOF / MotionBlur / Bloom
        ↓
FSR Upscaling / Diffusion / UI
```

## 4. DepthIDとShadow / Occlusion / Reflection（p.16-20）

### 4.1 DepthID

DepthIDは次の処理に使う。

- SSR
- GTAO
- デカール

ノーマルマップを含まない**面法線**で描画し、レイマーチのノイズとShader負荷を減らす。`SSRMask`はSmoothness閾値以上を識別する用途。

DepthIDのレイアウト:

| Buffer | Format | R | G | B | A |
|---|---|---|---|---|---|
| DepthID | `R8G8B8A8_UNorm` | Face Normal | Face Normal | Face Normal | MaterialID / SSR Mask |

### 4.2 Shadow, Occlusion, Reflectionを同一RenderPassへまとめる

負荷の高いShadow / SSAOをこの段階で解決し、足元向けのCapsule AOも描画する。Screen Space Reflectionも同じRenderPassで実行する。

Source p.19のバッファ構成:

| Buffer | Format | 内容 |
|---|---|---|
| Trace Buffer (Memoryless) | `R16G16B16A16_SFloat` | Planar R / Trace X, Planar G / Trace Y, Planar B / Trace Weight, Planar Weight |
| Reflection Buffer | `R16G16B16A16_SFloat` | Reflection RGB + Reflection Weight |
| Shadow And Occlusion | `R8G8_UNorm` | Main Light Shadow / GTAO Capsule AO |

p.20はShadow/AO出力とReflection出力を並べた画像比較で、1つのRenderPass内に異なる用途の中間結果をまとめる構成を示している。

## 5. GBuffer / Geometry / Decal / Deferred Lighting（p.21-29）

### 5.1 GBuffer Layout

Source p.22のレイアウトをそのまま表にすると以下。

| Buffer | Format | R | G | B | A |
|---|---|---|---|---|---|
| GBuffer 0 (Memoryless) | `R8G8B8A8_SRGB` | Albedo | Albedo | Albedo | MainShadow + ShadowMask R |
| GBuffer 1 (Memoryless) | `R8G8B8A8_UNorm` | Metallic | Occlusion | Smoothness | ShadowMask GBA (3:3:2) |
| GBuffer 2 | `R16G16B16A16_SFloat` | Normal | Normal | Normal | MaterialID |
| GBuffer 3 | `B10G11R11_UFloatPack32` | Environment Emission | Environment Emission | Environment Emission | - |
| GBuffer 4 | `B10G11R11_UFloatPack32` | GI | GI | GI | - |

### 5.2 Geometry

Geometry PassではAlbedo / Metallic / Occlusion / Smoothness等を出力する。

- GI Bufferには計算済みLightmapとLightProbeの情報を出力。
- 加算ライトのShadowMaskは**ディザをかけて8bitへパック**。

p.23はAlbedo、Metallic/Occlusion/Smoothness、Normal、Emission、GIを個別表示し、実際にどの情報がGBufferへ入るかを可視化している。

### 5.3 Decal

SourceのデカールはAlbedoやEmissionだけの単純Blendではなく、PBRの各要素へ反映できる方式。

- PBRの表現を再現可能。
- DBuffer方式と異なり、デカールが存在しない場合は追加負荷が**0**。
- 下地Textureを節約できるためモバイルでも有効。

p.24は教室シーンに多数のデカール編集用Gizmoが配置されたEditor画面を示す。

### 5.4 Environment EmissionとReflection合成

キャラクターを含まない背景だけを先にLightingし、デカール適用済みBufferを使ってReflectionを描画する。

- PlanarReflection
- ScreenSpaceReflection
- ReflectionProbe

を合成し、Stencilを使ったDeferred Lightingを行う。

![GBufferとActor ForwardのBuffer再利用](images/gakumas__026_ja.svg)

### 5.5 Actor GeometryをForwardへ分離

キャラクターはForwardで描画する。

Deferred側処理が終わっているため、既存Bufferを別用途に再利用する。

- `GBuffer 2 (R16G16B16A16_SFloat)` → MotionVector / Depth / MaterialID
- `GBuffer 4 (B10G11R11_UFloatPack32)` → Emissionの最終出力

SourceはGIも不要になったGBuffer4を最終出力Bufferとして再利用すると説明する。p.28はMotionVector+Depth+MaterialIDとEmissionの出力例を並べる。

### 5.6 Emission

高解像度が必要な透過物を描画する段階。

- 解像度が必要な透過Mesh
- キャラクター用デカール（青ざめ、チーク等）
- DepthFog
- SphereFog

## 6. Downscale TransparentとTemporal AA（p.30-35）

### 6.1 Downscale Transparent

負荷の高いTransparent系は**1/4解像度**で実行する。

- 高負荷Particle
- Lens Flare
- Volumetric Light

その後Upscaleして合成する。p.31は低解像度の一時Bufferと最終シーンの合成例を示す。

### 6.2 Temporal Anti Aliasing

SourceではUnityのTAA（Variance Clipping）を使用。

- 過去Frameを参照してジャギーを低減。
- 発光が溶けないように **Exclude TAA** 対応。
- 鏡用にTAAを完全に切る **NoJitter** flag。
- GBuffer2から必要情報を取得できるよう調整。

Source p.33のコード:

```hlsl
half4 depth4 = GATHER_BLUE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv);
half2 velocity = -SAMPLE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv).xy;
half materialID = SAMPLE_TEXTURE2D(_GBuffer2, sampler_PointClamp, uv).w;
// 2:ExcludeTAA 4:NoJitter
if (((uint)materialID & 6u) > 0u)
{
    return ((uint)materialID >> 2 & 1u) ? half4(colorCenter, 1.0h) : nonJitterColor;
}
```

p.34はTAA前後、p.35はFXAAとTAAをキャラクター画像で比較し、輪郭・髪・衣装周辺の差を示している。

## 7. 反射表現: SSR + PlanarReflection + ReflectionProbe（p.36-51）

![Source p.37以降の反射構成を再構築](images/gakumas__037_ja.svg)

### 7.1 SSRを重視した理由

Sourceは「画面の情報量を増やす手段として一番力を入れて実装した」と説明する。

- 1 Frame前の画面内に存在する色を参照して書き込む。
- ライブのようにリアルタイムに変化する環境で効果が高い。

### 7.2 SSRの基本

1. NormalDepthからWorld PositionとWorld Reflection Vectorを計算。
2. Reflection Vector方向へfor-loopでDepth衝突判定。
3. 衝突したUVの1 Frame前の色を取得。

### 7.3 長所と短所

長所:

- 画面内のLighting結果をリアルタイムに反映できる。
- Scene complexityに依存せず一定負荷で実行できる。

短所:

- 高解像度ではより多くDepthをCheckする必要がある。
- 1 Frame前の画面内に存在しないPixelはsampleできない。
- 別Objectに隠れているPixelもsampleできない。
- 法線が複雑だとsample位置がずれて隙間が発生する。

### 7.4 Hi-Zによる高解像度Trace

- Hi-Z Depthを利用。
- 解像度依存を減らす。
- Unity HDRPから「逆輸入」。
- ComputeShaderのRandomWriteを利用。

### 7.5 キャラクターをSSR用Textureから除外

Trace失敗が起きやすい対象はキャラクターと判断し、SSR用Textureにはキャラクターを含めない方式へ変更。これにより床面の黒い欠損を解消できた一方、**キャラクター自身はSSRへ反射しなくなる**。

### 7.6 PlanarReflectionとの統合

キャラクターの反射はPlanarReflectionで補う。

- 従来型の平面反射。
- 高負荷処理を省いたForwardでキャラクターを反転描画。
- SSRのTraceと合成。
- キャラクターと一部Emission Meshを描画。
- MonitorなどのEmission Meshは画面外でも映り込むようにする。
- Alpha channelをPlanarReflection描画領域Maskとして出力。

SSR TraceではPlanarReflectionが既に存在する領域やSmoothnessが低い箇所を除外し高速化する。Trace結果は`RG: TraceUV`、`B: SSRWeight`。

### 7.7 Reflection Resolve

Source p.48の核となる分岐:

```hlsl
half4 ResolveReflectionFragment(Varyings input) : SV_Target
{
    half4 trace = LOAD_FRAMEBUFFER_INPUT(0, input.positionCS.xy);
    // Planar Reflection
    if (trace.a > 0.0h) return trace;
    if (trace.z < 0.001h) discard;
    // 省略
    half4 output = ResolveSSR(data, _LitColorTexture, sampler_LinearClamp);
    return output;
}
```

PlanarReflection Maskがあればそちらを採用し、SSR weightがなければdiscard、それ以外はSSRをresolveする構造。

### 7.8 Normal Map差分による歪み

p.49はNormal Map法線とFace NormalのSSR結果を比較。p.50ではReflectionの引き伸ばし感を減らすため、Face NormalとNormal Map Normalの差分で擬似Offsetを作る。

```hlsl
half3 faceNormalWS = SampleSceneNormals(normalizedScreenSpaceUV);
half3 faceNormalVS = mul(faceNormalWS, (half3x3)UNITY_MATRIX_I_V);
half3 normalVS = mul(normalWS, (half3x3)UNITY_MATRIX_I_V);
// メッシュの法線とBumpMap法線のずれの分だけ擬似的にオフセット
float2 offset = (normalVS - faceNormalVS).xz * float2(0.1, -0.1);
```

p.51はReflection Probeのみの画と、**SSR + Planar Reflection + Reflection Probe**を統合した画を比較する。

## 8. ライティング / Monitor / Decal Light（p.52-62）

p.53はライブシーンの発光/Lighting例、p.54はScene Viewで多数のLightやGizmoが配置された状態を示す。

### 8.1 Unity Light配置ルール

- Scene全体には**約280個**のUnity Lightが存在。
- 画面内のUnity Lightは**32個まで**。
  - `LightCookieManager`が32個以上で描画Bugを起こすため注意。
- Lightが重なる数は**4個程度**を目標。
- Debugで重なり数を確認できるようにする。

### 8.2 Monitor System

背景のMonitorやEmission Meshの色を制御する仕組み。

- 専用CameraでUIを撮影しTextureへ出力。
- HDR出力のため、発光量もUI側で制御。
- Emission MeshはMonitor Textureをsampleして発光。
- UVでsample箇所を指定。

p.58はMonitor/Emission用のNode Graph全体を表示する。Source内で細部のNode説明はないため、見える構造を超えて機能を補完しない。

### 8.3 Decal Light

Monitor TextureをLightingにも使う。

- Emission Meshとの連動が簡単。
- 初期配置のUV設定は面倒。
- 計算処理はUnity Lightと同等だが、不要処理を削ったLightという位置づけ。
- Instancingで一括描画。
- Sourceのシーンでは**約110個**。

種類:

- **Point**: Unity Point Light相当。Monitor Textureの1点をsample。
- **Capsule**: Capsule形状。線分から放射状に光を飛ばし、Monitor Textureを線としてsample。
- **Area**: 面形状。面から台形状に光を飛ばし、Monitor Textureを面としてsample。

## 9. 機種依存問題（p.63-65）

この章の内容はSourceで観測された特定端末/OS/Driver問題であり、一般的な現在の端末特性として拡張しない。

### 9.1 iOS

**iOS全般としてSourceが挙げるもの**:

- ReflectionProbe Atlas拡張時にClearが失敗する場合がある。
- ShaderVariantCollectionが大量Memoryを使用する（オフスクリーンRendering時）。
- 同じGraphicsBufferへ`SetData`を複数回呼ぶと、その都度別Bufferが作成される。

**A14 Bionic（iPhone 12）**:

- bit範囲外Checkを厳密にする必要がある。
- Unity Forward+で多くのBugが発生。Sourceは基本的に範囲外Accessと説明。
- 画面回転時にCrashする問題。DPI Factorが特定値の場合のみ。

**A9 / A10（iPhone 7）**:

- Tile Memory最大**256bit**。
- Sourceは「32bit HDRは64bit扱いなので注意」と記載。

### 9.2 Android

**Android全般としてSourceが挙げるもの**:

- 一部`half`乗算で精度不足が起き値が壊れる。
- 古いGPUでは最大MRTが4枚のためDeferred不可という例（Sourceは2016年頃のGPUと注記）。

**Pixel 6a / 7a**:

- `x == 0`判定ができず、`x < 0.004`へ置き換え。
- Android 14のBugでbit shiftが正常動作しない。Sourceでは「3月Patchで修正」と記載。

**Pixel 8a**:

- OS Bugで高負荷時にFrameが飛ぶ。Sourceでは「6月Patchで修正」と記載。

**Xperia Ace II**:

- Vulkan Driver Bugがあり、Unity側で起動拒否。

## 10. まとめとAppendix（p.66-69）

### 10.1 Sourceのまとめ

p.67では次を結論としている。

- 次世代を見据えた新しいレンダリングパイプラインを構築できた。
- LightingとDecalにこだわることで、モバイルでも画面情報量を増やせる。
- Decal方式のLightは様々な応用が可能。
- 反射は物理的に正しくなくても、アニメ調では高品質に見える場合がある。
- 問題が発生しやすい端末に注意する。

端末についてSourceは「Snapdragon端末は常に安定」「PixelはPixel 6以降を常にCheck」「iOSはiPhone 12世代だけ挙動が違うので常にCheck」とまとめる。これは講演者のproduction experienceに基づくSource記述として保持し、一般的な端末保証へ読み替えない。

p.68は「ご清聴ありがとうございました」のみで、新しい技術情報はないためPreservation Mapでは`omitted-with-reason`とする。

### 10.2 おまけ: キャラクターをForwardにした理由

p.69で設計変更の経緯を補足する。

1. 最初はDeferredで実装。
2. GBufferが足りなくなった。
3. Forward+でも実装したが負荷が高く実用的ではなかった。
4. 最終的にForwardへし、さらにLight数を制限することで高速化した。

この経緯は「キャラクターだけForward」というp.13/p.27の構成理由を説明する重要な補足である。

### 10.3 おまけ: FSR

Source記載URL: `https://gpuopen.com/fidelityfx-superresolution/`

Sourceでの運用知見:

- Ultra Quality / Quality / Balanced / Performanceに合わせてScale調整すると効果的だった。
- Sourceは、FSRには十分なAAが必要と説明。
- FXAAとの組み合わせではほぼ効果がなかった一方、高品質なTAAでは非常に高い効果があったとする。
- NoiseやJaggiesが残るとそれも強調されるため、「とにかく柔らかい画」を作る必要があるとまとめる。

## Source-faithful boundary

この資料の数値・端末Bug・Unity/URP API評価は**講演Sourceの条件と時点**に限定して保持した。現在のUnity、現行OS、別GPUで同じ挙動になるとはSourceは保証していない。
