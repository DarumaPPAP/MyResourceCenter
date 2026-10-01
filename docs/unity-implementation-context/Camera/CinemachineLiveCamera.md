# Cinemachine Live Camera

> ライブ・Character Viewer・自由撮影Cameraを、Shot切替、Follow/LookAt、Track Dolly、Physical Camera、DOF、視線誘導、Collisionの独立機能として組み立てる。

- Knowledge ID: `camera.cinemachine_live_camera`
- Evidence maturity: **High**
- Context: Cinemachine 2/Timeline cases
- Primary resources: `RES-20260714-008`, `RES-20260714-013`, `RES-20260724-009`

---
## Source-derived facts

- IDOLY PRIDE 360°ライブではAuto、Audience、Dedicated、Stage、Droneの5系統を切り替える。
- Cinemachine Track、Priority、LookAt、Track Dolly、Extension、DOF focus、身長補正を組み合わせる。
- Dedicated CameraはFollow/LookAtとDamping/DeadZoneで激しいMotionでも酔いにくくする。
- Humanoid LookAtで目・頭・上半身の重みと有効角度を調整し、Animation C# JobsでLookAt前角度を取得する。
- Character Viewer事例では距離と焦点距離を連動させ、近距離の顔・体のPerspective distortionを抑える。

## Camera systems

| 用途 | 機能 | 主な制約 |
| --- | --- | --- |
| Auto | Timeline/Cinemachine Track。 | Shot authoringとHeight補正。 |
| Audience/Stage | LookAt、Track Dolly、Position preset。 | Stage geometryとOcclusion。 |
| Dedicated | Follow、LookAt、DOF、Gaze。 | Motion sickness、顔中心。 |
| Drone | Rigidbody、Collision、Manual input。 | Character capsule、Bounds、操作性。 |

## Extension contract

- Pipeline stage（Body/Aim/Noise/Finalize相当）と適用順を固定する。
- Height、Focus、Orbit等の補正を一つの巨大Extensionへ集約しない。
- Cinemachine 2と3のAPI差を確認し、記事コードを直訳しない。
- Camera切替時のBlend、DOF、LookAt、Input ownershipをTestする。

## Failure signatures

### 顔が歪む

近距離FOV、Focal length、Camera distance、Physical Cameraを確認。

### 視線が不自然

Head/Eye/Body weight、有効角度、Enable/Disable blendを確認。

### Cameraが跳ぶ

Priority、Director active、Blend、Extension order、Previous stateを確認。

## Validation

身長差、Dance motion、Camera切替、Collision、近距離、DOF、LookAt範囲、入力切替を固定Sequenceで確認し、酔い・画角・注視精度を人間評価する。

## Primary resources

RES-20260714-008、RES-20260714-013、RES-20260724-009
