# 学園アイドルマスターにおけるモバイルの性能を限界まで引き出すレンダリングパイプライン

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Unity, URP, MobileRendering, TileBasedDeferred, Forward, ForwardPlus, SSR, PlanarReflection, TAA, FSR, Decal, Optimization, GakuenIdolmaster, CEDEC
level: production / rendering architecture / optimization
engine: Unity 2022.3.21f1 / URP 14.0.10 / custom mobile pipeline
source_format: PDF
language: ja (technical identifiers preserved in English)
source_scope: CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf, 69 pages
coverage_status: full_primary_pdf
-->

> **Knowledge Note V2**: CEDEC 2024でQualiArts 渡邉俊光氏が公開した『学園アイドルマスター』のモバイル向けRendering Pipelineを、単なる機能一覧ではなく、**なぜ背景をDeferred、CharacterをForward、高負荷Transparentを1/4 resolutionへ分けたのか**、Tile Memory / GBuffer / Reflection / Lighting / TAA / FSR / Device-specific failureまで追えるよう再構成した日本語技術資料です。

## この資料で分かること

- Unity 2022.3 / URP 14上で、Android Vulkan・iOS Metal向けに独自Rendering Pipelineを構築したProduction事例。
- 「画面情報量を増やす」「リアルタイムRenderingの違和感を減らす」「幅広い端末で動かす」という相反しやすい要求を、Hybrid Pipelineで分離した設計。
- Tile-based Deferred Renderingで、RenderPass / SubPass / Memoryless Attachment / Tile Memoryを使うときの**256 bit attachment budget**とSubPass cost。
- Opaque BackgroundをDeferred、CharacterをForward、TransparentをForward系へ分けた理由と、CharacterでDeferred / Forward+を捨てたDecision Trail。
- `DepthID`、Shadow/Occlusion/Reflection、GBufferを役割別に再利用し、Stage間でAttachmentを別用途へ転用するMemory設計。
- PBR全Parameterへ作用するGBuffer Decalと、Texture容量節約を両立する考え方。
- Environment Emissionを起点にPlanar Reflection / SSR / Reflection Probeを統合するReflection Pipeline。
- CharacterをSSR trace対象から除外してFailure probabilityを下げ、Planar Reflectionで役割分担する実装判断。
- Unity TAAへ`ExcludeTAA` / `NoJitter` flagを追加し、発光・鏡とTemporal accumulationを共存させる方法。
- FSR Upscalingを有効にするには、FXAAではなく**十分に柔らかくNoiseの少ないTAA input**が重要だったというProduction知見。
- Scene内約280 Lightsを、画面内32 Lights・重なり4程度を目標に管理し、Monitor textureとDecal Lightを連動させるLighting設計。
- Mobile RenderingでAlgorithmだけでは解けない、GPU / Driver / OS / Unity実装由来の機種依存Failureへの対応。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| pp.1-6 | タイトル、製品、Agenda | 基本情報 |
| pp.7-13 | 実行環境、品質方針、Internal Resolution、Tile-based Deferred、Pipeline概要 | 要件 / Tile Memory / Pipeline Architecture |
| pp.14-20 | 全Feature Flow、DepthID、Shadow / AO / Reflection統合 | Shared Buffer / Early Pipeline |
| pp.21-29 | GBuffer Layout、Geometry、Decal、Environment Emission、Actor Forward、Emission | GBuffer / Decal / Background Deferred / Character Forward |
| pp.30-35 | Downscale Transparent、TAA、FXAA比較 | Low-resolution Transparent / Temporal AA |
| pp.36-51 | SSR、Hi-Z、Trace failure、Character除外、Planar Reflection、Reflection Resolve | Reflection Pipeline / Failure / Decision |
| pp.52-62 | Unity Light配置、Monitor、Emission mesh、Point / Capsule / Area Decal Light | Lighting / Monitor System |
| pp.63-65 | iOS / Androidの機種依存問題 | Failure Mode / Device Matrix |
| pp.66-68 | まとめ | Production conclusions |
| p.69 | Character Forward採用理由、FSR tuning | Rejected alternatives / FSR decision |

## 情報境界

- **Primary Source**: Google Drive上の69ページPDFをraw取得し、全ページのtext layerを抽出して確認した。
- Sourceの実行環境は**Unity 2022.3.21f1 / URP 14.0.10**。講演中にURP17 / RenderGraphへの言及はあるが、本文のProduction実装がURP17であるという意味ではない。
- 本NoteではSourceに存在するUnity / Shader code、Buffer format、Light数、Platform issueを保持するが、Unity 6 / URP 17へどう移植するかは別Knowledge Productの責務とし、ここでは推測しない。
- Device-specific issueはSlide上の事例を保持する。OS / Driver / Unity versionの更新で現在は解消している可能性があるため、恒久的なHardware特性とは扱わない。
- Sourceは各PassのGPU msを公開していない。したがって「Deferredが何ms速い」等の数値を補完していない。性能判断はAttachment bit budget、resolution、light count、pass構成等のSource Factに限定する。
- ReflectionやDecalのVisual qualityは『学園アイドルマスター』のArt directionを前提に評価されている。他Styleへそのまま一般化しない。

## 1. 基本情報 / Production Environment

リリース時点の環境:

- Unity **2022.3.21f1**
- Universal Render Pipeline **14.0.10**
- Android: Vulkan
- iOS: Metal / iOS GPU Family 4
- Character: 1体約**6万polygon**
- Scene: 約**100万polygon**

この規模をMobileで成立させるため、単純にPolygon数だけ削るのではなく、Rendering Pipeline側で「高品質処理をどこへ残し、どこを低解像度化するか」を明確に分けている。

## 2. Requirements - 何を優先したRendering Pipelineか

Sourceの実装方針は、単なるFPS最大化ではない。

### 現実と同じLightingを行いたい

背景LightingにはDeferredを採用し、Material情報をGBufferへ保持して複数Lighting / Reflection / Decalを後段で組み合わせる。

### 画面の情報量を増やしたい

- PBR全要素を扱えるDecal
- 可能な限り直接光Reflection
- 高品質AA
- Noise低減
- 高品質Post Effect

を積極的に入れる。

### 幅広い端末で動かしたい

Geometry countは最低端末へ合わせつつ、GPU負荷の高い処理は**Internal Resolutionを下げる**。

Sourceの方針:

- 高負荷3D: resolutionを落としてFSRでUpscale
- さらに高負荷な処理: **1/4 resolution**で描画してUpscale

つまりQuality featureを削るより、**Spatial resolutionを処理ごとに交換する**ことでFeature自体を残す方向。

## 3. Decision - 一枚岩のPipelineではなくHybridへ分割する

最終構成の中心:

- Opaque Background: **Deferred**
- Transparent: **Forward系**
- Character: **Forward**
- Heavy Transparent: **1/4 resolution + upscale**

この分割は「ForwardとDeferredどちらが優れているか」という比較ではない。

各Content classで必要なBuffer数・Light数・Transparency・Motion Vector・Reflectionが違うため、**同じPipelineへ全Objectを押し込むこと自体を避けている**。

![学園アイドルマスターのRendering Pipeline / Feature overview（page 15）](./images/gakumas__015_ja.svg)

*図: 学園アイドルマスターのRendering Pipeline / Feature overview（page 15） — **原資料の技術内容を基に日本語で再構成***

SourceのFeature群:

- Main Light Shadow
- Additive Light Shadow
- Actor Shadow
- Screen Shadow
- DepthID
- Geometry
- Decal
- GTAO / Capsule AO
- SSR / Planar Reflection
- Indirect Reflection
- Actor
- Actor Decal
- Full Transparent
- Downscale Transparent
- TAA
- Bokeh DOF
- Motion Blur
- Bloom
- Distortion
- FSR Upscaling
- Diffusion
- UI

重要なのはFeature数の多さより、**Bufferの寿命を跨いで再利用しながら順番を組み替えていること**。

## 4. Technical Detail - Tile-Based Deferred Rendering

Mobile GPUではFrame Buffer全体を外部Memoryへ頻繁にStore / Loadするより、ScreenをTileへ分け、高速なTile Memory内で複数処理を完結させる方が有利な場合がある。

Unity用語でSourceが整理している概念:

- 結合Pass: `RenderPass`
- 個別Pass: `SubPass`
- 描画Target: `Attachments`
- Framebuffer input: `LOAD_FRAMEBUFFER_INPUT`
- Tile Memoryだけに存在できる: `Memoryless Attachment`

### Tile Memoryは「まとめれば必ず速い」ではない

Sourceの注意点:

1. 隣Pixel情報を取得できないため、DistortionのようなNeighbor samplingはTile inputだけでは成立しない。
2. Mobileでは描画Targetの合計Memoryを**256 bit以内**へ抑える。
3. SubPass切替にもかなりのcostがあるため、少ない方が良い。
4. 無理に1 RenderPassへまとめるより、RenderPassを分割してTexture sampleした方が速い場合もある。

つまりTile architectureを使う際のGoalは「Pass数0」ではなく、**Tile内に置く価値があるIntermediateだけをMemorylessにし、SubPass overheadとExternal bandwidthを比較すること**。

SourceではURP14の`NativeRenderPass`について扱いづらさを指摘し、URP17ではRenderGraphで実装しやすくなると補足している。

## 5. Resource Budget - 256 bit Attachment制約

Mobile側で重要なのがAttachment bit budget。

Sourceは合計**256 bit以内**を目安としている。

これはGBufferをDesktop Deferredの感覚で無制限に増やせないことを意味する。

さらに古いGPUではMRT数自体が少ないケースがあり、Sourceには最大Multiple Render Targetが4枚のためDeferredが成立しない端末例もある。

そのためPipelineは、

- MemorylessにできるBuffer
- 後段まで必要なBuffer
- Stageが終わったら別用途へ再利用できるBuffer

を明確に分けている。

## 6. DepthID - 複数Effectへ共通入力を作る

`DepthID`はSSR / GTAO / Decalへ使う共通Buffer。

Format:

`R8G8B8A8_UNorm`

Layout:

- RGB: Face Normal
- A: MaterialID / SSR Mask

Normal Map込みのShading Normalではなく**Face Normal**を格納する理由:

- Ray March Noiseを減らす
- Shaderを簡略化してcostを下げる
- SSR threshold / Material classificationを共通化する

SourceのSSR MaskはSmoothness threshold以上をMaterialID側で識別する。

Normalを「見た目の最終Normal」と「Geometry trace用Normal」で分離していることがポイント。

## 7. Shadow / Occlusion / Reflectionを同じRenderPassへ寄せる

負荷の高い:

- Main Light Shadow
- GTAO
- Capsule AO
- SSR Trace
- Planar trace情報

を近いStageで解決する。

SourceではReflection用IntermediateとしてMemorylessな`Trace Buffer`も使う。

代表Buffer:

### Reflection Buffer

`R16G16B16A16_SFloat`

- RGB: Reflection
- A: Reflection Weight

### Shadow And Occlusion

`R8G8_UNorm`

- Main Light Shadow
- GTAO / Capsule AO

高精度Colorを全部GBufferへ残すのではなく、Shadow / Occlusionは小Formatへまとめ、Reflectionは別精度へ分ける。

## 8. GBuffer Data Structure

SourceのLayout:

| Buffer | Format | 主内容 | Lifetime |
|---|---|---|---|
| GBuffer 0 | `R8G8B8A8_SRGB` | Albedo + MainShadow / ShadowMask R | Memoryless |
| GBuffer 1 | `R8G8B8A8_UNorm` | Metallic / Occlusion / Smoothness / ShadowMask GBA | Memoryless |
| GBuffer 2 | `R16G16B16A16_SFloat` | Normal + MaterialID | 後段再利用 |
| GBuffer 3 | `B10G11R11_UFloatPack32` | Environment Emission | Lighting後も利用 |
| GBuffer 4 | `B10G11R11_UFloatPack32` | GI | 後段再利用 |

Geometry Passでは:

- Albedo
- Metallic
- Occlusion
- Smoothness
- Normal
- Emission
- Baked Lightmap / LightProbe結果

を出す。

Additive Light用ShadowMaskはDitherを使って8 bitへpackしている。

ここは「理想的に綺麗なGBuffer」ではなく、**Mobile bit budget内でPBR / GI / ShadowMaskを詰めるProduction data layout**。

## 9. GBuffer Decal - DBufferではなくPBR全Parameterを書き換える

SourceがDecalへ強くこだわる理由は、単なる汚れTextureではなく、画面の情報量を増やすため。

特徴:

- Albedo / EmissionだけのBlendではない
- PBRの全表現を再現可能
- Decalが無い場合は追加負荷が0に近い
- 下地TextureへDetailを焼き込む必要を減らし、Texture容量を節約できる

DBuffer方式のようにDecal用Bufferを常時保持するより、既存GBufferへ必要なときだけ作用させることでMobile Resource Budgetに合わせる。

## 10. Background Deferred / Environment Emission

BackgroundはCharacterを含めず先にLightingする。

![Background / Environment Emission のDeferred構成（page 26）](./images/gakumas__026_ja.svg)

*図: Background / Environment Emission のDeferred構成（page 26） — **原資料の技術内容を基に日本語で再構成***

Flow:

1. Background GeometryでGBuffer生成
2. GBuffer Decal適用
3. Background Lighting
4. Environment Emissionへ書き込み
5. Decal適用済みBufferを使ってReflection生成
6. Planar Reflection / SSR / Reflection Probeを合成
7. Stencilを利用してDeferred Lighting

`GBuffer 3 B10G11R11_UFloatPack32`をEnvironment Emissionへ使う。

ReflectionをGeometry前に別Systemとして作るのではなく、**Decalを含んだ背景のLighting結果をReflection側へ渡す**ことで見た目の整合を取る。

## 11. Rejected Alternative / CharacterをDeferredにしなかった理由

Source p.69で明示されるDecision Trail:

1. 最初はCharacterもDeferredで実装。
2. しかし**GBufferが足りなくなった**。
3. Forward+へ変更。
4. Forward+は**負荷が高すぎて実用的ではなかった**。
5. 最終的にPlain Forwardへし、さらにLight数を制限して高速化。

これは非常に重要なProduction事例。

Characterは見た目上高品質だからDeferred、という一律判断ではなく、Character固有のMaterial / Motion / Effect requirementでGBuffer pressureが増えたため、**Resource constraintを理由にPipelineを変えている**。

## 12. Actor Forward - 終了したGBufferを別用途へ再利用

Background Deferredが終わった後、CharacterをForward描画。

ここでGBufferの意味を切り替える。

### GBuffer 2

`R16G16B16A16_SFloat`

- RG: Motion Vector
- B: Depth
- A: MaterialID

### GBuffer 4

`B10G11R11_UFloatPack32`

- RGB: Actor Emission / Final output用途

Background段階で必要だったNormal / GIがCharacter段階では不要になったため、**同じPhysical Attachmentを別Semanticへ再利用**している。

このLifetime設計がMobile Memory削減へ直結する。

## 13. Full-resolution Emission / Actor Decal

High resolutionが必要なTransparent / Emission系:

- Character用Decal（青ざめ、チーク等）
- Depth Fog
- Sphere Fog
- High-resolution transparent mesh

はFull-resolution側へ残す。

つまりTransparentを全部Downscaleするわけではない。

Visual importance / Edge sharpness / Character face expressionなど、Resolutionが必要なものは別Pathに残す。

## 14. Downscale Transparent - Heavy Effectだけ1/4へ落とす

1/4 resolutionで描画する代表:

- 高負荷Particle
- Lens Flare
- Volume Light

その後Upscaleして合成。

ここでも分類軸は「Transparentかどうか」だけではなく、**高解像度が必要か / Fillrateが重いか**。

Character skin / face関係の透明表現と、大面積VFXを別resolutionへ分けている。

## 15. Technical Detail - TAAへMaterial flagを統合する

UnityのTAA（Variance Clipping）をベースに利用。

追加Requirement:

- 発光がHistoryで溶けるObjectをTAAから除外
- Mirror等ではCamera jitter自体を使わない
- Motion / Depth / Material flagを追加Bufferなしで取得したい

そこでActor stageで再利用したGBuffer2から:

- Motion Vector
- Depth
- MaterialID

を取得する。

Source code:

```hlsl
half4 depth4 = GATHER_BLUE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv);
half2 velocity = -SAMPLE_TEXTURE2D(_GBuffer2, sampler_LinearClamp, uv).xy;
half materialID = SAMPLE_TEXTURE2D(_GBuffer2, sampler_PointClamp, uv).w;

// bit 1: ExcludeTAA
// bit 2: NoJitter
if (((uint)materialID & 6u) > 0u)
{
    return ((uint)materialID >> 2 & 1u)
        ? half4(colorCenter, 1.0h)
        : nonJitterColor;
}
```

TAAをPost Effectとして孤立させず、**Material classificationをRendering Pipelineの共通Dataとして渡す**。

## 16. Failure Mode - Temporal AAがEmission / Mirrorを壊す

TAAはJaggyを減らしFSR inputを作るうえで重要だが、全Pixelへ同じHistory ruleを適用すると:

- EmissionがHistoryへ溶ける
- Mirror / Planar Reflectionのjitterと不整合になる

そこで`ExcludeTAA` / `NoJitter`をMaterialID bitへ持たせる。

これはTemporal algorithmのParameter tuningではなく、**Content semanticsでTemporal pathを分岐**する解決。

## 17. Reflection Pipeline - SSRを画面情報量の中心Featureへする

SourceではSSRを「画面の情報量を増やす手段として一番力を入れて実装」と説明する。

![Screen Space Reflection の構成（page 37）](./images/gakumas__037_ja.svg)

*図: Screen Space Reflection の構成（page 37） — **原資料の技術内容を基に日本語で再構成***

Basic SSR:

1. Normal / DepthからWorld Positionを復元
2. Reflection Vectorを算出
3. Vector方向へDepth intersectionをfor loopで探索
4. HitしたUVから**1 frame前のColor**を取得

Live StageのようにLighting / Monitor内容がリアルタイムに変わるSceneでは、Static Reflection Probeだけより情報量を増やしやすい。

## 18. SSR Trade-off

### 長所

- 画面内の最終Lighting結果を反映できる
- Scene Geometry complexityに対して比較的一定のScreen-space cost
- Dynamic Stage表現と相性が良い

### 短所

- Off-screen Pixelは取得不能
- Occluderで隠れたPixelを取得不能
- Complex NormalでTrace hit位置がずれる
- High resolutionではnaiveなDepth step数が増える

SourceはこのFailureを隠さず、Planar Reflectionとの役割分担へ進む。

## 19. Hi-Z SSR - Resolution依存を下げる

High-resolution TraceではHi-Z Depthを使う。

- HDRP実装を参考に移植
- Compute Shader / RandomWriteを利用

Hierarchical Depthを使い、遠いEmpty rangeを大きくskipすることでFull-resolutionで単純1 Pixel stepするよりresolution依存を弱める。

## 20. Failure Mode - CharacterがSSR Traceを壊す

Trace failureが増える条件:

- Target Pixelが画面外
- Occluderがありloop回数内で到達しない
- Characterのような複雑GeometryがRay pathへ入る

Sourceの解決は大胆で、**SSR用TextureからCharacterを除外**する。

結果:

- Floorの黒いTrace failure領域を改善
- Character自身はSSRへ映らなくなる

つまりSSRだけで全Reflectionを正しくするのではなく、苦手なObject classを外してPlanar Reflectionへ任せる。

## 21. Decision - Planar Reflection + SSR + Reflection Probeを統合

### Planar Reflection

Characterと一部Emission Meshだけを軽量Forwardで反転描画。

- RGB: Reflection Color
- A: Planar Reflection Mask

Monitor等のEmission Meshを画面外でもReflectionへ映すため、一部発光Meshも含める。

### SSR Trace

- Planar Reflection済み領域をskip
- Smoothnessが低い領域をskip
- RG: Trace UV
- B: SSR Weight

### Resolve

```hlsl
half4 trace = LOAD_FRAMEBUFFER_INPUT(0, input.positionCS.xy);

// Planar Reflectionがある場合は優先
if (trace.a > 0.0h)
    return trace;

// SSRが無ければ破棄
if (trace.z < 0.001h)
    discard;

return ResolveSSR(data, _LitColorTexture, sampler_LinearClamp);
```

最終的に:

1. Planar Reflection
2. SSR
3. Reflection Probe

をComplementaryに使う。

「物理的に1つのReflection Algorithmへ統一」ではなく、**Screen-spaceの穴をPlanar / Probeで補うHybrid**。

## 22. Reflection Distortion - Face NormalとNormal Mapを分離して使う

SSR Trace自体はFace Normalで安定させる一方、Final Reflectionを完全にFlatにするとMaterial detailが消える。

そこでHigh-resolutionで、Face NormalとBump Normalとの差をPseudo UV offsetへ変換。

```hlsl
half3 faceNormalWS = SampleSceneNormals(normalizedScreenSpaceUV);
half3 faceNormalVS = mul(faceNormalWS, (half3x3)UNITY_MATRIX_I_V);
half3 normalVS = mul(normalWS, (half3x3)UNITY_MATRIX_I_V);

float2 offset =
    (normalVS - faceNormalVS).xz * float2(0.1, -0.1);
```

TraceのRobustnessはFace Normal、見た目の細かい歪みはNormal Map、という責務分離。

## 23. Lighting Architecture - Scene 280 Lightsを直接全部評価しない

Source Sceneには約**280 Lights**存在。

運用Rule:

- Screen内のUnity Light: **32個まで**
- Light overlap: **4個程度を目標**
- DebugでLight数を可視化

Sourceでは`LightCookieManager`が32個以上で描画Bugを起こす注意も記載。

多数Lightを置けることと、1 Pixelが多数Lightを評価することを分け、Overlapを制作Ruleで制限する。

## 24. Monitor System - VisualとLightingを同一Textureで駆動

背景Monitor / Emission MeshのColorを専用Systemで制御。

1. Dedicated CameraでUIを撮影
2. HDR Textureへ出力
3. Emission MeshがTextureをsample
4. Decal Lightも同じMonitor Textureをsample

HDRなのでUI側でEmission量まで制御できる。

Visual displayと周囲Lightingが同じSource Textureを見るため、色合わせのManual duplicate parameterを減らせる。

## 25. Decal Light - 110 Lights級をInstancingで描く

Source例では約**110個**のDecal Light。

Unity Lightと同等のLighting calculationから不要部分を削った専用Lightとして説明される。

種類:

### Point

Monitor Textureの1点をsampleし、Point Light相当。

### Capsule

Line Segmentから放射状にLighting。Monitor TextureをLineとしてsample。

### Area

Surfaceから台形状にLighting。Monitor TextureをAreaとしてsample。

Emission Meshと同じUV / Texture sourceを使えるため、Monitor表示と照明を同期しやすい。

DrawはInstancingでまとめる。

## 26. Performance / Resource Budget

SourceにはPassごとのGPU msは無い。その代わり、Production performanceを決める具体的なBudgetが複数示される。

| Budget / Scale | Source値 |
|---|---:|
| Character polygon | 約60K / character |
| Scene polygon | 約1M |
| Tile attachment budget | 256 bit以内 |
| Unity Lights in screen | 32程度まで |
| Light overlap target | 4程度 |
| Decal Lights example | 約110 |
| Heavy transparent | 1/4 resolution |
| Internal 3D | reduced resolution + FSR |

ここでの最適化は「1つのAlgorithmを数ms削る」より、

- Attachment bit
- Light overlap
- Resolution
- Buffer lifetime
- Full-res / quarter-res classification

をArchitecture levelで制御している。

## 27. FSR - Upscalerだけ入れても効かない

SourceのFSR知見:

- AMD FidelityFX Super ResolutionのUltra Quality / Quality / Balanced / Performanceに沿ってScaleを調整すると効果的。
- **十分なAAが事前に必要**。
- FXAAへ掛けてもほぼ効果がない。
- 高品質TAAをInputにすると非常に高い効果。
- NoiseやJaggyが残ると、それもUpscaleで強調される。

したがってPipelineは:

```text
Low-resolution 3D
      ↓
High-quality TAAで柔らかく安定化
      ↓
FSR Upscaling
```

という順序が重要。

FSRは「解像度不足を魔法のように復元する」のではなく、**Temporal / Anti-Aliased input qualityに依存する**。

## 28. Failure Mode - iOS / Android固有問題

SourceはRendering技術だけでなく、実機で遭遇したFailureを多数残している。

### iOS側で挙げられた例

- Reflection Probe Atlas拡張時のClear failure
- ShaderVariantCollectionによる大量Memory使用
- A14 / iPhone12世代で範囲外Accessに厳しい挙動
- Unity Forward+周辺のout-of-range由来Bug
- Screen rotation / DPI Factor関連Crash
- 同一`GraphicsBuffer`へ複数回`SetData`したときのBuffer生成問題
- Older iOS GPUでTile Memory最大256 bit、32-bit HDRが64-bit扱いになる注意

### Android側で挙げられた例

- `x == 0`の比較が期待通りにならずthreshold比較へ変更した事例
- Android 14のbit shift issue
- 一部`half` multiplicationでprecision不足により値が壊れる事例
- Older GPUで最大MRT 4枚となりDeferred不可
- OS updateで修正されたFrame skip issue
- Vulkan Driver問題によりUnity側で起動拒否される端末例

これらをSourceは「機種依存問題」として扱う。

重要なのは、Mobile PipelineをShader modelだけで設計せず、**Device / OS / Driver / Unity runtimeの組合せをValidation Matrixへ含めること**。

## 29. Device Decision - Snapdragonだけ見て終わらない

Source summaryでの運用的な注意:

- Snapdragon端末は比較的安定していた
- PixelはPixel 6以降を継続Checkした方がよい
- iOSはiPhone 12世代で挙動差があるため継続Checkした方がよい

これは現在の全端末へ恒久的に適用するRuleではないが、**「代表GPU 1台で通ったからMobile対応完了」としない**というProduction lessonとして重要。

## 30. Validation / Reproduction

このPipelineを検証・移植するときは、Desktop Editorだけで判断せず、Sourceの設計軸を分けて確認する。

### Tile / Attachment validation

1. 各RenderPass / SubPassのAttachment formatをbit換算する。
2. Tile Memory合計がtarget device上限を超えないか確認する。
3. MemorylessにしたBufferが後段で本当に不要か確認する。
4. SubPass統合前後でGPU captureし、Store / LoadとSubPass overheadを比較する。

### GBuffer lifetime validation

1. Background Deferred終了時点で不要なSemanticを洗い出す。
2. Actor stageでGBuffer2 / GBuffer4を別用途に再利用する。
3. TAAまでMotion / Depth / MaterialIDが保持されることを確認する。

### Reflection failure test

1. Off-screen reflection targetを作る。
2. CharacterをRay pathへ挟む。
3. Complex Normal Mapを配置する。
4. SSR-only / Character除外 / Planar+SSR+Probeを比較する。
5. Floor上のblack gap / missing traceを観察する。

### TAA / FSR validation

1. Emission objectを高速移動させる。
2. `ExcludeTAA`有無を比較。
3. Mirrorで`NoJitter`有無を比較。
4. FXAA→FSRとTAA→FSRを同一Internal Resolutionで比較。
5. Noise / JaggyがUpscaleで強調されないか確認する。

### Device Matrix

最低でも:

- iOS世代差
- Pixel系
- Snapdragon系
- 古いMRT制限GPU

を含め、Shader precision / Buffer access / rotation / driver crashを別testにする。

## 31. Decision Trail

```text
Mobileでも画面情報量を増やしたい
    ↓
Backgroundは多数Lighting / Decal / Reflectionが必要
    ↓
Background = Deferred
    ↓
Tile Memoryを使うが256bit / SubPass costを守る
    ↓
CharacterもDeferredで開始
    ↓
GBuffer不足
    ↓
Forward+へ変更
    ↓
Costが高すぎる
    ↓
Character = Light数制限したForward
    ↓
終了済みGBufferをMotion / Depth / MaterialID / Emissionへ再利用
    ↓
Heavy Transparentは1/4 resolution
    ↓
TAAでTemporal stabilityを作る
    ↓
FSRでInternal Resolutionを戻す
    ↓
SSR単独ではCharacter / off-screenで破綻
    ↓
CharacterをSSRから除外
    ↓
Planar + SSR + Reflection Probeで役割分担
    ↓
Device / Driver固有Failureを継続Validation
```

## 32. Production Trade-offのまとめ

このPipelineは「Deferredを使えばMobileで高品質になる」という資料ではない。

むしろSource全体から見えるのは、**FeatureごとにHardware制約とVisual requirementを照合し、同じResourceを時間方向へ使い回す**考え方。

- Background: Deferredで情報量を最大化
- Character: ForwardでGBuffer pressure / Light costを制御
- Heavy VFX: Resolutionを犠牲にFeatureを残す
- TAA: Temporal stabilityとFSR input生成
- SSR: Dynamic informationを増やす
- Planar: SSRのCharacter / off-screen failureを補完
- Probe: 残りをFallback
- Decal Light: Monitor表示とLightingを同期
- Device Matrix: Algorithm外のFailureをProduction qualityへ含める

「1 Rendering Pathで全てを統一する」より、**異なるfailure domainを持つ複数Pathを意図的に組み合わせる**ことが、この事例の中心的なArchitecture lessonである。

## Knowledge Notes — 検証チェック

- [ ] Source値を使う場合、Unity 2022.3.21f1 / URP14 / Android Vulkan / iOS Metalという環境を併記したか。
- [ ] Tile Memory / MRT制約をDesktop GPUの感覚で判断せず、Target deviceのattachment bit budgetを確認したか。
- [ ] RenderPass統合がSubPass overhead増になっていないかGPU captureで比較したか。
- [ ] CharacterをDeferred / Forward+ / Forwardで比較するとき、GBuffer pressureとLight countを別々に記録したか。
- [ ] Full-resolution Transparentと1/4 TransparentをVisual importanceで分類したか。
- [ ] SSR failureをCharacter / off-screen / complex normalのtest sceneで再現したか。
- [ ] TAA Exclude / NoJitter flagがEmission / Mirrorへ正しく伝播しているか。
- [ ] FSRへ入れる前のAA / Noise qualityを固定して比較したか。
- [ ] iOS / Pixel / Snapdragon / older GPUを同じDevice Matrixで継続検証したか。
