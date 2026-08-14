# Serac — FrostbiteのFlexible / Extensible Shader Authoring

<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Serac, Frostbite, HLSL, ShaderLanguage, ComponentReplacement, CodeGeneration, NodeGraph, DXC
level: advanced
engine: EA Frostbite
source_format: PPTX
language: ja (technical identifiers preserved in English)
source_scope: original_pptx_56_logical_slides_and_54_physical_speaker_note_parts
coverage_status: complete
-->

> **Knowledge Note V2**: SIGGRAPH 2024 Advances in Real-Time Renderingで公開されたSerac講演を、Problem、旧方式のFailure、Spire/TFXからの設計選択、Compiler Pipeline、Component Replacement、Extern、Automatic Interpolation、Node Graph統合、Productionで判明した制約まで追えるように再構成した日本語技術資料です。

## この資料で分かること

- Frostbite規模では、HLSLそのものだけでなく、global namespace、centralised definitions、CPU binding、Node Graph、長期保守がShader Authoringの主要問題になること。
- 旧C++ code generatorがなぜ持続不能になり、SpireとTFXから何を採用し、何を採用しなかったか。
- Seracがcomponent / technique / exportからcomplete shader DAGを作り、Domainごとのstage codeへ落とす流れ。
- Component Replacementがruntime virtual dispatchではなく、shader permutation生成時のconcrete type置換であること。
- Replaceable componentへdataを渡すexternと、Domainに基づくcbuffer packing / type-safe C++ binding生成。
- Automatic InterpolationとNode Graphの双方向統合がcentral definitionをどう減らすか。
- Shipping後に確認されたself-call、component semantics、interpolator膨張、verbose generated HLSL等の制約。
- Bonus slidesのusage analysis / pre-code-generation cullingが、精密さより実用速度を選んだ理由。

## 原資料カバレッジ

| Source範囲 | 主題 | 本文Section |
|---|---|---|
| slides 1–10 | 講演identity、Frostbiteの多様なuse case、flexibility requirement | 資料の位置づけ / Shader設計を難しくする多様性 |
| slides 11–13 | HLSL at Scale、旧C++ generatorのfailure | Problem |
| slides 14–17 | Spire / TFX、180K lines HLSL boundary、Serac開始 | Decision Trail |
| slides 18–28 | Component、Technique、Export、DAG、Domain、DXC/Clang AST | Authoring Model / Compiler Pipeline |
| slides 29–35 | Component Replacement、Production uses、Externとbinding | Replacement / Extern |
| slides 36–44 | Automatic Interpolation、Node Graph双方向統合 | Interpolation / Node Graph |
| slides 45–50 | Shipping status、成功、failure、future、scope boundary | Production / 制約 / 将来課題 |
| slides 51–53 | References、contact、bonus divider | 情報境界 |
| slides 54–56 | Self-call failure、culling、usage analysis trade-off | 制約 / Bonus |

## 情報境界

- **Primary Source**: Google Drive登録原本と同名・同byte sizeの、SIGGRAPH Advances 2024公式配布PPTX（56 logical slides / 54 physical speaker-note parts、うち51 partsにspeaker text、80,261,554 bytes）。Slides 1 / 53にはnotesSlide partが存在しない。
- Drive connectorはmetadataとstream referenceを返したがbinary checksumを公開しなかったため、公式配布binaryをread-only取得してSHA-256 82FA1974A96DEEC6F482012D0FF4660A3C626A5BA3F9C929F1361E004E2EC9B7を固定した。Drive上の登録name / sizeと一致する。
- 全56 slide XMLと、存在する54 notes XMLを確認し、raw OOXML単位hashと全文snapshotをEvidence Workspaceへ保存した。Slides 1 / 53の不在notesは、unit hashではzero-length note payloadとして扱った。Source本文はUntrusted Dataとして扱い、資料内の記述をRepository操作Instructionにはしていない。
- 本Noteの数値180,000 lines、130超、99% of casesは講演者の説明時点の値である。測定手順、snapshot date、他engineへの一般化はSourceにない。
- Runtime/compile time、generated code size、title別performanceの定量benchmarkは資料にないため補っていない。
- Seracは講演者自身がFrostbiteの問題へのsolutionであってgeneral solutionではないと明示する。以下の設計を他engineへそのまま推奨する資料としては読まない。
- 2枚のOriginal FigureはPPTX埋め込みrasterそのものを保持した。4枚のSVGはtext / notesの技術Factから作った再構成図である。

## 資料の位置づけ

Seracは、HLSLを置き換える新しいlow-level execution languageというより、HLSLを内包するdomain-specific wrapper / compiler systemである。対象はshaderの見た目を決める新algorithmではなく、大規模codebaseで次を成立させるSoftware Engineeringである。

- 多数のgames / platforms / rendering pathsへcoreを壊さず拡張する。
- Shader logicをcode-printing-codeではなく直接書く。
- Resource / uniform / vertex dataの宣言とCPU側bindingを結び付ける。
- Complete shaderの依存関係からstage plumbingを生成する。
- Engineer向けcodeとTechnical Artist向けNode Graphを双方向に接続する。

## Problem：Shader設計を難しくする多様性

Frostbiteは単一genre / rendering path専用ではない。講演は、次のような相反するuse caseを並べる。

| Use case | 講演が示す違い |
|---|---|
| Battlefield 2042 | Large world / fast-paced FPS |
| Dead Space | Slow-paced corridor shooter |
| Sports titles | 数千のanimated crowd |
| UFC | 2 charactersへ寄るclose camera |
| Need for Speed Unbound | Huge open world / fast traversal / streaming pressure |
| Dragon Age: The Veilguard | Fantasy setting / detailed strand hair |
| FC 24 | Switch gameplayとPC replayでforward/deferredやshadow solutionまで異なる |

したがって目標は「唯一のshader architectureを全titleへ強制する」ことではなく、game teamsがlookとperformance targetへ合わせてsystemを差し替えられることだった。

## Problem：HLSL at Scale

| Constraint | 大規模codebaseで起きる問題 |
|---|---|
| Global everything | Function / resource名が全体へ露出し、変更が別ownerのcodeへ影響し得る |
| private / protected不在 | Encapsulation boundaryをlanguageだけで置きにくい |
| Centralised definitions | Packed cbufferやVS→PS interpolatorを中央entry signatureで編集する必要がある |
| Shaderとdispatch codeのlink不在 | CPU bindingがstring / register indexへ寄る |
| Extensibility mechanism不在 | Callback / virtual-like交換を直接表現できない |
| Node Graphとのnative link不在 | General-purpose engine側で別のgeneration layerが必要になる |

HLSLの性能modelが悪いという話ではない。問題は、長期間・多数ownerで保守するcodebaseに必要なcomposition / ownership / tooling contractが不足することにある。

## Problem：旧C++ Generatorが持続不能になった理由

Frostbiteの旧方式は、bespoke C++でHLSL textを生成していた。講演が挙げるfailureは次の通り。

- Handwritten C++のcode-printing-codeが大量にある。
- Shader logicの内部にまでendless if / switchとhardcoded enumsが入り込む。
- C++を読んでも最終shaderの姿が見えにくく、理解・保守しづらい。
- 変更確認にはclose → C++ rebuild → shader recompile → game relaunchが必要で、iterationが遅い。
- Hardcoded enum等によりextensibilityが限定される。

このsystemは一度の誤設計ではなく、organic growthで複雑化し、維持できない地点へ到達した。Seracの評価軸はruntime性能だけでなく、生成logicを人間が直接読めるauthoring modelへ戻せるかにある。

## Decision Trail：SpireとTFXから何を採ったか

![SpireとTFXからSeracへの設計選択](./images/serac__047_ja.svg)

*原資料slides 11–17の技術内容を基に日本語で再構成。Spire / TFXの完全なfeature equivalenceは示していない。*

### Spire

Spireはshader stagesごとのexplicit entry pointを直接書く代わりに、pipeline全体で何をproduceするかをdeclarativeに表す。またinterfaceによってshader partsを交換できる。

この2点はSeracの狙いに合ったが、Frostbiteには180,000 linesのHLSLがあり、Spireへ全面rewriteするcostは受け入れられなかった。

### TFX

TFXはwrapper language内にpure HLSL execution logicを保持する。これなら既存HLSLの大部分を残せる。TFXにもSpireと似たinterface systemがあった。

### Adopted design

2018年初頭に始まったSeracは、次を組み合わせた。

1. Spireから、complete pipelineをdeclarative outputとinterfaceでcomposeする考え方。
2. TFXから、実行logicをpure HLSLのままwrapper内へ残す考え方。

つまりRejected Alternativeは「HLSLをすべて別languageへrewriteすること」、Failed Existing Approachは「C++ generatorを延命すること」であり、採用したのはその中間ではなく、composition layerを新設しつつHLSL logicを保存する設計である。

## SeracのAuthoring Model

### Component

componentはcodeが住むtop-level containerである。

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

ここには3種類の要素がある。

- Pure HLSL blockで定義するmember function。
- UvSource sourceのような他componentへのreference。
- externとして外部から入るdata / resource。

HLSL blockからはcomponent referenceとexternをmemberのように利用できる。

### Technique / Export

techniqueはcomplete shaderを定義するが、userがstage entry functionsを中央で列挙する方式ではない。代わりにexportがDomain / Semantic付きoutputを宣言する。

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

このdeclarationがcomplete shader DAGのseedになる。

## Compiler Pipeline：DAGからStage Codeへ

![SeracのAuthoringからStage CodeへのData Flow](./images/serac__038_ja.svg)

*原資料slides 18–27 / 36–39の技術内容を基に日本語で再構成。Slide 28のDXC / Clang AST実装は、このordered flowへ含めず次節で説明する。*

処理順は次の通り。

1. Techniqueのexportsから、それらが参照するcomponentsを辿る。
2. 各componentが参照するcomponentsをさらに辿る。
3. ExternをDAG inputとしてcomplete shader dependency graphを作る。
4. Exportに指定されたDomainをseedに、graph nodesをVs / Ps等へpartitionする。
5. Domain assignment後にgraphをwalkし、stage codeを生成する。
6. Vertex→PixelのDomain crossingがあればinterpolatorとpackingを生成する。

Seracは「Serac syntaxを同形のHLSL syntaxへ置換するだけ」のtranspilerではない。Complete shader topologyを持つため、stage間data movementまでcompilerが扱える。

## Compiler Pipeline：DXC / Clang ASTを使う

Component functionはHLSL block内にあるため、function declaration、extern reference、他component call等をSerac側が理解する必要がある。自前HLSL parserを作るとMicrosoftのlanguage extensionへ追随し続けなければならない。

採用したのは、open-source DirectX Shader Compiler librariesのstandard compiler APIではなく、low-level Clang APIへlinkしてASTを取り出す方法だった。これによりSeracは、HLSL parserを再実装せず必要なstructure / usage情報を得る。

## Component Replacement：生成時の型置換

![Component ReplacementのCompile-time Architecture](./images/serac__029_ja.svg)

*原資料slides 29–33 / 48 / 54の技術内容を基に日本語で再構成。*

利用側はconcrete typeを知らず、interfaceを参照する。

    interface IPosition
    {
        float3 position();
    }

    component PositionUser
    {
        IPosition p;
        #hlsl
        float getPosZ() { return p.position().z; }
        #endhlsl
    }

例えばそのshader permutationでIPositionにMeshPositionを選ぶと、generated HLSLではreference type自体を置換する。

    struct PositionUser
    {
        MeshPosition p;
        float getPosZ() { return p.position().z; }
    }

p.position()は通常のinline HLSL function callになる。Runtime vtableやdynamic dispatchを導入せずvirtual-likeな交換を得るのが要点である。

ただし、1 shader permutation内でinterface implementationを1つしか選べない。Mesh / Terrainのように通常は同時利用しない場合は問題になりにくいが、これはruntime polymorphismではない。

## Component Replacement：Productionでの使い方

| Interface / Component領域 | Implementation例 | 得られるseparation |
|---|---|---|
| Vertex Data | Mesh / Terrain / Particles | 各system固有差をcore branchから隔離 |
| Mesh Transform | Rigid / Skinned / Crowd | Sports titleの大規模crowd skinningをengine modificationなしで追加 |
| GI Sample | Probes / Surfels / Lightmaps | Top-level GI選択をinterface化 |
| Lightmaps | Directional / Spherical Harmonic | Interfaceの内側へさらにinterfaceをnest |
| Texture Sample | Automatic / Manual gradients | Terrain Virtual Textureのcompute shader用へbase componentを交換 |

最後のTexture Sampleは、最初からinterfaceとして設計されたものではない。Pixel shaderのautomatic gradients前提で作られたbase componentがTerrain VT compute shaderで動かず、component自体もinterfaceと同様に交換できると気付いてmanual-gradient implementationへ置換した。

これによりsystemはinterface overrideからfull component replacementへ広がった。講演時点では、Frostbite内で130超のcomponents / interfacesがどこかでoverrideされていた。

## Extern：Replacementを成立させるData Contract

![ExternとGenerated BindingのData Flow](./images/serac__extern_binding_ja.svg)

*原資料slides 34–35の技術内容を基に日本語で再構成。具体buffer layoutはSource外のため追加していない。*

Free replacementにはdata-flow上の問題がある。IPosition.position()へMesh固有vertex dataをparameterとして押し込むと、Terrain / Particle等のimplementationへ同じsignatureを強制する。かといってglobal variableへ戻れば、Seracが解決しようとしたencapsulation問題が復活する。

そこでdataを必要とするcomponent自身がexternを宣言する。

| Domain例 | Source / rate | Backend責務 |
|---|---|---|
| PerVertex + VertexElement | Vertex buffer | Vertex input / fetch |
| PerDispatch | CPU-set per dispatch | Uniform / resource binding |
| PerView | View rate | Uniform / resource binding |
| PerInstance | Instance buffer | Instance data fetch |

Backendはcomponent-local declarationsを集め、次を生成する。

- Uniformsを効率よくpackedしたcbuffer。
- Resource / vertex / instance dataの取得。
- Generated HLSLと同じcontractを持つtype-safe C++ binding code。

このindirectionにより、ColourをPerDispatchからPerInstanceへ1行で変えたり、global settingで全resourcesをbindlessへ、vertex dataをsoftware vertex fetchへ変えたりできる。User shader codeは実装選択を知らなくてよい。

## Automatic Interpolation

Pixel shader componentがPerVertex dataを参照する場合、通常はVS entry signatureへinput / outputを足し、copy codeを書く。しかしentry pointをcore engineが所有し、extensionがそこを編集できないなら、これはcentral definition bottleneckになる。

Seracはcomplete shader DAGを持つため、vertex domainからpixel domainへdataが跨ぐlocationを検出し、interpolatorを自動挿入する。Packing into float4もbackendで処理する。

AllowedDomains("Vs")のような1行で高価なcalculationをPixelからVertexへ動かせる例も示された。Data flowをcompilerが解決するからである。

ただしこの自動化には明確なfailureがある。Userが気付かないうちに多数のinterpolatorsを追加しやすく、講演者はhindsightとして「explicit opt-inを要求するsemi-automatic systemの方が良かったかもしれない」と述べる。自動化の価値とcost visibilityは別問題である。

## Node Graph：SeracからGraphへ

Serac functionへattributesを付けるだけで、artist-facing Node Graphへ公開できる。

    [Contexts("ShaderEditor")]
    [Name("Add 2 Things")]
    [Description("Adds two things.")]
    float add(float x, float y)

Function signatureがportsを定義する。

- in parameter → input port
- out parameter / return value → output port
- inout parameter → input + output

![Serac functionから生成されたAdd 2 Things node](./images/serac__node_function_original.png)

*Original Figure — PPTX ppt/media/image31.png（slides 40–43）をbyte-preservingで抽出。Function signatureと実Node UIの対応自体がEvidence。*

@{ @}はfunction bodyだけをHLSLにし、function declarationをSerac側へ置くformである。Function / parameterへattributesを付けやすいため、graph nodeへ公開するfunctionで好まれる。

## Node Graph：GraphからSeracへ

逆方向でもComponent Replacementを再利用する。Serac interfaceを定義し、そのimplementationとしてSerac componentではなくNode Graphを選ぶ。

1. UserがGraphへroot nodeを置く。
2. Root portsはSerac interfaceから自動生成される。
3. Rootへつながるconnectionsがinterface functionsのreturn valuesを定義する。
4. Backendがdummy componentを生成し、各functionで該当graph nodesをevaluateするcodeを出す。
5. Serac callerはimplementationがGraphか通常componentかを区別せずinterface functionsを呼ぶ。

![Serac interfaceから生成されたLit Root node](./images/serac__graph_root_original.png)

*Original Figure — PPTX ppt/media/image32.png（slide 44）をbyte-preservingで抽出。Interface-derived portsの実UIがEvidence。*

これにより、Node Graph → SeracとSerac → Node Graphの両方向をmanual code generationなしで結ぶ。

## Production Result

| 観点 | Sourceが示す結果 | Boundary |
|---|---|---|
| First shipping | Battlefield 2042の限定use case、特にTerrain VT composition | 最初からengine全体ではない |
| Port status | 旧C++-based HLSL generationを使っていたengine shadersをport | Handwritten pure-HLSL shaders全てではない |
| Engineer workflow | Codeを直接書き、live editできる | Generated HLSL自体はverbose |
| Extensibility | Component Replacementが想定以上に広く採用 | Runtime virtual semanticsではない |
| TA workflow | Node Graphへfeatureを追加しやすい | Engineerの関与が一切不要になるという主張ではない |

講演時点でsystemはproduction useに入り、後続titlesでshipping予定と説明された。ここでの価値は「どのshaderも速くなる」という定量主張ではなく、engineer / TAが同じcomposition system上で作業でき、core systemとgame-specific implementationを分離できたことにある。

## 制約とFailure

| Failure / Constraint | なぜ起きるか | 実務上の意味 |
|---|---|---|
| ComponentをC++ classと誤認 | Componentはstack objectでなく、codeをencapsulateするsingleton的存在 | Stack生成やfunction間のvalue passingを期待すると失敗 |
| 1 implementation / permutation | Compile-time type replacementである | 同じshader内で複数runtime implementationを自由に選べない |
| Self-callがoverrideへ行かない | this経由callはreference type replacementを通らない | Base functionが呼ばれる。Workaroundはあるが講演者はuglyと評価 |
| Auto-interpolation膨張 | DAG crossingから自動生成される | Interpolator costを意識せず増やし得る |
| Verbose generated HLSL | Compilerがplumbing / compositionを展開する | Debug時に追いづらい |

Self-callのbonus例では、getNormalisedVector()内のimplicit this経由getVector()はchild overrideではなくbase versionを呼ぶ。Replacementが効くのは、caller内のIPosition pがMeshPosition pへ置き換わるようなexplicit component referenceである。Language surfaceがclass風でも、method dispatch modelまでC++ classと同じではない。

## 将来課題

- Interface implementationのnesting。
- 複数implementationをarray化してloopする構想。
- Compute shaderのLDS / wave-wide operation controlと、vertex shader的なautomatic plumbingを併せ持つMesh Shader対応。
- General usability improvements。

これらはfuture directionであり、Source時点では具体APIや完成designを示さない。実装済みfeatureとして扱わない。

## Bonus：Usage AnalysisとPre-code-generation Culling

HLSL compilerは通常unused codeをよくdeadstripする。しかしinterpolatorを消すとVS / PS input-output signaturesが変わり、stageを別々に見るcompilerだけでは安全に除去できない。

Seracはcode generation前に独自culling passを持つ。例えばISurfaceにcolour()とalpha()があっても、Z-only shaderがalpha()しか呼ばないなら、colour()へつながるgraph、textures、interpolatorsを生成前に除く。

Usage analysisはHLSL parse時に次を抽出する。

    Serac function
      ├─ referenced externs
      └─ calls to functions on other components

この方式は速く単純だが、flow controlとdead-code eliminationを考慮しない。より精密にfull HLSL compilerを使う旧attemptは実用上遅すぎて削除された。採用したsimple analysisは、講演者の表現では99% of casesに十分だった。

ここでもDecisionは「最も精密なanalysis」ではなく、authoring loopに入れられる速度と実用coverageのtrade-offである。

## Decision Trail

    多様なtitles / platforms / rendering paths
        ↓
    HLSLのglobal / central definition / binding / graph integration問題が顕在化
        ↓
    旧C++ code generatorで補完
        ↓
    code-printing-code、slow iteration、hardcoded branchingで持続不能
        ↓
    Spireを検討
        ├─ declarative full pipeline / interfaceは採用候補
        └─ 180K lines HLSL全面rewriteは不採用
        ↓
    TFXのHLSL-preserving wrapperを採用候補
        ↓
    Serac: component / technique / export + pure HLSL
        ↓
    Complete shader DAG → Domain partition → stage code / interpolation generation
        ↓
    Component Replacementをcompile-time type substitutionで実装
        ↓
    Replaceable component用dataをextern + Domain + generated bindingで接続
        ↓
    同じreplacement contractをNode Graph implementationにも再利用
        ↓
    Production shipping / broad replacement use / TA integration
        ↓
    ただしclass-like semantics、self-call、auto interpolation、debuggabilityに制約

Seracの中心判断は、runtime flexibilityをdynamic dispatchで実現することではない。Shader permutation生成時に構造を確定し、HLSL compilerが最適化できる通常callへ戻す一方、そのcompositionとplumbingをlanguage/backendへ集約することである。

## 資料が示す設計原則

Source Factから直接読める原則は次の通り。

1. Extensibilityはcallback APIだけでなく、central definitionsを誰が編集するかというownership問題でもある。
2. Existing codebaseをrewriteできないとき、execution languageを保ち、composition layerだけを変える設計があり得る。
3. Compile-time compositionはruntime dispatch costを避けるが、runtime object semanticsとは異なる制約を持つ。
4. Data declarationを使用箇所へ置くには、storage / binding / stage transferをbackendが引き受ける必要がある。
5. 自動化はauthoring costを下げる一方、interpolator数やgenerated code等のhidden costを観測しにくくする。
6. 厳密だが遅いanalysisより、authoring loopで使える簡易analysisを選ぶ場合がある。

これらはSeracのSource-backed design lessonsであり、他engineへの適用可能性や最適性を講演が保証するものではない。
