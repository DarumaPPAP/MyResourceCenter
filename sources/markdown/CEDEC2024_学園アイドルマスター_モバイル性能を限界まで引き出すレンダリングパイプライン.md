# 学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: Unity, MobileRendering, TileBasedDeferred, Optimization, GakuenIdolmaster, CEDEC
level: production / optimization
engine: Unity / custom mobile pipeline
source_format: PDF
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- モバイルGPUで高品質キャラクター表現を成立させるrendering pipeline
- Tile-Based Deferred等を用いて帯域とoverdrawを抑える具体策
- 実ゲームで品質を落とさず最適化対象を選ぶ考え方

## 実装・設計へ持ち帰るポイント
- mobileではpass数・render target traffic・overdrawをまず疑う
- キャラ/背景/透明物など描画特性ごとにpipelineを分けると最適化余地が増える
- GPU captureと実機計測を基準に変更する

## 読むときの注意点
- Editor/desktop GPUで速くてもtile-based mobile GPUで同じとは限らない
- render target formatやMSAA設定はbandwidthへ直結する

## 検索キーワード

`Unity`, `MobileRendering`, `TileBasedDeferred`, `Optimization`, `GakuenIdolmaster`, `CEDEC`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`
- **発表**: QualiArts 渡邉俊光
- **イベント**: CEDEC 2024
- OCR由来の文字崩れを修正し、Markdownとして再構成。

## 実行環境

- Unity **2022.3.21f1**（リリース時点）
- URP **14.0.10**
- Android Vulkan
- iOS Metal / iOS GPU Family 4
- 1 character: 約6万 polygons
- Scene: 約100万 polygons

## 基本方針

- 現実に近いlightingを行うため背景はDeferred Lighting
- Texture容量を節約しつつ画面情報量を増やすため、PBR全要素へ作用するDecalを重視
- 可能な限り直接光reflectionを再現
- 高品質AA、noise低減、高品質post effect
- 3D internal resolutionを落としてFSR upscale
- 高cost処理は1/4 resolutionへ落としてupscale

## Tile-Based Deferred Rendering

Mobile GPUのtile memoryを活用。

Unity用語:

- RenderPass
- SubPass
- Attachments
- `LOAD_FRAMEBUFFER_INPUT`
- Memoryless attachment

注意点:

- 隣pixel参照はできないためdistortion系には不向き
- Mobileではrender target合計を **256 bit以内**へ
- SubPass切替にもcostがある
- 無理に1 RenderPassへ統合するより、分割してtexture sampleした方が速いケースもある
- URP14 NativeRenderPassは扱いづらく、URP17ではRenderGraphにより実装性が改善

![学園アイドルマスターのRendering Pipeline / Feature overview（page 15）](./images/gakumas__015_ja.svg)

*図: 学園アイドルマスターのRendering Pipeline / Feature overview（page 15） — **原資料の技術内容を基に日本語で再構成***

## Pipeline overview

- Opaque: Deferred
- Transparent: Forward+
- Character: Forward
- Decal Light
- GBuffer Decal
- Hi-Z SSR
- Planar Reflection
- GTAO
- Capsule AO
- Bokeh DOF
- TAA
- FSR Upscaling

## DepthID Buffer

SSR / GTAO / Decal用の共通buffer。

`R8G8B8A8_UNorm`

- RGB: Face Normal（Normal Mapを含まない）
- A: MaterialID / SSR mask

Face Normalを使うことでray march noiseを減らし、shaderも簡略化。

## Shadow / Occlusion / Reflection統合

高costなShadow / GTAO / Capsule AO / SSRを近接したstageで解決。

Memoryless trace bufferも使い、tile memory上でintermediateを保持する。

## GBuffer Layout

| Buffer | Format | 内容 |
|---|---|---|
| GBuffer0 | R8G8B8A8_SRGB / Memoryless | Albedo + MainShadow/ShadowMask |
| GBuffer1 | R8G8B8A8_UNorm / Memoryless | Metallic / Occlusion / Smoothness / ShadowMask |
| GBuffer2 | R16G16B16A16_SFloat | Normal + MaterialID |
| GBuffer3 | B10G11R11_UFloatPack32 | Environment / Emission |
| GBuffer4 | B10G11R11_UFloatPack32 | GI |

Geometry passでbaked Lightmap / LightProbe結果もGI bufferへ出力。ShadowMaskの一部はditherして8bitへpack。

## GBuffer Decal

Albedo / EmissionだけでなくPBR parameter全体へ作用可能。

DBuffer方式と異なりDecalが存在しないpixelのextra costを抑えやすく、base textureへdetailを焼き込む必要も減るためmobileのtexture容量節約にも効く。

![Background / Environment Emission のDeferred構成（page 26）](./images/gakumas__026_ja.svg)

*図: Background / Environment Emission のDeferred構成（page 26） — **原資料の技術内容を基に日本語で再構成***

## Background Deferred + Character Forward

背景lightingを先にDeferredで完了した後、CharacterをForwardで描く。

Character stageでは既存GBufferを再利用:

- GBuffer2 → Motion Vector / Depth / MaterialID
- GBuffer4 → final Emission output

CharacterをForwardにした理由:

1. 当初DeferredだったがGBuffer不足
2. Forward+はcostが高すぎた
3. Light数を制限したplain Forwardが実用上高速だった

## Downscale Transparent

Particle / Lens Flare / Volumetric Lightなど高cost transparentは **1/4 resolution** で描画しupscaleして合成。

## TAA

Unity TAA（Variance Clipping）をベースに改造。

- Exclude TAA: emissionがhistoryで溶けるobjectを除外
- NoJitter: mirror等でTAAを完全off
- GBuffer2のMaterialID bitでflagを保持

```hlsl
half4 depth4 = GATHER_BLUE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv);
half2 velocity = -SAMPLE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv).xy;
half materialID = SAMPLE_TEXTURE2D(_GBuffer2, sampler_PointClamp, uv).w;

// 2: ExcludeTAA, 4: NoJitter
if (((uint)materialID & 6u) > 0u)
{
    return ((uint)materialID >> 2 & 1u)
        ? half4(colorCenter, 1.0h)
        : nonJitterColor;
}
```

![Screen Space Reflection の構成（page 37）](./images/gakumas__037_ja.svg)

*図: Screen Space Reflection の構成（page 37） — **原資料の技術内容を基に日本語で再構成***

## SSR

SSRは画面情報量を増やすうえで特に注力。

基本:

1. Depth + Normalからworld position / reflection vector
2. Reflection方向へDepth ray march
3. HitしたUVの前frame colorをsample

### 長所

- Scene complexityに比較的依存せず一定cost
- Live stageのようなdynamic lightingを即座に反映

### 弱点

- Off-screen情報は取れない
- Occluded pixelは取れない
- Complex normalでhit位置がずれる
- High resolutionほどnaive trace costが増える

### Hi-Z SSR

HDRPの実装を参考にHi-Z Depthを導入し、resolution依存を弱める。

### Character除外

複雑なCharacter geometryがscreen trace failureを増やすため、SSR trace用sceneからcharacterを除外。Character reflectionはPlanar Reflectionで補う。

## Planar Reflection + SSR

Planar ReflectionではCharacterと一部Emission meshのみを軽量Forwardで反転描画。AlphaへPlanar maskを出力。

SSRではPlanar領域や低Smoothness領域をskip。

Resolve時:

```hlsl
half4 trace = LOAD_FRAMEBUFFER_INPUT(0, input.positionCS.xy);
if (trace.a > 0.0h) return trace;   // Planar Reflection
if (trace.z < 0.001h) discard;     // no SSR
return ResolveSSR(...);
```

Normal Mapによるreflection distortionは、Face Normalとの差からpseudo offsetを作り高resolutionで処理する。

## Lighting rules

- Sceneに約280 lights
- 画面内Unity Lightは最大32程度
- LightCookieManagerは32超で問題が出るため注意
- Overlapは4 lights程度を目標

## Monitor / Decal Light System

UIを専用cameraでHDR textureへ描画し、Monitor meshとlightingの双方から同じtextureをsample。

Decal Light種類:

- Point
- Capsule
- Area

Instancingでまとめて描画し、例のsceneでは約110 lights。

Emission表示とlighting colorを同一sourceで駆動できるのが利点。

## Device-specific issues

### iOS

- ReflectionProbe Atlas拡張時にClear失敗する場合
- ShaderVariantCollectionのmemory増大
- 同一GraphicsBufferへの複数`SetData`で別buffer生成
- A14/iPhone12世代: out-of-range accessに厳しい、Forward+関連bug、rotation crash等
- A9/A10: tile memory最大256bit、32bit HDRが64bit扱いになる点に注意

### Android

- 一部`half` multiplicationでprecision不足
- 古いGPUはMRT最大4枚でDeferred不可
- Pixel 6a/7a: `x == 0`判定問題、bit-shift OS bug等
- Pixel 8a: 高負荷時frame skipのOS bug
- Xperia Ace II: Vulkan driver問題

## FSRの知見

AMD FSR 1.xのUltra Quality / Quality / Balanced / Performanceに合わせたscaleが有効だった。

重要なのは **十分に高品質なAAが先に掛かっていること**。FXAA程度では効果が弱く、高品質TAAで柔らかくnoise/jaggyの少ないinputを作るとFSRの復元品質が上がる。

## Knowledge Library 向け要点

- Mobileで高品質を狙うとき、すべてを同じpipelineに統一せず **背景Deferred / Character Forward / heavy transparent quarter-res** のhybridが強い。
- Tile memoryは「まとめれば必ず高速」ではない。SubPass overheadとattachment bit budgetを見る。
- GBufferをstage間で別用途に再利用してmemory footprintを抑える。
- SSRの苦手なCharacterを意図的にtrace sceneから外しPlanar Reflectionへ役割分担する発想が実践的。
- 高cost effectをdownscaleし、TAA→FSRで戻すためには「noiseを残さない」ことが重要。
- Mobile renderingではalgorithmだけでなくdevice/driver固有bugへの防御が不可欠。

---

## Knowledge Notes — 検証チェック

- [ ] 原資料の数値を採用する前に、対象GPU / 解像度 / quality preset / frame conditionを確認したか
- [ ] 自分のengineへ移植する際、API・rendering architecture・memory modelの差を洗い出したか
- [ ] 平均ケースだけでなくworst case、camera cut、dynamic object増加、overdraw増加などを計測したか
- [ ] GPU timeだけでなくVRAM、bandwidth、CPU setup、shader occupancy / register pressureも確認したか
- [ ] 画質改善とperformance改善を同時に変更せず、A/B比較できる状態にしたか

### Knowledge化するときに残すべき情報

- **採用理由**: なぜ他方式ではなくこの方式を選んだか
- **捨てた案**: 何が遅かった／壊れた／運用しづらかったか
- **性能値**: GPU・resolution・quality・scene条件をセットで記録
- **制約**: 対応surface、platform、temporal dependency、memory上限
- **再現方法**: debug view、capture point、test scene、比較基準
