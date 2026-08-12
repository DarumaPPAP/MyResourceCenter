<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: ShaderAuthoring, Serac, DSL, HLSL, Frostbite, Compiler, DXC, ComponentReplacement
level: architecture / tooling
engine: Frostbite
source_format: PPTX
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Serac — FrostbiteのShader AuthoringをSoftware Architectureへ変える

## この資料で分かること

- 多数のGame/Rendering Pathを1 Engineで支えるとRaw HLSLと中央Shader定義がなぜ拡張限界へ達するか。
- 旧C++ HLSL generatorがGenerated Codeの予測困難・C++ rebuild・Enum/Switch増殖で持続不能になった理由。
- SpireのDeclarative Pipeline / InterfaceとBungie TFXのExisting HLSL preservationを組み合わせたDecision。
- `component` / `technique` / `export` / `extern` / `Domain`でShader dependencyをDAGへし、Stageを後から分割するCompiler構造。
- DXC/Clang ASTを使ってHLSL dependencyを解析し、独自Parserを避けた理由。
- Component Replacement / Automatic Interpolation / Node Graph integrationがProduction extensibilityをどう作るか。

## Problem — One-size-fits-all Shaderが成立しない

Battlefield、Dead Space、Sports、Need for Speed、Dragon Age等ではWorld scale、Character density、Camera、Platform、Forward/Deferred requirementが大きく異なる。同じTitleでもPlatform/ModeでRendering pathが変わる。

必要なのはCore Shaderを固定することではなく、**Game teamがCoreを壊さずImplementationを差し替えられる構造**。

## Raw HLSL / Legacy GeneratorのFailure

HLSLには大規模Engineで欲しいEncapsulationやExtensibilityが不足する。CBuffer / Interpolator / Entry Point等がCentral definitionへ集まり、CPU bindingはString/Registerへ寄り、Node Graph metadataも別Layerになる。

旧FrostbiteはC++でHLSLをPrintするGeneratorを持ったが、Skinning等の本質LogicまでC++へ入り、変更のたびC++ rebuild→Shader compile→Game relaunchが必要。Enum/SwitchでVariationが増え続け、Generated HLSLを頭で再構築しなければならなかった。

## Decision — Existing HLSLを捨てない

SpireからDeclarative Pipeline / Interface、TFXから「Executable LogicはHLSLとして残す」考え方を取る。既存約180K linesのHLSLを全面Rewriteせず、**Software Engineering Structureだけを置換**する。

## Compiler Model — OutputからDependency DAGを作る

`technique`はVS/PS entry pointを直接書かず、`export`で最終Outputを宣言する。CompilerはExportから必要Component/Externを辿ってDAGを作り、`Domain`でVS / PS / PerVertex / PerDispatch / PerView / PerInstance等へPartitionする。

![Component replacement / Serac architecture](./images/serac__029_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

HLSL bodyはDXCのLow-level Clang APIでASTを取得し、Function、Extern、Component call dependencyを解析する。HLSL parserを自作しないことでLanguage追従Costを抑える。

## Component Replacement — Runtime virtualではなくCodegen substitution

Interface型Componentに対し、Game/TechniqueごとにImplementationを選ぶ。Shader permutation生成時にTypeを置換するためRuntime virtual dispatchは発生しない。Central `if/switch`を増やす代わりに、**Dependency GraphのNodeを差し替える**。

`extern`へStorage Domainを与え、CBuffer / Vertex Element / PerView / PerInstance等をCompilerがLayoutし、CPU側Binding codeも生成する。

## Automatic Interpolation

![Automatic interpolation](./images/serac__038_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

VSで計算した値をPSが必要とすると、Domain boundaryを跨ぐDependencyからInterpolatorを自動生成しPackingする。便利な一方、何でも自動化するとGenerated HLSLやInterpolator Costが分かりにくくなるため、Usage Analysis/CullingやAllowed Domain制御が重要になる。

## Node GraphとText Codeを双方向にする

Serac functionをGraph Nodeへ公開でき、逆にNode GraphでSerac Interface implementationを作れる。Technical Artist向けGraphとEngineer向けHLSLを別Systemにせず、同じInterface/Component contract上で往復可能にする。

![Graph / extensibility](./images/serac__047_ja.svg)

*原資料のProduction integrationを基に日本語で再構成。*

## Productionで分かった弱点

- `component`をC++ objectのように理解するとsemanticsが誤解されやすい。
- Fake virtual call/self-callなどInterface loweringには注意点がある。
- Automatic Interpolationは便利だがCost visibilityを落とす場合がある。
- Generated HLSL readabilityはDebuggabilityに直結する。
- HLSL compiler任せでは消せないInterpolator等をSerac側Usage AnalysisでCodegen前にCullする必要がある。

Seracは「DSLを作れば解決」ではなく、**Extensibilityを得る代わりにCompiler responsibilityとDebuggabilityを新しい設計対象にする**事例。

## 情報境界

- Google Drive原本PPTXの56 slides + Speaker Notesを直接再取得して確認した。
- SeracはFrostbite固有Scale/Legacy HLSLへのSolutionであり、全Engineへの一般解としては扱わない。
- Sourceに定量Runtime benchmarkがほぼ無いため性能数値は補完していない。
- 既存3図はComponent Replacement / Domain-Interpolation / Production Integrationへ対応するCritical Clusterとして継続採用した。
