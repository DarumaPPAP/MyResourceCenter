# Timeline Post Effects

> Timeline ClipとVolumeProfileの生成・複製・削除・Blendを同期し、演出データをClip単位で再利用可能にするEditor Tool設計。

- Knowledge ID: `tools.timeline_post_effects`
- Evidence maturity: **High**
- Context: Editor-only / SubAsset lifecycle
- Primary resources: `RES-20260714-009`

---
## Source-derived facts

- QualiArts事例は2つのVolumeでProfileをBlendし、Timeline Clip操作とVolumeProfileのLifecycleをTrackEditorで同期する。
- ProfileをSubAssetとして一括管理し、Clip生成・複製・削除に追従させる。
- Editor API、Undo、AssetDatabase、SubAsset参照の整合が実装難所となる。

## Lifecycle model

1. **Create**Clip生成時にProfileを作り所有関係を記録。
2. **Duplicate**共有かDeep copyかを明示。
3. **Edit**Inspector、Undo、Dirty、Saveを同期。
4. **Delete**他Clip参照を確認してSubAssetを削除。
5. **Runtime**Clip weightをVolume blendへ変換。

## Implementation contract

| 領域 | 必須 | 禁止 |
| --- | --- | --- |
| Ownership | ClipとProfileの1:1/共有を明示。 | 参照数不明で削除。 |
| Editor | Undo、SerializedObject、AssetDatabaseを使用。 | Runtime AssemblyからUnityEditor参照。 |
| Blend | Clip weight、Overlap、Default stateを定義。 | Controllerを追加して状態を二重管理。 |
| Migration | 既存Timeline/ProfileのUpgradeを用意。 | 自動で全Assetを書換え。 |

## Failure signatures

### 複製後に両方変わる

Profileが共有参照のまま。Deep copy方針を確認。

### 削除でMissing

SubAsset参照数、Undo順、AssetDatabase Saveを確認。

### RuntimeでBlendしない

Playable weight、Volume priority、Layer/Camera Maskを確認。

## Validation

Create/Duplicate/Move/Trim/Overlap/Delete/Undo/Redo/Domain Reload/BuildをEditMode Testし、RuntimeではTimeline seek、Loop、Camera切替を確認する。

## Primary resource

RES-20260714-009
