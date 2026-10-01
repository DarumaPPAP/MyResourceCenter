# Flow Studio Production Pipeline

> AI Mocap・Model生成・Riggingを完成Asset生成として扱わず、外部で候補を作り、Maya/BlenderでRetarget・修正し、Unityへ安全にImportするPre-production Pipelineとして使う。

- Knowledge ID: `dcc.flow_studio_pipeline`
- Evidence maturity: **High**
- Context: Cloud AI / DCC handoff
- Primary resources: `RES-20260724-003`

---
## Source-derived facts

- Flow Studioは動画からCharacter Animation、Image/Textから3D Model、AI Rigging、Neural Layer、LoRA等を提供するCloud-based 3D Toolsetである。
- AnimationはFBX、USD、Maya、Blender、Unreal等へExportでき、Original Character/Rigも使用可能である。
- Static Camera AI Mocapは固定Cameraと平坦な地面を推奨し、足滑り軽減とOcclusion部分のMotion予測を行う。
- Game利用例はMob motion、Hand-key前段、Cutscene、Previsualizationで、Maya HumanIK等を通じRetarget・修正する。
- 資料はCreatorが主導権を持つAIと安全性を重視している。

## Recommended workflow

1. **External brief**機密を含まないShot、Motion、Character条件。
2. **Generate**Mocap/Model/Rigの候補を作る。
3. **DCC review**Retarget、Foot lock、Silhouette、Topology、Rigを修正。
4. **Safe import**FBX/USDをStagingへImportし、Dependencyを検査。
5. **Unity integration**Avatar、Compression、Event、Root Motionを社内で調整。

## Production contract

| 領域 | 必須 | 禁止 |
| --- | --- | --- |
| Input | 権利、契約、機密、人物同意を確認。 | 会社Projectの未公開映像を無許可Upload。 |
| Output | Format、Scale、Axis、Bone、Frame rate、License。 | 生成物を無検査で本番Assetへ置換。 |
| Quality | Foot sliding、Occlusion、Contact、Facial、Topology。 | Neural enhancementを原Geometry品質と混同。 |
| Integration | Staging Import、Diff、Human approval。 | 自動Project Settings変更。 |

## Failure signatures

### 足が滑る

Camera固定、Floor、Contact、Retarget、Root Motionを確認。

### RigがUnityで崩れる

Bone count、Hierarchy、Avatar mapping、Scale、Bind poseを確認。

### 見た目は良いが編集不能

Topology、UV、Rig、BlendShape、Source/Licenseを確認。

## Validation

DCCでMotion curve、Contact、Retargetを確認し、Unity Staging SceneでAvatar、Compression、Loop、Root Motion、Performance、License metadataを検証する。

## Primary resource

RES-20260724-003
