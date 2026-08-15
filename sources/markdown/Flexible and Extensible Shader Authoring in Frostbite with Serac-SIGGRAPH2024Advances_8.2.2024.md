# FrostbiteにおけるSeracによる柔軟で拡張可能なShader Authoring

> Primary Source: `Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.pptx`  
> Google Drive ID: `1bVURJft8uAdp6aCq9ueeHYAsyVfwkKwm`  
> Source Units: **56 slides**  
> Document ID: `DOC-50BDA8FCAB35`  
> Speaker: Simon Taylor, Senior Software Engineer, EA Frostbite  
> Source event context: SIGGRAPH 2024 Advances in Real-Time Rendering

このMarkdownはPrimary Source PPTXの**56スライドすべて**とSpeaker NotesをSource順に確認し、FrostbiteがSeracを必要とした背景、言語モデル、HLSL連携、component replacement、extern/interpolation、node graph連携、production結果、失敗点、Bonus SlidesまでSource-faithfulに再構築したものです。

Sourceにない一般的なshader-language評価、現行Frostbite内部実装、現在のEAタイトルへの適用状況は補完しません。Speaker Notesが存在しないtitle/section/contact slideは、スライド本文と視覚情報のみを保持します。

![Serac Component Replacement](images/serac__029_ja.svg)

## 1. Frostbiteの背景と「1つのshader設計では足りない」理由（slides 1-10）

### 1.1 発表概要

発表タイトルは **Flexible and Extensible Shader Authoring in Frostbite with Serac**。発表者はEA FrostbiteのSimon Taylor氏。

SourceのOutlineは次の4部構成である。

1. Why did we create a new shader language?
2. What is Serac?
3. Serac Extensibility Features
4. Conclusions

### 1.2 Frostbiteが扱うゲームの幅

slides 3-10は、Frostbiteが単一ジャンル向けengineではなく、異なるrendering/streaming/performance要件を持つAAAタイトルで使われることを視覚例とSpeaker Notesで示す。

- **Battlefield 2042**: 大規模worldかつfast-pacedなfirst-person shooter。
- **Dead Space**: slow-pacedなcorridor shooter。
- **Madden**: 数千規模のanimated crowdを含むSportsタイトル。
- **UFC**: cameraが非常に近く、2 characterを高密度に描く。
- **Need for Speed Unbound**: huge open worldと高速移動のためstreaming performanceが重要。
- **Dragon Age: The Veilguard**: fantasy設定に加え、strand-based hairのようなdetail表現を持つ。
- **FC 24**: 同一ゲーム内でもSwitch gameplayとPC replayでlookとrendering approachが大きく異なる。Speaker Notesはforward/deferredやshadowing solutionも異なる例として説明する。

Sourceの結論は、Frostbiteに**one-size-fits-all solutionはない**という点にある。game teamがlookとperformance targetを両立できるよう、engine側にflexibilityとextensibilityが必要になる。

## 2. HLSLを大規模engineで直接使う時の問題（slides 11-13）

### 2.1 HLSL at Scale

slide 11はFrostbite規模でHLSLを直接authoringする際の問題を列挙する。

- **Global everything**: function/resource等がglobalになりやすい。
- **No private/protected**: encapsulation mechanismがない。
- **Centralised definitions**: cbufferやVS→PS interpolatorのように、1か所へ集約しなければならない定義がある。
- **No link between shader and dispatch code**: CPU側からshaderをlaunch/bindするcodeとの型付きlinkがない。
- **String/register bindings**: resource bindingがstring/register indexへ依存する。
- **No extensibility mechanisms**: engine-wide extensionを支える仕組みが弱い。
- **Node Graphs**: HLSL自体にはnode graphとのnative integration mechanismがない。

Speaker Notesは、特に「centralised definition」がextensibilityと相性が悪いことを強調する。extension側が追加したい情報をcore entry point/cbufferへ書き込む必要があると、extensionのたびにcentral engine codeへ変更が波及するためである。

### 2.2 Serac以前のFrostbite shader生成

slides 12-13では、Serac以前のFrostbiteが**bespoke C++ code generation**を使っていたことが説明される。

- 大量のhandwritten C++ code-printing-code。
- endless `if` / `switch`。
- hardcoded enumで多くの挙動を制御。
- Source例は単なるglueではなく、skinning calculationそのものにもcode generationが入り込んでいる。

Speaker Notesが挙げる問題は次の通り。

- 実際に生成されるshaderが見えにくく、理解・保守が難しい。
- 変更確認にC++ rebuild、shader recompile、game relaunchが必要でiterationが遅い。
- hardcoded enum等によりextensibilityが低い。
- 長年organicに増築されたcomplexityがsustainableでなくなっていた。

## 3. Spire / TFXからの着想（slides 14-17）

### 3.1 Spire

SourceはSIGGRAPH 2016のSpireを第一のinspirationとして挙げる。

> Yong He, Theresa Foley, Kayvon Fatahalian — *A System for Rapid Exploration of Shader Optimization Choices*

Spireの重要点としてSourceが取り上げるのは以下。

- vertex/pixelのexplicit entry pointを個別に書くより、**full pipelineを一緒に定義**する。
- shaderが「どう計算するか」だけでなく、pipelineが「何をproduceするか」をdeclarativeに表す。
- **interface**を使いshaderの一部を差し替えられる。

SourceはSpireのinterfaceをperformance tuningだけでなくgeneral extensibility mechanismとしても評価する。

一方、Frostbiteには約**180,000 lines of HLSL**があり、Spireへ全面移植するにはそれをすべて書き直す必要がある点をproblemとする。

### 3.2 Bungie TFX

第二のinspirationはBungieのTFX（GDC 2017）。Sourceが魅力として挙げるのは、**executable code自体はpure HLSLとして残し、その周囲をTFX languageがwrapする**設計である。

これによりFrostbiteは既存HLSLの大半を維持したまま、新しいauthoring languageを導入できる可能性を見出した。TFXにもSpireに近いinterface systemがあるとSpeaker Notesは説明する。

### 3.3 Serac開始

Frostbiteは**2018年初頭**にSeracの開発を開始した。Sourceでは「SpireとTFXのbest bitsを組み合わせる」ことが出発点として説明される。

Seracという名前はFrostbite内部のice-themed naming traditionに沿ったもので、`serac`は巨大で危険な氷塊を指す。

## 4. Seracの基本モデル — component / HLSL / extern / technique（slides 18-25）

### 4.1 Component

Seracではcodeはtop-levelの**component**に置かれる。

Sourceの簡略例は次の構造である。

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

slides 18-23は同一例を段階的に説明する。

- componentがcodeのcontainerになる。
- pure HLSL blockでmember functionを定義する。
- componentは別componentをmemberのようにreferenceできる。
- `extern`で外部data/resourceを取り込める。
- HLSL block側からcomponent referenceやexternをmember variableのように利用できる。

Source上の重要な設計境界は、SeracがHLSLを捨てるlanguageではなく、**HLSL codeをcomponentized authoring modelの中へ取り込む**languageである点にある。

### 4.2 TechniqueとExport

slides 24-25ではcomplete shaderを定義する**technique**が紹介される。

```text
technique MyTechnique
{
    VertexTransform vt;
    PixelShader ps;

    [Domain("Vs")]
    [Semantic("SV_Position")]
    export float4 Position = vt.pos();

    [Domain("Ps")]
    [Semantic("SV_Target0")]
    export float4 Colour = ps.colour();
}
```

Spireと同様、explicit entry pointを先に書くのではなく、techniqueに**export**を置いてshader outputを宣言する。

## 5. DAGとDomainによるshader stage生成（slides 26-28）

![DAG / Domain / Automatic Interpolation](images/serac__038_ja.svg)

### 5.1 DAG construction

Seracはdirect source-to-source translationではない。Sourceではtechniqueのexportから依存関係を辿り、shader全体を**DAG（directed acyclic graph）**として構築する。

概念上は次の順でgraphが伸びる。

1. exportを起点にする。
2. exportがreferenceするcomponentをnode化する。
3. さらにcomponentがreferenceするcomponentへ辿る。
4. `extern`がgraphのinputになる。

slide 26の例では、`Position` / `Colour` outputから`VertexTransform` / `PixelShader`、さらに`UvSource`、`UV0`、`VertexPos`、`LocalToWorld`等へ依存が伸びる。

### 5.2 Domain partition

slide 27ではDAGを**domain**へpartitionする。SourceはSpireの`Worlds`とconceptually identicalと説明する。

- Vertex Shader domain
- Pixel Shader domain
- その他data-rate/stage domain

exportに指定されたDomainをseedとしてgraphへdomainを伝播し、domain決定後にgraphをwalkして各shader stageのcodeを生成する。

### 5.3 HLSL parsingにDXC/Clangを利用

Seracはcomponentのfunction declarationやusageを理解する必要があるが、function本体はHLSL block側にある。

Sourceは自前HLSL parserを維持するのではなく、**open-source DirectX Shader Compiler（DXC）libraries**を使う。ただしstandard compiler APIではなく、low-level **clang API**へlinkし、HLSL sourceをASTへparseして必要情報を抽出する。

slide 28は`PixelShader`のHLSLと、それに対応する`CXXRecordDecl` / `FieldDecl` / `CXXMethodDecl` / `CXXMemberCallExpr`等のAST例を並べている。

## 6. Component Replacement — Seracの中心的extensibility mechanism（slides 29-33）

![Serac Component Replacement](images/serac__029_ja.svg)

### 6.1 Interfaceとimplementation

slide 29のSource例は`IPosition` interfaceと`MeshPosition` implementationである。

```text
interface IPosition
{
    float3 position();
}

component MeshPosition : IPosition
{
    [Domain("PerVertex")]
    extern float3 Pos;

#hlsl
    float3 position() { return Pos; }
#endhlsl
}
```

`PositionUser`はconcrete implementationを知らず、`IPosition` referenceだけを持つ。

### 6.2 HLSL側では型そのものを置換

HLSLにはvirtual functionがないため、Seracはruntime virtual dispatchを実装しない。

Sourceではshader generation時に、

```text
IPosition p;
```

を、選択されたpermutationでは

```text
MeshPosition p;
```

へ置き換えるだけだと説明する。その結果`p.position()`は通常のinline HLSL callになり、virtual-call semanticsに近い使い勝手をoverheadなしで得る。

**制約:** Sourceは1 shader permutation内で`IPosition` implementationを1つしか選べない点を明示する。

### 6.3 実運用での用途

slide 33のSpeaker Notesはcomponent replacementがFrostbite全体で広範に使われている例を示す。

#### Vertex Data

- Mesh
- Terrain
- Particles

core systemsは`if (terrain)`のような分岐を各所へ撒く代わりに共通interfaceを参照し、subsystem固有差異をそのimplementation側へ閉じ込める。

#### Mesh Transform

- Rigid
- Skinned
- Crowd

SportsタイトルのCrowd extensionは、大量character向けのcustom skinning implementationをengine側の既存code改変なしで追加できる例として説明される。

#### GI Sample

- Lightmaps
- Probes
- Surfels

さらにLightmap内にもDirectional / SH等のinterface/implementationがあり、Speaker Notesは実際には**30を超えるGI-related interfaces**があるとする。

#### Texture Sample

もともとinterfaceとして設計されていなかった`Texture Sample` componentもreplacement可能であることが分かり、Battlefield 2042のterrain virtual texture compute shaderでは、pixel shaderのautomatic gradientsに依存するbase実装を**manual gradients版**へ置換した。

Speaker Notesは現在engine全体で**130を超えるcomponents/interfacesがどこかでoverrideされる**と述べる。

## 7. Extern — data sourceをcomponent側へ局所化する（slides 34-35）

### 7.1 Replacement可能性が要求するdata access

interface function signatureへdataを全部parameterとして押し込むと、Mesh / Terrain / Particleなどimplementationごとに必要dataが異なるためreplacementが壊れる。

そこでSeracは、必要なdataをcomponent内部から`extern`として取得する。

### 7.2 ExternのDomain例

Sourceの例:

```text
component ExternExample
{
    [Domain("PerVertex")]
    [VertexElement("Position")]
    extern float3 Pos;

    [Domain("PerDispatch")]
    extern float4 Colour;

    [Domain("PerView")]
    extern StructuredBuffer<Light> Lights;

    [Domain("PerInstance")]
    extern float3 InstanceTranslation;
}
```

Speaker Notesはexternをおおむね次のdata sourceとして説明する。

- PerVertex: vertex buffer由来のvertex element。
- PerDispatch / PerView: CPUから渡されるuniform/resource。Domainはrate-of-changeも表し、draw-time binding最適化に使える。
- PerInstance: instance buffer由来。

### 7.3 Extern設計の副次効果

Sourceが挙げる利点は多い。

- dataがcomponent privateになり、encapsulationが得られる。
- central cbuffer definitionへ手作業で追記しなくてよい。
- backendがuniformを集めてefficiently packed cbufferを生成する。
- HLSLと並行して**type-safe binding用C++ code**も生成できる。
- `PerDispatch`から`PerInstance`等へDomainを1行変更するだけでbinding modelを変更できる。
- backend policyとして全resourceをbindlessへ変える、vertex dataをinput assemblerでなくsoftware vertex fetchへ変える、といったglobal/platform choiceもuser codeを変えずに選択可能。

## 8. Automatic Interpolation（slides 36-39）

### 8.1 なぜautomaticである必要があるか

Pixel ShaderでPerVertex dataを使うには、通常VS entry pointへinput/output interpolatorを追加し、copy codeを書く必要がある。

Sourceはこの「central shader entry pointの変更」がextension側からcore shaderを改変することにつながるため、extensible systemと相性が悪いとする。

### 8.2 DAGからinterpolatorを生成

Seracはすでにshader全体のDAGとDomainを持つため、domain boundaryを跨ぐdataを検出し、自動的にinterpolatorを挿入できる。

- VS→PS crossingを検出。
- required interpolatorを生成。
- float4 packingも同時に行う。

### 8.3 CalculationのDomain移動

slide 39では`[AllowedDomains("Vs")]`のようにdomainを制限し、expensive calculationをPixelからVertexへ移動できる例を示す。Speaker Notesは「1 line of code」で移せる点を強調する。

## 9. Node Graphとの双方向連携（slides 40-44）

### 9.1 Serac functionをgraph nodeにする

Sourceのtoy example:

```text
component Add2Things
{
    [Contexts("ShaderEditor")]
    [Name("Add 2 Things")]
    [Description("Adds two things.")]
    float add(float x, float y)
    @{
        return x + y;
    @}
}
```

attributesでShader Editorへ公開し、function signatureからnodeのpinが決まる。

- input parameter → input port
- return / out parameter → output port
- inout → input + output

Speaker Notesは実際にはこのtoy example以上に多くのmetadata attributesが利用可能で、component referencesやextern等のSerac機能もgraph nodeから利用できると説明する。

### 9.2 `@{ ... @}` body syntax

slides 40-43の例は`#hlsl ... #endhlsl`ではなく`@{ ... @}`を使う。

Sourceは、function declarationをSerac側に置き、**function bodyだけをHLSLとしてembed**するsyntaxだと説明する。function/parameterへattributeを付けやすいためgraph node用途ではこちらが好まれる。

### 9.3 Graph-Implemented Interfaces

Serac → graph方向の呼び出しはcomponent replacementを再利用する。

1. Seracで`IMaterial`等のinterfaceを定義。
2. Serac componentではなくnode graphでimplementationを作る。
3. graphにroot nodeを置くと、interface functionからportが自動生成される。
4. graph connectionが各functionのreturn結果を定義する。
5. backendはinterfaceを実装するdummy componentを生成し、各functionから必要graph nodesを評価するcodeを生成する。

Serac caller側はimplementationがSerac componentかnode graphかを知る必要がない。

Sourceはこの2方向連携により、manual code generationを書かずにSeracとnode graphを接続できることを重要点とする。

## 10. Production Statusと評価（slides 45-50）

![Serac production outcome](images/serac__047_ja.svg)

### 10.1 Current Status

slide 46 / Speaker Notesの時点でのstatus:

- **Battlefield 2042**でlimited use casesがshipping。特にterrain virtual texture compositionがSeracを使った最初の代表例。
- その後、old C++-based HLSL generation systemを使っていたengine shader pathはSeracへport済み。
- Seracはproductionで使用され、upcoming titlesでshipping予定と説明される。
- ただしFrostbiteにはhandwritten pure-HLSL shadersもあり、それらすべてがSeracへport済みという意味ではない。

このstatusは**講演Source時点の記述**として保持し、現在のEA/Frostbite状況へ更新しない。

### 10.2 What Went Well

Sourceが成功点として挙げるのは以下。

- systemが実際にworkingし、shippingした。
- engineerから好意的に受け入れられた。
- code-that-generates-codeではなくshader logicを直接書ける。
- live editでrestartなしに結果を確認できる。
- component replacementが想定以上に成功し、engine全体でextensively used。
- extensibility / modularityが増した。
- engineer向け設計だったがTAも利用し、node graphへ新featureを追加する際にengineer依存を減らせた。

### 10.3 What Went Less Well

Sourceは次の失敗・負債も明示する。

#### Components are not classes

componentをC++ classのように理解すると誤る。Speaker Notesではcomponentは**basically singletons**で、stateではなくcode encapsulation向けと説明する。

#### Fake virtual calls are not real virtual calls

component replacementのdispatchはreal virtual callではない。base componentが自分自身のfunctionを呼ぶ`this call`ではoverride版へdispatchされずbase versionを呼ぶケースがある。

#### Auto-interpolation

便利な一方で、userが気付かないままinterpolatorを大量に追加しやすい。Speaker Notesはhindsightとしてsemi-automatic/explicit opt-inも選択肢だったとする。

#### Verbose generated HLSL

生成HLSLがverboseになり、debug時に追いづらい。

### 10.4 Future Work

- component replacementをより柔軟にし、nested implementationやimplementation array/loop等を検討。
- **Mesh Shaders**: compute shaderのexplicit control（LDS / wave-wide operations等）と、vertex shaderのautomatic plumbing/interpolator生成を組み合わせたい。
- general usability improvements。

### 10.5 Shader Languages in 2024

Sourceの締めはSerac固有機能より広いsoftware-engineering課題へ移る。

- Seracのfocusはlarge codebase / long maintenanceで現れる**software engineering problems**。
- これはtraditional shader languageの主focusではなかった。
- HLSL登場時のShader Model 2.0と比較し、shader complexityは大きく変化したがauthoring languageは相対的に大きく変わっていないという問題意識を示す。
- live-service等でcodebaseを複数年維持する重要性が増すため、この領域の重要性は上がるとSourceは主張する。
- ただし**SeracはFrostbiteのspecific problemsへのsolutionであり、general solutionではない**と明示する。
- SourceはSlangやHLSL 2021の進展にも触れ、まだsolved problemとは考えていない。

## 11. References / Thanks / Contact（slides 51-52）

Sourceのreferences:

1. Yong He, Theresa Foley, Kayvon Fatahalian — *A system for rapid exploration of shader optimization choices*  
   `http://graphics.cs.cmu.edu/projects/spire/`
2. Natalya Tatarchuk, Chris Tchou — *TFX: Destiny Shader Pipeline*  
   `https://advances.realtimerendering.com/destiny/gdc_2017/index.html`
3. Andrew Lauritzen — *Future Directions for Compute-for-Graphics*  
   `https://www.ea.com/seed/news/seed-siggraph2017-compute-for-graphics`

Thanks slideではNatasha Tatarchuk、Stephen Hill、Spire/TFX authors、DXCをopen-source化したMicrosoft、Frostbite Rendering contributorsが挙げられる。

slide 52はQuestions/Contact slideであり、技術的に新しい内容はないためPreservation Mapでは`omitted-with-reason`とする。source unitとしてはaccounting済みである。

## 12. Bonus Slides — replacementの限界、Culling、Usage Analysis（slides 53-56）

### 12.1 Fake virtual callのself-call問題

slide 54は`SelfCaller`の例で、component内のfunctionが同じcomponentの別functionをimplicit `this`経由で呼ぶ場合、child componentでoverrideされたfunctionへはdispatchされないことを示す。

つまりcomponent replacementはgenerated reference typeの置換で成立しており、C++等のreal virtual method tableではない。

### 12.2 Culling

SourceはHLSL compilerのdead strippingだけでは十分でないケースとして**interpolator**を挙げる。VS/PS signature consistencyが必要なため、unused function graphが残ると不要interpolatorが消せない可能性がある。

Seracはcode generation前に独自culling passを行い、unused shader portionsを落とす。

slide 55の例では`ISurface`が`colour()`と`alpha()`を持つが、Z-only shaderは`alpha()`しか使わない。`colour()`側のcomplex graph、textures、interpolators等をsource graphから取り除けるため、Z-only pathの不要costを回避できる。

### 12.3 Usage Analysis

slide 56ではDXC/Clang AST解析時に、各Serac functionについて次を記録する。

- どの`extern`をreferenceするか。
- 他componentのどのfunctionをcallするか。

これをculling dependency analysisに使う。

Sourceはこのsimple approachのtrade-offも明示する。

- **利点:** HLSL parseと同時に実行でき、fast/simple。
- **欠点:** flow controlやdead code eliminationを考慮しない。
- 過去にはfull HLSL compilerを使うmore complicated systemも試したが、実用上too slowで削除された。
- Sourceでは現在のsimple systemが**99% of casesで十分**と述べる。

## 13. Source-faithful preservation summary

- Primary Source: **56 slides**。
- Speaker Notes: substantive notes **51 / 56**。slides 1, 2, 45, 52, 53には独立した説明Notesがない。
- Visual review: **56 / 56**。
- Source orderはtitle → background → HLSL problems → Spire/TFX → Serac → DAG/domain → replacement → extern/interpolation → node graph → conclusions → bonusの順を維持。
- 失敗点・制約・future workをshipping successへ吸収せず独立して保持。
- Sourceにない現行Frostbite/EA適用状況は追加していない。
- `coverageStatus: complete`はPreservation Mapで56/56 Source Unitsをexactly once accountingした後にのみ付与する。
