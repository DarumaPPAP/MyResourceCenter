# 「学園アイドルマスター」におけるモバイルRendering Pipeline

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
source_format: PDF
source_scope: full (pages 1-69)
coverage_status: complete
language: ja
-->

## この資料で分かること

- Tile-based GPUの高速なtile memoryを使いつつ、render target合計、SubPass切替、隣接pixel非参照という制約からRenderPass境界を決める方法。
- Opaque backgroundをDeferred、characterをForward、transparentをfull / 1/4 resolutionへ分けるHybrid Rendering Pipelineの考え方。
- DepthID、GBuffer、Memoryless attachmentをpassの寿命に合わせて再利用し、mobileのbandwidth / storageを抑える方法。
- PBR decal、Hi-Z SSR、Planar Reflection、Reflection Probeを、単独機能ではなく「画面の情報量を上げる」一つの設計へ束ねる方法。
- CharacterをDeferred → Forward+ → light数制限付きForwardと移し替えたDecision Trail。
- TAAを単なるAAではなく、FSRへ渡すimage quality contractとして扱う理由。
- UIから生成したHDR Monitor textureを、emission meshと約110個規模のdecal lightへ共有するlighting system。
- API仕様だけでは拾えないiOS / Android端末固有のfailureと、継続的なdevice testの必要性。

## 設計の主題 — 高価な機能を一律に適用しない

この講演の中心は、「mobileでDeferred Rendering、反射、TAA、FSRを動かした」という機能一覧ではない。画面の情報量を増やすために高価な機能を採用しつつ、**どのpixelを、どのresolutionで、どのlighting pathへ流し、どのbufferをいつまで保持するか**を細かく分けたことにある。

Release時点のSource条件は次の通り（page 8）。

| 項目 | Source条件 |
|---|---|
| Engine | Unity 2022.3.21f1 |
| Rendering Pipeline | Universal Render Pipeline 14.0.10 |
| Android | Vulkan |
| iOS | Metal / iOS GPU Family 4 |
| Character geometry | 1 characterあたり60,000 polygons |
| Scene geometry | 1,000,000 polygons |

実装方針は、現実と同じlightingを狙うDeferred Lighting、PBR全体へ作用できるdecal、可能な限りの直接光反射、高品質AA / post effectである。一方で「解像度は落ちるが幅広い端末で動作」を明示している。これは後段の全判断を結ぶ制約である。

## 設計入力 — モバイルの限界を機能割当へ変える

Sourceはgeometry、3D rendering、さらに高負荷なeffectを同じ尺度で扱わない（pages 9–10）。

| Workload | 採用policy | 保持するもの |
|---|---|---|
| Polygon数 | 最低端末へ合わせて制限 | Geometry workloadの上限 |
| 高負荷な3D | 解像度を下げ、FSRでupscale | 主要なscene / character表現 |
| さらに高負荷な処理 | 1/4 resolutionで描画してupscale | Particle、lens flare、volumetric light |
| 高解像度が必要な透明 | Full-resolution path | Character decal、DepthFog、SphereFog等 |

Sourceは3D本体の具体的なscale factorや、各pathのframe-time総計を示していない。したがって「常に何%速い」とは一般化できない。ここで確定できるのは、**content typeごとにresolution policyを分けた**ことまでである。

## Tile-based Deferred — タイル内に残すものを選ぶ

Tile-based GPUでは画面をtileへ分割し、外部textureより高速なtile memoryで処理する。Unity側の用語では、結合単位がRenderPass、個別stageがSubPass、描画targetがAttachments、SubPassからの読み出しがLOAD_FRAMEBUFFER_INPUTである。

![Tile-based RenderPassのdata flow](./images/gakumas__tile_renderpass_reconstructed_ja.svg)

*原資料 pages 11–12 の技術内容を基に日本語で再構成。*

重要なのは、「一つのRenderPassへまとめれば速い」という単純な規則ではないことだ。

- Framebuffer inputでは隣接pixelを読めないため、distortionのような処理は同じ仕組みへ押し込めない。
- Mobileではrender target合計を**256 bit以内**へ抑える。
- SubPass切替にも大きなcostがあるため、数を増やしすぎない。
- 無理に一つのRenderPassへ統合するより、分割してtexture sampleした方が速い場合もある。
- SourceはURP 14のNativeRenderPassを「使用しない方がいい」とし、URP 17ではRenderGraphにより実装しやすくなったと説明する。これは講演時点のSource記述で、現在のURP一般への推奨へ拡張しない。

つまり最適化対象はpass数だけではなく、**外部memory round-trip、attachment bit budget、SubPass switch、必要なsampling範囲**の積である。

## Hybrid Rendering Pipeline — 一つの方式へ統一しない

Sourceの全体像は、不透明物をDeferred、透明物をForward+、characterをForwardで描き、反射・AO・decal・postを順に接続する（pages 13–15）。

![Hybrid Rendering Pipeline](./images/gakumas__015_ja.svg)

*原資料 page 15 のpass orderを主要phaseへ削減して日本語で再構成。Source slide renderはprovenance assetとして別途保持。*

大きなphaseへまとめると、次の順序になる。

1. Main / additive / actor shadowとDepthIDを作る。
2. Screen shadow、GTAO、Capsule AO、Planar Reflection、SSR traceを解く。
3. Background geometryへPBR decalを適用し、full planar / indirect reflectionとDeferred Lightingを解決する。
4. CharacterをForwardで描き、motion vector、actor decal、full-resolution transparentを加える。
5. Heavy transparentとdistortionをdownscale pathで描き、upscaleして合成する。
6. TAA、Bokeh DOF、Motion Blur、Bloom、FSR Upscaling、Diffusion、UIへ進む。

ここで「Deferred / Forwardのどちらが優れているか」は問いになっていない。BackgroundはGBufferを活かし、characterはGBuffer容量とlight costを避け、transparentは必要なresolutionで分岐する。**対象ごとの制約を異なるpathで受けること**がPipelineの設計である。

## DepthID / GBuffer — Bufferをpassの寿命に合わせて再利用する

### DepthIDを共有geometry inputにする

DepthIDはR8G8B8A8_UNormで、RGBへnormal mapを含まないface normal、AへMaterialID（SSR maskを含む）を格納する（page 17）。

このface normalはSSR、GTAO、decalへ共通利用される。Normal-mapの細かな変化をray-march geometryへ直接入れず、trace noiseとshader complexityを抑える。後段でnormal-mapとの差をreflection distortionへ戻すため、「normalを捨てた」のではなく**用途ごとにnormalの粒度を分けた**と理解できる。

### Shadow / Occlusion / Reflectionを同じRenderPassへ束ねる

Pages 19–20では、高負荷なshadow / SSAO、足元用Capsule AO、SSRを同じRenderPassで実行する。

| Buffer | Format | Channel用途 |
|---|---|---|
| Trace Buffer（Memoryless） | R16G16B16A16_SFloat | Planar trace XY、trace weight、planar weight |
| Reflection Buffer | R16G16B16A16_SFloat | RGB reflection、A reflection weight |
| Shadow And Occlusion | R8G8_UNorm | Main Light Shadow、GTAO / Capsule AO |

Traceの途中dataをMemorylessへ置き、外部memoryへ残す結果をReflection / Shadow-Occlusionへ絞る。

### GBuffer Layout

| Buffer | Format | Source上のpayload |
|---|---|---|
| GBuffer 0（Memoryless） | R8G8B8A8_SRGB | RGB Albedo、A MainShadow + ShadowMask R |
| GBuffer 1（Memoryless） | R8G8B8A8_UNorm | Metallic、Occlusion、Smoothness、ShadowMask GBA（3:3:2） |
| GBuffer 2 | R16G16B16A16_SFloat | RGB Normal、A MaterialID |
| GBuffer 3 | B10G11R11_UFloatPack32 | Environment Emission |
| GBuffer 4 | B10G11R11_UFloatPack32 | GI |

Geometry passはAlbedo / Metallic / Occlusion / Smoothnessだけでなく、計算済みlightmap / LightProbeをGI bufferへ出す。Additive-lightのShadowMaskはditherをかけて8 bitへpackする（pages 22–23）。

## PBR Decal — 情報量をtexture増量だけに頼らない

このdecalはAlbedo / Emissionだけをblendする方式ではなく、PBR parameter全体を表現できる。Sourceは次のproduction上の利点を挙げる（pages 24–25）。

- DBuffer方式と異なり、decalが存在しないpixelでは追加costが0。
- Base textureへdetailを焼き込む必要を減らせるため、mobileのtexture容量節約に効く。
- 同じ仕組みをcharacterの青ざめ / cheek表現や、後述するdecal lightへ展開できる。

「decalは軽い」と一般化するのではなく、**使わないpixelにcostを載せず、必要な属性だけ局所的に追加できる**ことが採用理由である。

## Background DeferredからCharacter Forwardへ

Backgroundはcharacterを含めず先にlightする。PBR decal適用済みbufferを使ってPlanar Reflection、SSR、Reflection Probeを合成し、Stencil Deferred LightingでEnvironment Emissionへ解決する（page 26）。

Deferred処理が終わると、GBufferの寿命を切り替える。

![Background DeferredからCharacter Forwardへのbuffer再利用](./images/gakumas__026_ja.svg)

*原資料 pages 22–29, 69 のbuffer lifetimeと採用判断を基に日本語で再構成。Source page 26のrenderをprovenanceとして保持。*

| Storage | Background Deferred中 | Character Forward時 |
|---|---|---|
| GBuffer 2 | RGB Normal / A MaterialID | RG Motion Vector / B Depth / A MaterialID |
| GBuffer 4 | GI | RGB Emission / final output |

Character向けに別buffer一式を増やすのではなく、Deferred完了後の同じstorageへ新しいpayloadを割り当てる。

### Character ForwardへのDecision Trail

Appendix（page 69）は、最終方式だけでは見えない試行を明示している。

1. 当初はcharacterもDeferredで実装した。
2. 必要なGBufferが足りなくなった。
3. 次にForward+を実装したが、負荷が高すぎて実用的ではなかった。
4. 最終的にForwardへ移し、さらにlight数を制限して高速化した。

したがってCharacter Forwardは最初からの好みではない。**GBuffer capacity failureとForward+ costを経たadopted design**である。

## Transparent / TAA / FSR — 解像度と時間方向を分担する

### Transparentを二つのresolutionへ分ける

Full-resolution側は、解像度が必要なtransparent mesh、character decal、DepthFog、SphereFogを扱う。1/4側はparticle、lens flare、volumetric lightを描き、upscaleして合成する（pages 29–31）。

この分類は「transparentは低解像度でよい」ではなく、silhouette / face detail / fog boundaryのように解像度が必要なものをfull pathへ残した上で、screen-spaceでsoftなeffectをquarter pathへ逃がす判断である。

### MaterialIDをTAA contractに使う

SourceのTAAはUnityのVariance Clippingを基礎にし、発光が溶けないExcludeTAAと、mirror向けにjitterを完全に止めるNoJitterをMaterialID bitで切り替える（page 33）。

~~~hlsl
// MaterialID bits: 2 = ExcludeTAA, 4 = NoJitter
if (((uint)materialID & 6u) > 0u)
{
    return ((uint)materialID >> 2 & 1u)
        ? half4(colorCenter, 1.0h)
        : nonJitterColor;
}
~~~

GBuffer2からdepth、velocity、MaterialIDを取得できるようにしたため、geometry typeごとのtemporal policyを一つのbuffer contractで選べる。

### FSRは入力画質を直してから使う

Appendixは、FSR presetのUltra Quality / Quality / Balanced / Performanceに合わせたscale調整が有効だったとする。一方で、十分なAAなしでは効果的でなく、FXAA入力ではほぼ効果がなく、高品質TAA入力では非常に高い効果があったと報告する。

Noiseやjaggyが残ればFSRもそれを強調する。したがってTAAは最終画像をsoftにするだけでなく、**upscalerへ渡せるsignalを作る前段**である。これは当該project / Source条件の報告であり、すべてのFSR設定へ定量保証するものではない。

## SSR — 失敗する情報を先に定義する

SSRはNormalDepthからworld positionとworld reflection vectorを求め、反射方向へDepth collisionを調べ、hit UVのprevious-frame colorを読む（pages 37–38）。Screen内のlighting結果をreal-timeに反映し、scene complexityへ依存しにくい一定costで実行できる。

しかしSourceは長所と同じ重みでfailure domainを列挙する。

| Failure | 原因 |
|---|---|
| High resolutionでstep増 | より多くのDepth checkが必要 |
| Off-screen pixel | Previous frameの画面内に存在しない |
| Occluded pixel | 別objectの背後でsample不能 |
| Complex normal | Hit位置がずれ、隙間が生じる |
| Character周辺の黒領域 | Complex shapeとocclusionでtrace failureが増える |

Hi-Z Depthを使うhigh-resolution traceはresolution依存を抑えるが、off-screen / occluded情報を復元はしない。SourceはUnity HDRP由来の方式をComputeShader RandomWriteで実装したとする（page 40）。

![Hi-Z SSRのalgorithmとfailure boundary](./images/gakumas__037_ja.svg)

*原資料 pages 37–43 のalgorithm / failure / adopted trade-offを基に日本語で再構成。Source page 37のrenderをprovenanceとして保持。*

Production上の判断は、問題が集中するcharacterをSSR source textureから除外することだった。床面の黒い領域を解消できる一方、character自体はSSRへ映らなくなる。このtrade-offを、次のPlanar Reflectionが引き受ける。

## Planar ReflectionとSSRを一つの解へ束ねる

Character reflectionは、負荷の高い処理を省いたForwardでcharacterを反転描画するPlanar Reflectionへ任せる。画面外のmonitor等のemissive meshも対象に含め、RGBへPlanar color、Aへ描画領域maskを出す（pages 44–45）。

SSR側はPlanar描画済み領域とlow-smoothness領域をtraceから除外し、TraceUVとSSRWeightを出力する。Resolve codeの優先順位は明確である。

1. Planar maskがあればPlanar resultをreturn。
2. SSR weightがほぼ0ならdiscard。
3. 残りだけResolveSSR。

![Planar / SSR / Probeのreflection data flow](./images/gakumas__reflection_integration_reconstructed_ja.svg)

*原資料 pages 44–50 のpayloadとresolve codeを基に日本語で再構成。Sourceにないblend式は補っていない。*

Normal-map法線だけでSSRをtraceするとhitが不安定になるため、traceはface normalへ寄せる。一方、最終的なreflectionの歪みはface normalとnormal-map normalの差からhigh-resolutionで計算し、引き伸ばし感を緩和する（pages 49–50）。Geometryの安定性とsurface detailを別stageで回収している。

次のSource Figureは、Reflection Probe単独と、SSR + Planar Reflection + Reflection Probeを加えた同一sceneの見た目を比較する。

![Reflection Probe単独と統合reflectionのSource比較](./images/gakumas__051_original.webp)

*Original Figure: 原資料 page 51をlossless WebPで保持。反射の見え方自体がEvidenceのためSVGへ置換していない。*

この比較はvisual qualityのEvidenceであり、GPU cost、物理的正確さ、すべてのsceneでの優位を証明するものではない。Source自身も、anime lookでは物理的に正しくないreflectionが高品質に見える場合がある、とまとめている。

## Monitor Textureから110個級のDecal Lightへ

Live sceneには約280個のlightが存在するが、画面内のUnity lightは32個までに制限した。理由はLightCookieManagerが32個を超えると描画bugを起こすためで、light overlapは約4個を目標にdebug表示する（pages 54–55）。

ここで数値のscopeを分ける。**約280はsceneに存在するUnity light、32はそのうち画面内へ置くUnity lightの上限、約110は後述するMonitor texture駆動のDecal Light instance数**である。Sourceは「約280個すべてをMonitor systemで同期する」とは述べていない。

大量の発光とlightingを同期するauthorityとして、Monitor systemを置く。

1. Dedicated cameraでUIを撮影する。
2. HDR Monitor textureへ色と発光量を出す。
3. Emission meshがUV指定した位置をsampleする。
4. Decal lightも同じtextureをsampleする。
5. Point / Capsule / Areaごとのshapeでlightingし、Instancingで一括描画する。

![Monitor textureからEmission / Decal Lightへのdata flow](./images/gakumas__monitor_decal_light_reconstructed_ja.svg)

*原資料 pages 54–62 のshared texture、light shape、Source条件を基に日本語で再構成。*

| Decal Light | Texture sample | Light shape |
|---|---|---|
| Point | 一点 | Unity point light相当 |
| Capsule | 線 | 線分から放射状 |
| Area | 面 | 面から台形状 |

Sourceはこのsceneで約110個のdecal lightをInstancingするとし、Unity Light相当の計算から不要処理を削ったlightと説明する。Emission meshと色を合わせやすい一方、初期UV配置は手間というauthoring costも残る。

## 機種依存問題 — API準拠だけでは足りない

Sourceのfailureはplatform全体、SoC世代、OS patch、driverへ分散している（pages 64–65）。

| 対象 | Sourceで発生した問題 / 対応 |
|---|---|
| iOS全般 | ReflectionProbe Atlas拡張時のClear failure、ShaderVariantCollectionの大量memory、同一GraphicsBufferへの複数SetDataで都度別buffer生成 |
| A14 Bionic / iPhone 12 | Bit範囲外checkを厳密化。Unity Forward+で範囲外access中心のbug。特定DPI Factorで画面回転時crash |
| A9 / A10（iPhone 7） | Tile memory最大256 bit。32-bit HDRは64 bitとして数える |
| Android全般 | 一部half乗算のprecision不足。MRT最大4枚の旧GPUではDeferred不可 |
| Pixel 6a / 7a | x == 0を判定できずx < 0.004へ変更。Android 14 bit-shift bugは「3月patchで修正」とSource記載 |
| Pixel 8a | 高負荷時のframe skipを起こすOS bug。「6月patchで修正」とSource記載 |
| Xperia Ace II | Vulkan driver bugのためUnity側で起動拒否 |

Patchの年はSourceに明記されていないため補っていない。また「Snapdragon端末は常に安定」というまとめも、このprojectが講演時点に観測した範囲として読むべきで、製品群全体の保証ではない。

Production guidanceとして、SourceはPixel 6以降の全端末と、挙動が異なるiPhone 12世代を継続確認するよう勧める。ここでの教訓はdevice allowlistを固定することではなく、**precision、buffer count、bit operation、DPI、OS patch、driverまでtest matrixの軸にすること**である。

## Decision Trail

| 問題 / 要求 | 試行・制約 | 採用判断 | 得たもの / 残る制約 |
|---|---|---|---|
| 現実に近いlightingと高い情報量 | Mobile bandwidth / tile budget | Background Deferred + PBR decal | PBR属性と大量detail。Attachment / GBuffer管理が必要 |
| 幅広い端末で高価なeffectを動かす | Full-resolution一律適用は高負荷 | 3D低解像度+FSR、heavy transparent 1/4 | Costを分配。Upscale前signal qualityが重要 |
| CharacterをDeferredへ含めたい | GBuffer不足 | Forward+を試行 | 次のcost問題を露出 |
| Forward+ characterが高負荷 | 実用的でない | Light数制限付きForward | 高速化。Character lighting freedomを制限 |
| SSRでscreen lightingを反射したい | Off-screen / occlusion / complex character | Hi-Z + character除外 | Floor artifactを改善。CharacterはSSRへ映らない |
| Character reflectionが欠ける | SSRのvisibility domain外 | Low-cost Planar ReflectionをSSRへ統合 | Characterを補完。Planar対象 / mask管理が必要 |
| Scene約280 lightsを同期したい | On-screen 32超でLightCookieManager bug | HDR Monitor texture + instanced decal lights | Displayとlightingを同期。UV authoring costが残る |
| API上は対応している端末でfailure | Precision / OS / driver差 | 世代別の継続device test | Release riskを検出。Patch後も再検証が必要 |

## 情報境界

- Primary SourceはGoogle Drive上のCEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf全文（69 pages）。Raw PDFは7,555,985 bytes、SHA-256はA8F6699D4BD52F3B9BB91219F17AD664118C216E853808FFAE5EE6AD03F03D94。
- 全69 pagesをtext extractionとrendered visualの両方で確認した。Opening visualのみのpages 4–5、section divider、code、table、visual comparisonもskipしていない。Failed unitは0。
- CEDiLのofficial session recordはtitle / event / speaker identityの確認だけに使用した。Technical claimはPDFから抽出し、外部記事で補っていない。
- Google Drive metadataはprovider checksumとverified visibilityを返さなかったが、authenticated raw bytesを全量取得してlocal hashを計算し、既存workspace hashと一致した。Source coverage gapはない。
- Page 51はvisual comparison自体がEvidenceなのでOriginal Figureを保持した。Pages 15 / 26 / 37のlossless renderもreconstruction provenanceとして保持し、6枚のSVGはEvidence / Knowledge Cluster / Representation Decisionの後に再構成した。
- Sourceはend-to-end frame time、memory総量、各機能の増減率を示さない。このため「mobile全般で高速」「各方式が何%改善」といった数値を追加していない。
- 256 bit、32 lights、約110 decal lights、約280 scene lights、60,000 / 1,000,000 polygonsはSource条件。別project、別URP、別GPUへ保証値として一般化しない。
- URP 14 NativeRenderPass、URP 17 RenderGraph、Android / iOSのbugやpatch記述はCEDEC 2024講演時点。現在のversionで同じ状態とは限らない。
