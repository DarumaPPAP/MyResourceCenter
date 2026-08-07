# FrostbiteにおけるSeracによる柔軟で拡張可能なShader Authoring

<!-- KNOWLEDGE_ENHANCED_V1 -->
<!--
tags: ShaderAuthoring, Serac, DSL, HLSL, Frostbite, Compiler
level: architecture / tooling
engine: Frostbite
source_format: PPTX
language: ja (technical identifiers preserved in English)
-->

> **Knowledge Note**: 原資料の技術内容を保持した日本語版です。API名、Shader/関数/変数名、アルゴリズム名、GPU用語は検索性を優先して英語表記を残しています。

## この資料で分かること
- 巨大HLSL codebaseで生じるcomposition/variation/compile問題
- Seracがshader authoring DSLとして解決しようとした責務
- Spire/Bungie TFX等から受けた設計上の影響

## 実装・設計へ持ち帰るポイント
- shader featureをpreprocessor keywordだけで増殖させず、型/関数compositionとして表現する
- authoring languageとbackend codegenを分離し、platform差異をcompile layerへ閉じ込める
- tooling/diagnosticsをlanguage designの一部として扱う

## 読むときの注意点
- DSL導入はcompiler/toolchain保守コストを生むため組織規模と釣り合うか判断する
- generated HLSLの可読性とGPU profiler上の追跡性を失わない仕組みが必要

## 検索キーワード

`ShaderAuthoring`, `Serac`, `DSL`, `HLSL`, `Frostbite`, `Compiler`

---

> **図版方針**: GitHubでの可読性を優先し、主要図は原資料の技術内容・数値を保持した日本語SVGとして再構成しています。元の抽出／再構成WebPは比較・出典確認用に残しています。


- **原資料**: `Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.pptx`
- **講演者**: Simon Taylor / Senior Software Engineer, EA Frostbite
- **変換方針**: 説明文を日本語化し、`Serac`、`HLSL`、`component`、`extern`、`Domain`、API/識別子は原表記を維持。

## 1. なぜ新しいShader Languageが必要だったのか

FrostbiteはBattlefield、Dead Space、Madden、UFC、Need for Speed、Dragon Age、FCなど非常に異なるゲームを支える社内AAA engineである。同じFC 24でもSwitch gameplayとPC replayではForward/Deferredやshadow solutionが異なる。

したがってFrostbiteには「one-size-fits-all」ではなく、**各game teamが画作りとperformance targetに合わせて拡張できるshader architecture**が必要だった。

### 大規模HLSLの問題

Frostbite規模では生のHLSLだけで管理することが難しい。

- function/resource等がglobalで`private`/`protected`がない
- cbufferやVS→PS interpolatorなどcentralized definitionが多い
- shaderとCPU dispatch codeに型安全なlinkがない
- string/register bindingに依存
- extensibility mechanismが乏しい
- node graphとの統合機構がない

旧FrostbiteではC++によるHLSL code generationを大量に使っていたが、

- C++で「shader codeを出力するcode」を手書き
- 大量の`if`/`switch`/hard-coded enum
- generated HLSLを予測しづらい
- C++ rebuild → shader compile → game relaunchでiterationが遅い
- 拡張性が低い

という問題を抱えていた。

## 2. Spire と Bungie TFXからの影響

### Spire

SIGGRAPH 2016のSpireは、個別stageのentry pointを書くのではなく、pipeline全体を宣言的に記述する。`interface`で実装を差し替えられる点も重要だった。

ただしFrostbiteには約18万行のHLSLがあり、全面rewriteは非現実的だった。

### TFX

Bungie TFXは新しいshader languageでpipeline構造を管理しつつ、実行code自体はpure HLSLとして埋め込む。

Seracは2018年から、**Spireの宣言的pipeline / interface思想と、TFXの既存HLSL再利用性を組み合わせる**方向で開発された。

## 3. Seracの基本要素

### `component`

Seracのcodeは`component`を単位として配置される。

```text
component PixelShader
{
    [Domain("PerDispatch")]
    extern Texture2D<float4> MyTex;
    UvSource source;

    #hlsl
    float4 load()
    {
        return MyTex.Load(source.texelPos());
    }
    #endhlsl
}
```

componentは:

- pure HLSL blockを持てる
- 他componentを参照できる
- `extern`を通じて外部dataへアクセスできる
- HLSL側からcomponent/externをmemberのように使用できる

### `technique` と `export`

`technique`がcomplete shader pipelineを定義する。明示的なVS/PS entry pointではなく、

```text
[Domain("Vs")]
[Semantic("SV_Position")]
export float4 Position = vt.pos();
```

のような`export`で「何を出力するか」を宣言する。

## 4. DAGとDomain

Seracは単純なsource-to-source translatorではない。

1. `export`から参照componentを辿る。
2. component dependencyをDAG（Directed Acyclic Graph）にする。
3. `extern`がgraph inputになる。
4. 各nodeを`Domain`へpartitionする。
5. Vs/Ps等のdomainごとにcode generationする。

Spireでいう`World`に相当する概念をSeracでは`Domain`と呼ぶ。

## 5. HLSL ParsingにはDXC/Clang ASTを利用

componentのHLSL function定義や依存関係を解析するため、自前parserは作らず、open-source DirectX Shader Compiler（DXC）のlow-level Clang APIをlinkしてASTを取得する。

これによりMicrosoftがHLSL languageを拡張しても、自前parser追従の負担を避けられる。

![Serac Component Replacement のコード例（slide/page 29）](./images/serac__029_ja.svg)

*図: Serac Component Replacement のコード例（slide/page 29） — **原資料の技術内容を基に日本語で再構成***

## 6. 最重要機能: Component Replacement

```text
interface IPosition
{
    float3 position();
}
```

に対して、

- `MeshPosition`
- `TerrainPosition`
- `ParticlePosition`

など異なるcomponent実装を差し替える。

利用側は常に`IPosition`だけを見る。

### HLSL上の実装

HLSLにvirtual functionを導入するわけではない。code generation時に、

```text
IPosition p;
```

を

```text
MeshPosition p;
```

へ置換する。結果として`p.position()`は普通のinline HLSL callになるため、runtime virtual dispatch overheadはない。

制約として、基本的には1 shader permutation内で1 interfaceにつき1 implementationとなる。

### Frostbiteでの実利用

- Vertex Data: Mesh / Terrain / Particles
- Mesh Transform: Rigid / Skinned / Crowd
- GI Sampling: Lightmaps / Probes / Surfels
- Lightmap内部: Directional / SH Lightmaps
- Texture Sample: Pixel Shader自動gradient版 / Compute用Manual Gradient版

Sports titleのCrowdは独自Skinning implementationを差し込める。engine core側はCrowd-specific codeを知らなくてよい。

GIだけでも実際には30以上のinterfaceが存在する。

またinterfaceだけでなく通常componentもoverride可能で、現在は**130以上のcomponent/interfaceがどこかでreplacementされている**。

## 7. `extern` とData Binding

Component Replacementを成立させるには、componentが必要dataを外部entry point引数に依存せず取得できる必要がある。

例:

```text
[Domain("PerVertex")]
extern float3 Pos;

[Domain("PerDispatch")]
extern float4 Colour;

[Domain("PerView")]
extern StructuredBuffer<Light> Lights;

[Domain("PerInstance")]
extern float3 InstanceTranslation;
```

利点:

- dataをcomponent private scopeへ閉じ込められる
- central cbuffer definitionが不要
- backendがuniformを集約しefficient cbufferへpack
- HLSLと同時にC++ binding codeを生成しtype-safeに接続
- `PerDispatch`→`PerInstance`のようなstorage strategy変更を1行で切替可能
- global settingでbindless化やsoftware vertex fetchへ切替可能
- platformごとにbinding implementationを変更してもuser shader codeは不変

![Serac Automatic Interpolation の構造図（slide/page 38）](./images/serac__038_ja.svg)

*図: Serac Automatic Interpolation の構造図（slide/page 38） — **原資料の技術内容を基に日本語で再構成***

## 8. Automatic Interpolation

Pixel Shader側componentが`PerVertex` dataを参照した場合、SeracはDAGからVS→PS境界を検出し、必要interpolatorを自動挿入する。

これによりextensionがengine coreのVS entry point signatureを書き換える必要がない。

float4 packingもbackendで自動化できる。

さらに、

```text
[AllowedDomains("Vs")]
```

のような指定で、計算をPSからVSへ移すといったstage placement変更も容易になる。

## 9. Node Graphとの双方向統合

### Serac functionをGraph Node化

functionへmetadata attributeを付けるだけでnode graphへ公開できる。

```text
[Contexts("ShaderEditor")]
[Name("Add 2 Things")]
[Description("Adds two things.")]
float add(float x, float y)
```

- input parameter → input pin
- `out` / return → output pin
- `inout` → both

HLSL bodyだけを`@{ ... @}`で埋め込むsyntaxもあり、attributeを付けやすい。

### GraphでInterfaceを実装

逆方向もcomponent replacementを利用する。

`IMaterial`のようなSerac interfaceをnode graph側root nodeで実装すると、backendがdummy componentとfunction codeを生成する。

Serac側はその実装がSerac componentなのかnode graphなのかを意識しない。

結果として**手書きcode generatorを追加せず、Serac ↔ Node Graphを双方向接続**できる。

## 10. Shader Culling / Usage Analysis

HLSL compilerのdead strippingだけではinterpolatorなどshader stage signatureに関わる不要dataを完全には除去できない。

Seracではcode generation前にDAG/ASTを解析し、実際に参照されていないcomponent function、extern、interpolatorをcullする。

例としてZ-only shaderが`surface.alpha()`しか使わない場合、`surface.colour()`側の複雑なgraph、texture、interpolatorは生成しない。

解析はDXC ASTから、

- どのexternを参照するか
- どのcomponent functionをcallするか

を抽出する簡易方式。flow controlや完全なdead code eliminationまでは見ないが、高速で99%の実用caseに十分だった。以前はfull compilerを用いた高精度解析も試したが、遅すぎて撤回した。

## 11. Production Status

- Battlefield 2042で限定用途にshipping
  - 特にTerrain Virtual Texture composition
- その後、旧C++ generation system由来のengine shaderはSeracへport
- productionで使用され、後続titleへ展開
- Pure handwritten HLSLすべてを移行済みという意味ではない

![Serac — What Went Well（slide/page 47）](./images/serac__047_ja.svg)

*図: Serac — What Went Well（slide/page 47） — **原資料の技術内容を基に日本語で再構成***

## 12. 良かった点

- 実際にshipできた
- Engineerの評判が良い
- code-generating-codeではなく直接shader logicを書ける
- live editが可能
- Component Replacementが想定以上に強力
- modularity / extensibilityが向上
- Technical Artistもnode graph extensionへ利用できた

## 13. 問題点

### ComponentはClassではない

見た目はclassに近いが、stateful objectではなく、実質singleton的なcode encapsulation unit。

stackへ生成したりfunction引数で自由に渡すC++ classのような使い方はできない。

### Fake Virtual Callの限界

replacementはcode generation時のtype substitutionなので、component自身のimplicit `this`経由callはoverride先ではなくbase implementationへ向かうcaseがある。

workaroundはあるが綺麗ではない。

### Auto Interpolation

便利な反面、engineerが気づかないまま大量interpolatorを追加しやすい。講演者は後から振り返り、explicit opt-inを要求するsemi-automatic方式も有力だったと述べる。

### Generated HLSLがVerbose

Debug時に追跡しづらい。

## 14. Future Work

- 1 interface / 1 implementation制限を緩和
- nested implementation
- implementation array + loop
- Mesh Shaderへの対応
  - Compute的なLDS/wave operation controlと、Vertex Pipeline的なautomatic interpolationを両立したい
- usability改善

## 15. 重要な設計上の学び

Seracの価値は新しいshading modelそのものではなく、**巨大なshader codebaseを長期間維持するSoftware Engineering問題を解くこと**にある。

HLSLが誕生したShader Model 2.0時代と比較して、2024年のshaderは桁違いに複雑で、live serviceによってcode lifetimeも長い。

SeracはFrostbite固有問題への解であり汎用解ではないが、

- encapsulation
- modular replacement
- typed binding
- graph integration
- automatic pipeline plumbing

をshader language/toolchain側で扱う必要性を示している。

## 参考資料

- Yong He et al., *A System for Rapid Exploration of Shader Optimization Choices (Spire)*
- Natalya Tatarchuk, Chris Tchou, *TFX: Destiny Shader Pipeline*
- Andrew Lauritzen, *Future Directions for Compute-for-Graphics*
- DirectX Shader Compiler (DXC)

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
