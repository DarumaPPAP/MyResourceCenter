# FrostbiteにおけるSeracによる柔軟で拡張可能なShader Authoring

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: ShaderAuthoring, Serac, DSL, HLSL, Frostbite, Compiler, DXC, ShaderGraph, ComponentReplacement, Interpolation
level: architecture / tooling / compiler implementation
engine: Frostbite
source_format: PPTX
language: ja (technical identifiers preserved in English)
source_scope: Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.pptx, 56 slides + speaker notes
coverage_status: full_primary_pptx_with_speaker_notes
-->

> **Knowledge Note V2**: EA FrostbiteのShader Authoring language `Serac`を、表面的なDSL紹介ではなく、旧C++ code generatorが破綻した理由、DAG/Domain codegen、DXC/Clang AST解析、Component Replacement、Extern binding、Automatic Interpolation、Node Graph双方向統合、Usage Analysis/Culling、Productionで良かった点・失敗した点まで追えるよう再構成した日本語技術資料です。

## この資料で分かること

- Battlefield / Dead Space / Sports / UFC / Need for Speed / Dragon Ageなど、全く異なるRendering requirementを1 Engineで支えるとShader architectureへどんな拡張性が必要になるか。
- Frostbite規模でRaw HLSLだけを使うと、Global namespace、Centralized definitions、Binding、Node Graph、ExtensibilityのどこがSoftware Engineering上の問題になるか。
- 旧Frostbiteの「C++でHLSLを生成するSystem」が、保守性・Iteration・Extensibilityの面でなぜ持続不能になったか。
- SeracがSpireのDeclarative pipeline / Interfaceと、Bungie TFXの「実行Codeは既存HLSLのまま」という考え方をどう組み合わせたか。
- `component` / `technique` / `export` / `extern` / `Domain`を使い、Explicit entry pointを書かずにShader stageを構築する仕組み。
- Shader dependencyをDAGへ変換し、Domain partitionからVS / PS等を生成するCompiler architecture。
- HLSL parserを自作せず、Open Source DXCのLow-level Clang APIからASTを取得してFunction / Dependency / Usageを解析する理由。
- Interface実装をCode Generation時にType substitutionする`Component Replacement`と、Runtime virtual dispatchを発生させずShader variationを構成する方法。
- `extern`のStorage DomainからCBuffer / Vertex Element / PerView / PerInstance bindingを自動構築し、CPU binding codeまで型安全に生成する考え方。
- DAGのDomain boundaryからVS→PS interpolatorを自動生成・PackingするAutomatic Interpolationと、その利便性が逆にFailureになった点。
- Serac functionをGraph Nodeへ公開し、逆にNode GraphでSerac Interfaceを実装する双方向Shader Graph統合。
- HLSL compilerが除去できないInterpolator等を、Serac側のUsage AnalysisでCodegen前にCullする方法。
- Battlefield 2042で限定Shipping→Engine-wide Portへ広げたProduction statusと、Engineer / Technical Artistの評価。
- Component semantics、Fake virtual calls、Auto Interpolation、Generated HLSL readabilityという「実際に使って分かった弱点」。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| slides 3-10 + Notes | Frostbite title variety、1 Engine内でもForward/Deferred等が変わる背景 | Problem / Requirements |
| slides 11-13 + Notes | HLSL at Scale、旧C++ HLSL generatorの問題 | Raw HLSL / Rejected legacy system |
| slides 14-16 + Notes | Spire / TFXから受けた設計影響 | Inspiration / Decision |
| slides 17-28 + Notes | Component / Technique / Export / DAG / Domain / HLSL parsing | Serac Language / Compiler Pipeline |
| slides 29-33 + Notes | Interface / Component Replacement / 実利用例 | Component Replacement |
| slides 34-35 + Notes | Extern / Storage Domain / Binding generation | Data Binding Architecture |
| slides 36-39 + Notes | Automatic Interpolation / AllowedDomains | Interpolation / Stage placement |
| slides 40-44 + Notes | Graph Node metadata / Graph-implemented Interface | Node Graph Integration |
| slides 45-50 + Notes | Current status / Well / Less well / Future / Conclusions | Production Result / Failure / Future |
| bonus 54-56 + Notes | Fake virtual self-call / Culling / Usage Analysis | Failure detail / Codegen Culling |

## 情報境界

- **Primary Source**: Google Drive上のPPTX（56 slides、約80 MB）をraw取得し、Slide本文とSpeaker Notesを全て確認した。
- Speaker NotesはSlide本文より設計理由・旧SystemのFailure・Production feedbackが詳しいため、本NoteではPrimary Sourceの一部として扱う。
- SeracはFrostbite固有問題へのSolutionであり、講演者自身も「general solutionではない」と明言する。したがって「全Engineが独自Shader languageを作るべき」という結論にはしていない。
- SourceにはShader compile timeやRuntime GPU msの定量Benchmarkはほぼ無い。性能数値を推測して追加せず、Iteration / Maintenance / Codegen / Binding / CullingのArchitecture判断を中心に保持する。
- Slang / HLSL 2021等は最後に関連技術として言及されるが、Source外の現行Feature比較は追加しない。
- Unity Shader GraphやUnreal Materialへ直接対応付ける移植案はSource Factではないため、このKnowledge Noteでは扱わない。

## 1. Problem - FrostbiteにはOne-size-fits-all Shaderが成立しない

FrostbiteはEA内部のAAA Engineとして、互いに大きく異なるGameを支える。

Speaker Notesで例示されるのは:

- `Battlefield 2042`: Large World / Fast-paced FPS
- `Dead Space`: Slow-paced Corridor Shooter
- `Madden`: Thousands of Animated Crowd Characters
- `UFC`: Very close camera、2 Characterへ強くFocus
- `Need for Speed Unbound`: Huge Open World + Very Fast Traversal、Streaming重視
- `Dragon Age: The Veilguard`: Fantasy + detailed strand-based hair

さらに同じ`FC 24`でも:

- Switch gameplay
- PC replay mode

でRenderingが大きく異なり、Forward / DeferredやShadow solutionまで別になる。

結論は単純で、Frostbite core側が1つの固定Shader構成を押し付けることはできない。

必要なのは、**Game teamがPerformance targetとVisual targetに合わせてShader system自体を拡張・差し替えできるArchitecture**。

## 2. Technical Constraint - HLSL at Scale

HLSLそのものがGPU programming languageとして悪いという話ではない。Frostbite規模のSoftware Engineeringで不足するMechanismが問題になる。

### Global everything

Function / Resource等がGlobalで、C++の`private` / `protected`に相当するEncapsulationが無い。

小さなShaderなら問題にならなくても、大規模Shared codebaseでは「自分の変更が別TeamのShaderを壊す」Riskが上がる。

### Centralized definitions

Shader全体の1箇所へ定義を集める必要があるもの:

- Efficiently packed CBuffer
- Vertex→Pixel Interpolator signature
- Entry point arguments / outputs

Feature拡張のたびに中央Definitionへ変更を入れる必要があり、ExtensionがCoreを編集する構造になる。

### CPU DispatchとのLinkが無い

Shader ResourceとCPU launch codeがType-safeに繋がっておらず、String name / Register index bindingへ依存しやすい。

### Native extensibility mechanism不足

Large Engineが求める「Game-specific implementationへ差し替える」MechanismがLanguage自体に無い。

### Node Graph統合

Technical Artist向けNode GraphはProduction上重要だが、Raw HLSLにはGraph metadata / Reflection / Interface contractが無い。

その結果、一般的なEngineはHLSLの上に**何らかのCode Generation Layer**を作ることになる。

## 3. Rejected Legacy System - C++でShaderをPrintするSystem

Serac以前のFrostbiteもHLSL generatorを持っていた。

Speaker Notesの表現では:

- Lots of handwritten C++ code-printing-code
- Endless `if` / `switch`
- Hardcoded enums controlling everything

しかもGlue codeだけでなく、Skinning calculationのような本質的Shader logicまでC++ Generator内へ入っていた。

### Failure 1 - Generated Shaderを想像しづらい

Programmerが読んでいるのはC++であり、最終HLSLではない。

「この条件分岐から最終的にどんなShaderになるか」を頭の中で復元する必要があり、Maintenanceが難しい。

### Failure 2 - Iterationが極端に遅い

変更確認のFlow:

```text
C++ Generator編集
  ↓
Tool / Engineを閉じる
  ↓
C++ rebuild
  ↓
Shader再Compile
  ↓
Game再Launch
  ↓
見た目確認
```

Shader logicの小変更にEngine rebuild cycleが混ざる。

### Failure 3 - Hardcoded variationが増殖

Enum / SwitchでFeature variationを管理するため、新Game requirementが増えるたび中央Codeへcaseが増える。

このSystemはOrganic growthでComplexityを増し、Sourceでは**no longer sustainable**に近い状態へ達したと説明される。

## 4. Decision - SpireとTFXの長所を組み合わせる

### Spire

SIGGRAPH 2016 `A System for Rapid Exploration of Shader Optimization Choices`。

特徴:

- VS / PS entry pointを直接書くのではない
- Pipeline全体をDeclarativeに定義
- Shaderが「何を出力するか」を宣言
- `interface`によるImplementation replacement

InterfaceはPaperではOptimization choice探索へ使われるが、Frostbite側はGeneral extensibility mechanismとして評価した。

### Spireをそのまま使えない理由

Frostbiteには当時約**180,000 lines of HLSL**が存在。

Spireへ全面RewriteするCostは現実的ではない。

### Bungie TFX

GDC 2017 Destiny Shader Pipeline。

TFXはPipeline DSLを持ちながら、Executable logicをPure HLSL blockとして保持できる。

これはFrostbiteにとって非常に重要だった。

### SeracのDecision

2018年に開発開始。

```text
Spire
  - Declarative pipeline
  - Interface / replacement

TFX
  - Existing HLSLを保持
  - Wrapper language

          ↓
        Serac
```

**既存180K lines HLSLというAssetを捨てずに、Software Engineering structureだけを置き換える**のが核。

## 5. Serac Language Model - `component`

Serac codeの基本単位は`component`。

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

Componentは:

- HLSL function blockを持つ
- 他Componentを参照する
- `extern`からExternal dataをImportする
- HLSL bodyではComponent / ExternをMemberのように扱う

ただし後述するように、**C++ classと同じStateful objectではない**。

## 6. `technique` / `export` - Entry PointではなくOutputを宣言する

Complete shaderは`technique`で定義。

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

VS / PS function signatureをUserが直接組み立てず、`export`で「最終的に必要なOutput」を宣言する。

このDeclarative styleが、後述のDAG / Auto-interpolation / Cullingを可能にする。

## 7. Compiler Architecture - DependencyをDAGへ変換する

Seracは単純なText replacement / Source-to-source translatorではない。

1. TechniqueのExportから開始
2. Exportが参照するComponentをNode化
3. Componentが参照するComponentを再帰的にNode化
4. `extern`をGraph inputとして置く
5. Dependency全体をDAGへする

概念図:

```text
Externs / Vertex Data
       ↓
  Component DAG
       ↓
   Export outputs
```

Graphへ変換することで「最終Outputへ到達しないFeature」を後で除外できる。

## 8. Domain Partition - DAGからShader Stageを決める

Explicit entry pointが無いため、Graph Nodeを`Domain`へPartitionする。

Spireの`World`に相当するConcept。

例:

- `Vs`
- `Ps`
- `PerVertex`
- `PerDispatch`
- `PerView`
- `PerInstance`

Exportが指定するDomainをSeedとしてDependencyを追い、どの計算をどのShader stageへ置くか決定。

最終的にDomainごとにGraphをWalkしてHLSLを生成する。

![Serac Automatic Interpolation の構造図（slide/page 38）](./images/serac__038_ja.svg)

*図: Serac Automatic Interpolation の構造図（slide/page 38） — **原資料の技術内容を基に日本語で再構成***

## 9. Technical Detail - HLSL ParsingはDXC / Clang ASTを使う

Serac Component内のExecutable bodyはHLSLのままなので、Compilerは:

- どんなFunctionが定義されているか
- どのExternを読むか
- 他ComponentのどのFunctionを呼ぶか

を理解する必要がある。

自前HLSL parserを作ると、MicrosoftがLanguage featureを追加するたび追従が必要。

そこでOpen Source DirectX Shader Compiler（DXC）へLinkし、Standard compiler APIよりLow-levelな**Clang AST API**を使う。

Source slideでは`CXXRecordDecl / FieldDecl / CXXMethodDecl / MemberExpr`等のASTを示す。

これによりSerac自身はHLSL grammarのFull parserを維持せず、Compiler frontendの更新をDXCへ委ねる。

## 10. Core Feature - Component Replacement

Seracで最も重要とSpeaker Notesが評価するFeature。

```text
interface IPosition
{
    float3 position();
}
```

Implementation:

```text
component MeshPosition : IPosition
{
    [Domain("PerVertex")]
    extern float3 Pos;

    #hlsl
    float3 position() { return Pos; }
    #endhlsl
}
```

利用側:

```text
component PositionUser
{
    IPosition p;

    #hlsl
    float getPosZ()
    {
        return p.position().z;
    }
    #endhlsl
}
```

Game / Shader permutationごとに`IPosition`を:

- MeshPosition
- TerrainPosition
- ParticlePosition

へ差し替えられる。

## 11. Technical Detail - Virtual CallをRuntimeに持ち込まない

HLSLには通常のOO virtual dispatchを持ち込まない。

Codegen時に:

```text
IPosition p;
```

を:

```text
MeshPosition p;
```

へ置換する。

結果:

```text
p.position()
```

は普通のInline HLSL function callになる。

Runtime dispatch table / dynamic branchを追加せず、**Compile-time dependency substitutionでVirtual-like semanticsを作る**。

![Serac Component Replacement のコード例（slide/page 29）](./images/serac__029_ja.svg)

*図: Serac Component Replacement のコード例（slide/page 29） — **原資料の技術内容を基に日本語で再構成***

## 12. Component ReplacementのProduction Usage

Speaker NotesではOriginal expectation以上に広く使われたとされる。

例:

### Vertex Data

- Mesh
- Terrain
- Particles

### Mesh Transform

- Rigid
- Skinned
- Crowd

Sports gameのCrowdはThousands of animated charactersを持つため、専用Skinning implementationをGame側で差し込める。

Engine coreはCrowd-specific branchを持たなくてよい。

### GI Sample

- Lightmaps
- Probes
- Surfels

さらにLightmap内部も:

- Directional Lightmaps
- SH Lightmaps

へ置換可能。

### Texture Sampling

- Pixel Shader Hardware derivatives
- Compute Shader Manual gradients

同じHigh-level Material logicからSampling backendだけ差し替える。

Speaker NotesではGIだけで30以上のInterface、Engine全体では**130+ component/interfaceがどこかでReplacement**されていると説明する。

## 13. Constraint - 1 Interfaceにつき基本1 Implementation / Shader

Component Replacementは本物のRuntime polymorphismではない。

基本的に1 Shader permutation内で1 Interfaceへ1 Implementation。

通常は十分だが:

- Nested implementations
- 同Interface implementationをArrayで複数保持してloop

したいCaseで制約になる。

Future Workで明示される。

## 14. Technical Detail - `extern`でData SourceとStorage Strategyを宣言する

ComponentがCentralized entry-point definitionを編集せずDataを要求できる仕組み。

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

`extern`は「このComponentがこのDataを必要とする」というContract。

BackendはDomain / Attributeから:

- Vertex input
- CBuffer
- View resource
- Instance resource
- Bindless / Software vertex fetch

等へMappingできる。

## 15. CPU BindingとのLink

Raw HLSLの課題だったCPU↔ShaderのString / Register bindingを、SeracはCodegen対象へ含められる。

Shader側Extern metadataから:

- Resource layout
- Efficient CBuffer packing
- CPU binding code

を同時生成。

Storage policyを`PerDispatch`→`PerInstance`へ変えるような変更をUser shader logicへ伝播させずBackend側へ閉じ込められる。

PlatformごとのBinding strategyも同様。

これはShader LanguageをSyntaxだけでなく、**Dispatch codeとのInterface Definition Language**として扱う考え方。

## 16. Automatic Interpolation - DAG boundaryからVS→PSを生成

Pixel Shader側ComponentがPer-Vertex dataを参照した場合、Graph上ではVertex DomainからPixel DomainへDependency edgeが跨ぐ。

SeracはそのEdgeを検出して:

1. VS output生成
2. PS input生成
3. Semantic割当
4. float4 Interpolator packing
5. VS側assignment

を自動で行う。

User extensionがCentral VS/PS signatureを変更する必要が無い。

## 17. Stage Placement - `[AllowedDomains]`

例えば:

```text
[AllowedDomains("Vs")]
component CalculateInVs
{
    #hlsl
    float performCalculationInVs();
    #endhlsl
}
```

のように計算をVertex側へ限定できる。

Graph partitionerが必要なInterpolationを作るため、Feature authorは大量のEntry-point plumbingを書かずに計算Stageを変更できる。

## 18. Node Graph Integration - CodeからGraphへ

Serac functionへMetadataを付ける。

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

Function signatureがそのままNode portになる。

- Parameter → Input
- `out` / return → Output
- `inout` → Input + Output

`@{ ... @}`はFunction declarationをSerac側へ置き、BodyだけHLSLにするSyntaxで、Graph metadataをFunction / Parameterへ付けやすい。

## 19. Node Graph Integration - GraphからCodeへ

逆方向もComponent Replacementで解く。

例:

```text
interface IMaterial
{
    float3 baseColor();
    float3 normal();
    float metalMask();
    float smoothness();
}
```

Node Graphへ`Root Node`を追加し、Interface functionに対応するPortを自動生成。

Graph connectionが各Function return valueを定義する。

BackendはGraph実装用のDummy Componentを生成し、Serac側では:

- Serac Component実装
- Node Graph実装

の差を意識しない。

これによりSerac→Graph / Graph→Seracが双方向に繋がり、Manual C++ code generatorを書かずに済む。

## 20. Technical Artist Extensibility

SeracはEngineer向けとして始まったが、ProductionではTAにも受け入れられた。

Reason:

- TAはNode Graphを使える
- 必要ならSerac functionをGraph nodeとして追加できる
- Engine CoreへC++ codegen patchを要求せずFeatureを拡張できる
- Graph rootがSerac interface contractを実装するため、Engineer codeと同じPipelineへ統合される

「GraphはArtist向け簡易System」「CodeはEngineer向け別System」と分断しない点がProduction上の強み。

## 21. Technical Detail - Codegen前Usage Culling

HLSL CompilerはUnused function / arithmeticのDead Stripには強い。

しかしVS / PSが別々にCompileされるため、Shader signatureを変えてしまうInterpolator等はCompiler単体では除去できない。

例:

```text
interface ISurface
{
    float4 colour();
    float alpha();
}

component ZOnly
{
    ISurface surface;

    #hlsl
    float ps()
    {
        clip(surface.alpha() - 0.5f);
        return 0;
    }
    #endhlsl
}
```

`colour()` implementationが:

- Texture sampling
- Complex graph
- Multiple interpolators

を持っていても、Z-only pathではAlphaしか使わない。

SeracはDAG / HLSL usageを解析し、`colour()`へ繋がるSubgraphを**Codegen前に削除**する。

Z-only ShaderのInterpolator / Binding肥大化を防ぐため重要。

## 22. Usage Analysis - ASTからExtern / Function dependencyを取る

DXC AST parsing時に各Serac functionについて:

- Referenced externs
- Called functions on other components

を抽出。

これをDependency graphへ反映し、Unused branchをCullする。

### 以前試した高精度方式

Full HLSL compilerを使いFlow Control / Dead Codeまで正確に分析するSystemも試した。

### 捨てた理由

**Too slow in practice**。

最終的には:

- Flow controlを完全理解しない
- Dead branchを完全には取れない

Simpler AST usage analysisへ戻した。

Speaker NotesではこのSimple systemが**99% of casesで十分**とする。

Compiler precisionを最大化するより、Live iterationで使えるAnalysis costを優先したDecision。

## 23. Current Production Status

- Battlefield 2042で限定用途にShipping
  - 特にTerrain Virtual Texture composition
- その後、旧C++ HLSL generation systemを使っていたEngine ShaderをSeracへPort
- Productionで利用中、Upcoming titlesへShipping予定と講演時点で説明
- Pure handwritten HLSL shader全てをPort済みという意味ではない

「Big bang replacement」ではなく、限定用途でShipping→Engine-wide migrationという段階導入。

## 24. Production Result - What Went Well

![Serac — What Went Well（slide/page 47）](./images/serac__047_ja.svg)

*図: Serac — What Went Well（slide/page 47） — **原資料の技術内容を基に日本語で再構成***

### 実際にShipした

Language / Compiler projectは作るだけで終わりやすいが、Battlefield 2042でProduction利用された。

### Engineersの評価が良い

旧Systemの「Code that generates code」ではなく、Shader logicを直接書ける。

### Live Edit

C++ rebuild / Game relaunchを挟まず変更を確認できるためIterationが改善。

### Component Replacement

Original design expectation以上に使われ、Engine-wide modularityの中心機能になった。

### TAにも使えた

Graph integrationによってTAがEngineer介入なしでFeature extensionできるCaseが増えた。

## 25. Trade-off / Failure Mode - ComponentはClassではない

見た目がC++ classに似ているため、Engineerは最初:

- StackにInstanceを作る
- Function argumentとして渡す
- Stateful objectとして扱う

と考えやすい。

しかしComponentは実質:

- Singleton-like
- Code encapsulation unit
- StateをInstanceごとに持つObjectではない

SourceはこれをNon-obvious semantics / learning curveとして挙げる。

Syntaxが既存Language constructに似ていることが逆に誤解を生む例。

## 26. Failure Mode - Fake Virtual CallはReal Virtual Callではない

Component ReplacementはReference fieldのTypeをCodegen時に置換する。

したがってExplicit reference経由ならOverride先へCallできる。

しかしComponent内部からImplicit `this`経由で:

```text
getVector()
```

のように自己Callすると、Child replacementではなくBase implementationへ行くCaseがある。

Bonus slideでは:

```text
float3 getNormalisedVector()
{
    return normalize(getVector());
}
```

でこの問題を示す。

Workaroundは存在するがSpeaker Notesでは**pretty ugly**と評価。

Compile-time substitutionでOO illusionを作った代償。

## 27. Failure Mode - Automatic Interpolationは便利すぎる

Auto-interpolationはExtensibilityの重要機能だが、Userが気付かないままInterpolator数を増やしやすい。

Feature codeからPerVertex dataを少し参照するだけで、Backendが自動でVS→PS payloadを増やすためCostが見えにくい。

講演者は振り返って:

> Explicit opt-inを求めるSemi-automatic systemでも良かったかもしれない

と述べる。

AutomationはBoilerplateを消す一方、**Resource costの可視性を消しすぎると危険**。

## 28. Failure Mode - Generated HLSLがVerbose

Seracの最終HLSLはMachine-generatedでVerboseになりやすい。

問題:

- Shader debuggerで追いにくい
- Generated variable / structが多い
- Source Seracとの対応を頭で追う必要

Authoring codeの可読性を改善しても、Backend artifactのDebuggabilityは別問題として残る。

## 29. Future Work

### More flexible replacement

現在の1 Interface / 1 Implementation制約を緩和。

- Nested implementation
- Array of implementations
- Loop可能なImplementation set

### Mesh Shaders

Mesh ShaderはSeracにとって特殊。

- Compute-like: LDS / Wave operation等のExplicit controlが欲しい
- Vertex-like: Interpolator / Pipeline plumbingのAutomationが欲しい

両方を組み合わせるLanguage modelを検討。

### Usability

Non-obvious component semantics、Generated code、Tool UX等の継続改善。

## 30. Shader LanguageとしてのSeracの立ち位置

SourceのConclusionは「Seracが未来の標準Shader language」という主張ではない。

Focusは**Software Engineering problems**。

HLSL登場の2002年 / Shader Model 2.0時代はInstruction countが小さく、Large codebase maintenanceは主要課題ではなかった。

2024年には:

- Shader complexity増大
- Engine shared code増大
- Live serviceで多年Maintenance
- Multi-platform / Multi-title reuse

が一般化し、Language側のSoftware Engineering mechanismが重要になった。

講演者は:

- Slangの取り組み
- HLSL 2021 improvements

にも触れつつ、まだSolved problemではないと結論づける。

## 31. Validation / Reproduction

Seracの考え方を別Shader authoring systemで評価する場合、Syntaxの見た目ではなく以下を検証する。

### Extensibility Test

1. `IPosition`相当Interfaceを作る。
2. Mesh / Terrain / Particle実装を用意。
3. Consumer codeを変更せず実装だけ差し替える。
4. Generated ShaderにRuntime dispatch / Dynamic branchが増えていないことを確認。

### Binding Test

1. PerVertex / PerDispatch / PerView / PerInstance dataを宣言。
2. Backend binding layoutを生成。
3. CPU側binding codeとShader resource layoutが同じSource contractから生成されることを確認。
4. Storage strategy変更時にFeature codeを編集せず済むか確認。

### Interpolation Test

1. PS FeatureからPerVertex dataを追加参照。
2. Generated VS / PS signatureへInterpolatorが自動追加されることを確認。
3. Interpolator count / register usageをBefore/Afterで可視化。
4. Unused Featureを切ったときUsage CullingでInterpolatorが消えるか確認。

### Component Replacement Failure Test

1. Base Component内部で自己Function callを作る。
2. Child ComponentでFunctionをOverride。
3. Implicit `this` CallがBaseへ行くFake virtual limitationを再現。

### Usage Culling Test

1. Material InterfaceへHeavy `colour()`とLightweight `alpha()`を用意。
2. Z-only Shaderでは`alpha()`だけ使用。
3. Generated ShaderにColour pathのTexture / Interpolator / Resourceが残らないことを確認。

### Iteration Test

旧Codegen方式との比較では:

- C++ rebuild必要性
- Shader live edit
- Generated Shader確認までのStep数
- Game relaunch有無

を測る。

Sourceには定量時間が無いので、導入先で実測する必要がある。

## 32. Decision Trail

```text
FrostbiteはGameごとのRendering差が大きい
    ↓
Raw HLSLではEncapsulation / Extensibility / Binding / Graph統合が弱い
    ↓
C++ HLSL generatorで補う
    ↓
Code-generating-code / Switch / Enumが肥大化
    ↓
Maintenance / Iteration / Extensibilityが持続不能
    ↓
SpireのDeclarative pipeline / Interfaceに注目
    ↓
180K lines HLSL全面Rewriteは不可
    ↓
TFXのHLSL embeddingを組み合わせる
    ↓
Serac = Components + Techniques + Exports + Externs
    ↓
DependencyをDAGへしてDomain partition
    ↓
DXC/Clang ASTで既存HLSLを解析
    ↓
Component ReplacementでCompile-time modularity
    ↓
Extern metadataからBinding / CBuffer / CPU code生成
    ↓
Domain boundaryからInterpolationを自動生成
    ↓
Node Graphを同じInterface contractへ統合
    ↓
Usage Analysisで不要Subgraph / InterpolatorをCodegen前Cull
    ↓
Battlefield 2042で限定Shipping → Engine-wide port
    ↓
Fake virtual / Auto interpolation / Generated HLSLのLimitが残る
```

## 33. Knowledge Library向け持ち帰り

- Shader DSLの価値は新Syntaxそのものではなく、**Large codebaseで中央Definitionを書き換えずFeatureを構成できること**にある。
- 既存Shader資産が巨大な場合、全面新Language化より「Executable bodyは既存HLSLを保持し、Composition / Binding / Reflectionだけ外側で管理する」設計がMigrationしやすい。
- Interface replacementをCompile-time Type substitutionで解けばRuntime virtual dispatch無しでModularityを作れるが、本物のOO semanticsではないため制約を明示する必要がある。
- Shader resource宣言とCPU binding codeを別々に管理するとDriftする。同じMetadata contractから生成する考え方が強い。
- Automatic plumbingはExtensibilityを高める一方、Interpolator / Resource costを見えなくする。AutomationとCost visibilityをセットで設計する。
- DXCのASTをLanguage frontendとして再利用すると、自前HLSL parser maintenanceを避けられる。
- Full compiler解析が理論的に正確でもIterationに遅すぎるなら、99%を高速に解くApproximate analysisを選ぶProduction decisionがあり得る。
- Technical Artist向けGraphとEngineer codeを別Pipelineにせず、同じInterface modelへ接続するとExtension ownershipを広げられる。

## Knowledge Notes — 検証チェック

- [ ] Shader variation追加が中央Switch / Enumを増やすArchitectureになっていないか。
- [ ] Component / ModuleのResource requirementをGlobal definitionへ手動追記せず宣言できるか。
- [ ] CPU bindingとShader resource layoutを同じSchemaから生成できるか。
- [ ] Generated Interpolator / CBuffer / Binding costをToolで可視化できるか。
- [ ] Z-only / Depth-onlyでUnused Material pathがCodegen前にCullされているか。
- [ ] Compile-time replacementがReal virtual semanticsではないCaseをDocumentationしているか。
- [ ] Generated HLSLとAuthoring SourceのDebug mappingを確保しているか。
- [ ] Language / Compilerを作るMaintenance costがOrganization規模に見合うかを評価したか。
