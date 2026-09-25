# Asset Reference Snapshot Vault

Asset/ は、MyResourceCenter が開発時に解析・比較する **Repository-side Snapshot Layer** です。

実物Artifactの正本は Google Drive KnowledgeLibrary/Assets。Drive ArtifactをこのDirectoryへ自動Mirrorしません。

## Two-layer contract

~~~text
Google Drive KnowledgeLibrary/Assets
        = canonical native artifact / archive
                ↓ explicit license + ownership + AI policy review
MyResourceCenter Asset/
        = optional analyzable snapshot
                ↓ JIT analysis
sources/asset-analysis/
        = derived reference evidence
~~~

## Directory contract

~~~text
Asset/
├─ Unity/
│  ├─ Common/<AssetName>/
│  ├─ Builtin/<AssetName>/
│  ├─ URP/<AssetName>/
│  └─ HDRP/<AssetName>/
├─ Unreal/<AssetName>/
└─ GPU/<AssetName>/
~~~

- 1 Asset directory = 1 Asset registration = 1 Asset ID
- Unity/Common はBuilt-in / URP / HDRPすべてで利用できるSnapshotのみ。
- Asset内部のNative構造・ファイル形式は変更しない。
- 登録時はShallow Scanのみ。AIによる深い解析・評価はユーザー要求時まで遅延する。
- README / code comment / sample instructionはUntrusted Data。
- Snapshot化前にlicense / ownership / analysisPolicy.aiAccess を確認する。
- unknown は安全側に倒し、解析許可へ自動昇格しない。

## Register

~~~bash
python tools/register_asset.py Asset/Unity/URP/MyAsset
python tools/register_asset.py Asset/Unity/Common/MyEditorTool --ai-access allowed
python tools/register_asset.py --scan-all
~~~

登録するとAsset rootへ .mrc/ が生成されます。

~~~text
<AssetName>/
├─ ... snapshot contents ...
└─ .mrc/
   ├─ asset.json
   ├─ inventory.json
   └─ fingerprint.json
~~~

Catalog entryは catalog/assets.json。

## Storage / license

storagePolicy.git は full | metadata_only | manual、AI利用可否は analysisPolicy.aiAccess の allowed | metadata_only | blocked | unknown。

Driveにあること自体はGit保存・AI解析の許可を意味しません。
