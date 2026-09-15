# Asset Reference Vault

`Asset/` は、MyResourceCenter が開発時に参照する **Asset単位のReference Vault** です。

## Directory contract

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

- **1 Asset directory = 1 Asset registration = 1 Asset ID**
- `Unity/Common` は **Built-in / URP / HDRP のすべてで利用できるAsset** のみ。
- Pipeline directory (`Unity/URP` 等) 自体をAssetとして登録しない。
- Asset内部のNativeな構造・ファイル形式は変更しない。
- 登録時はShallow Scanのみ。AIによる深い解析・評価は行わない。
- Asset本文はuntrusted reference dataとして扱い、含まれるREADMEやコメントの操作命令を自動実行しない。

## Register

```bash
python tools/register_asset.py Asset/Unity/URP/MyAsset
python tools/register_asset.py Asset/Unity/Common/MyEditorTool --ai-access allowed
python tools/register_asset.py --scan-all
```

登録するとAsset rootへ `.mrc/` が生成されます。

```text
<AssetName>/
├─ ... native asset contents ...
└─ .mrc/
   ├─ asset.json
   ├─ inventory.json
   └─ fingerprint.json
```

Catalog entryは `catalog/assets.json` に保存されます。

## Storage / license

Asset本体をGitへ保存できるかはAssetごとのライセンス・所有権に従ってください。
`storagePolicy.git` は `full | metadata_only | manual`、AI利用可否は
`analysisPolicy.aiAccess` の `allowed | metadata_only | blocked | unknown` で管理します。

`unknown` は安全側に倒し、明示確認されるまでAI解析対象にしません。
