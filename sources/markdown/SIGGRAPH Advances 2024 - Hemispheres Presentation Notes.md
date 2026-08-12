<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: Lighting, BakedLighting, SphericalHarmonics, DirectionalLightmap, CallOfDuty, HHD
level: production / lighting
engine: Call of Duty engine
source_format: PDF
source_scope: full
coverage_status: complete
knowledge_pipeline: progressive-rebuild-v2
language: ja
-->

# Hemispherical Lighting Insights — Call of Duty Production Lessons

## この資料で分かること

- Directional LightmapでNormal Mapへ方向性を戻すとき、Linear basisとNonlinear modelのどこにInterpolation/Blending問題が出るか。
- `IrradZ`でVertex/Hemisphere Normal方向のIrradianceをInvariantにしてAHDのFiltering Artifactを抑える方法。
- AHDのAmbientをHemisphere Lightへ置換した`HHD`と、そのBlending上の利点。
- Sphere全体ではなくUpper Hemisphereを評価DomainにしたLeast-squaresでReconstruction Errorを下げる考え方。
- SH ProbeにHemisphere/Cone Occlusionを掛け、Normal Map SurfaceのBack-side Light Leakを抑える方法。
- Low-end per-vertexとHigh-end per-pixel HLSHへ分けるScalability。

## Problem — Scalar IrradianceではNormal MapとLighting Directionが噛み合わない

Static Surfaceへ1 texel 1色のIrradianceだけを保存すると、Normal Mapが向きを変えてもLighting responseを再構成できない。そこでDirectional LightmapではSurface Hemisphere内の方向分布をCompactに表現する必要がある。

![Directional lighting models](./images/hemisphere__017_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

AHDは`ambient + max(n·d,0) directional`で安く表現できるが、Nonlinear parameterを直接Filter/BlendするとOvershoot等を起こす。

## IrradZ — 補間してはいけないParameterを直接補間しない

AHD parameterそのものではなく、Vertex/Hemisphere Normal方向のScalar Irradiance `Iz`、Ambient Weight `wa`、Highlight Direction `d`をEncodeする。`Iz`をInterpolationのInvariantにし、復元時にAHD parameterを再構成する。

SourceのBlock encoding込み例は約2.5 bytes/texel。Compactさだけでなく**Filterしても守りたいLighting quantityを先に決める**のがポイント。

## HHD — AmbientをHemisphere Lightへ変える

![HHD / hemisphere encoding](./images/hemisphere__026_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

HHDはConstant Ambientの代わりにHemisphere termを使う。SurfaceがVertex Normalから傾くほど自身のLower Hemisphereに隠されるEnergyを自然に減らせるため、方向性のあるDiffuse responseとSelf-bounce近似を扱いやすい。

## Hemispherical Least-Squares

照明をUpper Hemisphereでしか評価しないならSphere全域Errorを最小化する必要はない。Source例ではAHD reconstruction RMSEがSpherical Gram約0.0473からHemispherical Gram約0.0166へ下がる。

Highlight DirectionもL1 directionをそのまま使うとHemisphere termのZ成分に引かれるため、DirectionをSearchし各CandidateでWeightをSolveする。

## Blending — Nonlinear Formatを一度Linear Spaceへ戻す

Call of DutyではLight ON/OFF、Door state、Time-of-day等でLightsetをRuntime blendする。AHD/HHD parameterを直接Blendせず、Linear SHへ投影してBlendし、HHDへ戻す。**保存FormatがNonlinearでもBlend OperationはLinear representation上で行う**。

## SH Probe + Visibility Cone

Dynamic ObjectがSH ProbeをNormal方向にそのままReconstructすると、SurfaceのLower HemisphereからLightが漏れる。Radiance SHへHemisphere maskを掛けてからIrradiance化する必要がある。

Full quadratic SH rotationを避け、World-spaceのまま必要成分だけをLinear SH/HLSHへ落とす。Low-endはVertex Shader側、High-endはPixel ShaderでHLSHを使う。

![Hemisphere / cone occlusion](./images/hemisphere__061_ja.svg)

*原資料の技術内容を基に日本語で再構成。*

Runtime AOも最後にScalar MultiplyするだけでなくVisibility ConeとしてSHへ掛けると、Directional LightingとOcclusion Directionが一致しやすい。

## 情報境界

- Google Drive原本PDFのText / Presentation Notesを再取得して全体を再構成した。
- SH/HHD数式はSourceで使われるConcept/値を保持し、外部Lighting modelを追加していない。
- 既存3図はDirectional Model / HHD / Cone OcclusionというCritical Clusterとして継続採用した。
