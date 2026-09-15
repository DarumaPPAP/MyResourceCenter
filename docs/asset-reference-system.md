# Asset Reference System

## Goal

MyResourceCenterにUnity / Unreal / GPUの参考Assetを **Asset単位** で登録し、
開発依頼で明示的に参照された時だけ必要箇所を分析できる基盤を提供する。

この仕組みは「Assetを全部Knowledge化するRAG」ではない。

```text
Asset Registration
      ↓
Shallow Inventory / Fingerprint
      ↓
Catalog
════════ User Request Boundary ════════
      ↓
Target Discovery
      ↓
Policy Gate
      ↓
Cache lookup
      ↓
Just-In-Time Analysis
      ↓
Evaluate / Adapt
```

## Canonical paths

```text
Asset/
├─ Unity/
│  ├─ Common/<AssetName>/
│  ├─ Builtin/<AssetName>/
│  ├─ URP/<AssetName>/
│  └─ HDRP/<AssetName>/
├─ Unreal/<AssetName>/
└─ GPU/<AssetName>/
```

### Unity/Common

`Common` は曖昧な「その他」ではない。

**Built-in / URP / HDRP のどのRender Pipelineでも利用できるUnity Asset**
という意味に固定する。

Editor extension、Inspector、Build toolなどPipeline非依存のAssetは通常ここに入る。
複数Pipeline対応でも、実質的に特定PipelineをPrimaryとしている場合はPrimary側へ置く。

## Registration invariant

登録は必ずAsset directory単位。

Valid:

```text
Asset/Unity/URP/UniversalToon/
Asset/Unity/Common/OdinInspector/
Asset/Unreal/ExamplePlugin/
Asset/GPU/GPUCullingSample/
```

Invalid:

```text
Asset/Unity/URP/
Asset/GPU/
Asset/Unity/URP/UniversalToon/Editor/
```

Asset内部の構造はMyResourceCenter側から規定しない。
`.unitypackage`、UPM package、Unity Project、Unreal Plugin、Unreal Project、
ZIP、SDK Sample、Git cloneなどNative形式を維持する。

## Registration

```bash
python tools/register_asset.py Asset/Unity/URP/UniversalToon
```

または全Canonical Root直下を走査:

```bash
python tools/register_asset.py --scan-all
```

登録処理:

1. Asset boundary検証
2. Category / Unity PipelineをPathから解決
3. Shallow Scan
4. Relevant source fingerprint生成
5. `.mrc/asset.json`
6. `.mrc/inventory.json`
7. `.mrc/fingerprint.json`
8. `catalog/assets.json`へupsert

登録時にLLM解析は行わない。

## Shallow scan

軽量Scannerは以下をInventory化する。

- file count / byte count
- extension count
- archive presence
- Unity EditorWindow候補
- UI Toolkit / IMGUIヒント
- shader / compute shaderヒント
- Unreal `.uplugin` / `.uproject`
- CUDA / Vulkan / DirectXヒント

これは「実装が良い」「採用すべき」などの評価ではない。

## Identity

Asset IDはPathから分離する。

```text
AST-UNITY-XXXXXXXXXXXX
AST-UNREAL-XXXXXXXXXXXX
AST-GPU-XXXXXXXXXXXX
```

`.mrc/asset.json` がAssetと一緒に移動する限り、再登録時も同じIDを保持する。
Pipeline分類を後から変更してもIDを作り直さない。

## Policy gate

`analysisPolicy.aiAccess`:

- `allowed`: 明示許可済み。必要時にAI解析可能。
- `metadata_only`: Catalog / `.mrc` metadataだけ利用可能。
- `blocked`: Asset本文をAI解析へ渡さない。
- `unknown`: 未確認。`blocked`相当として扱う。

Policy sourceは `security/asset-ai-policy.json`。

## Git storage

`storagePolicy.git`:

- `full`: Asset本体をGit管理する前提。
- `metadata_only`: Asset metadataのみ共有する前提。
- `manual`: 利用者がAssetごとに判断する。

Commercial AssetをGitへ追加してよいことを意味する設定ではない。
ライセンス上の許可確認は別途必要。

## JIT analysis (next layer)

v1ではRegistration / Discovery基盤までを実装する。
深い解析ではAsset全体を読むのではなく、

```text
User Intent
  ↓
Asset
  ↓
Target
  ↓
Dependency Traversal
  ↓
Minimal Analysis Set
```

とする。

例:

「Asset XのMainWindowみたいなLayoutでEditorWindowを作って」

1. `Asset X`をCatalogから解決
2. `.mrc/inventory.json`からEditorWindow候補取得
3. AI Policy Gate
4. MainWindowと直接依存するUXML/USS/C#だけ取得
5. Layout / Interactionを分析
6. 現在のEditorWindowと比較
7. `ADOPT / MODIFY / REJECT`で適応
8. Analysis Cacheへ保存

ReferenceをそのままCopyする運用にはしない。

## Validation

```bash
python tools/test_asset_reference.py
python tools/validate_asset_catalog.py
```

CIでも同じ検証を行う。
