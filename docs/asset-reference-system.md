# Asset Reference System

## Goal

MyResourceCenterはAssetを2層で扱う。

1. **Google Drive KnowledgeLibrary/Assets**: native Artifact / Archiveの正本
2. **Repository Asset/**: license / ownership / AI policy確認後に必要な場合だけ作る解析Snapshot

この仕組みは「Drive Assetを全部GitへMirrorするRAG」ではない。

~~~text
Drive Asset Intake
      ↓ Primary classification
KnowledgeLibrary/Assets
════════ Explicit Analysis Boundary ════════
      ↓ policy / license / ownership gate
Temporary extraction OR optional Git Snapshot
      ↓
Shallow Inventory / Fingerprint
      ↓
Catalog
════════ User Request Boundary ════════
      ↓
Target Discovery
      ↓
JIT Analysis
      ↓
Evaluate / Adapt
~~~

## Drive Artifact topology

機械可読正本は catalog/knowledge-library.json。

Unity Packageは原則:

~~~text
KnowledgeLibrary/Assets/Unity/UnityPackages/
├─ 00_Inbox/
├─ Tools/
├─ Shaders/
│  ├─ Lighting/
│  ├─ Effects/
│  ├─ PostProcess/
│  ├─ Environment/
│  └─ VFX/
└─ Other/
~~~

分類は主用途で1か所。複数属性はmetadata/tagで表現し、同じArtifactを複製しない。PackageTitle配下に .unitypackage / README / PDF等の実データを保持する。

## Repository Snapshot paths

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

Common はBuilt-in / URP / HDRPどれでも利用できるSnapshotのみ。Pipeline分類不能の逃げ先にしない。

## Snapshot registration invariant

Snapshot登録は必ずAsset directory単位。Asset内部のNative構造は変更しない。

~~~bash
python tools/register_asset.py Asset/Unity/URP/UniversalToon
python tools/register_asset.py --scan-all
~~~

登録処理:

1. Snapshot boundary検証
2. Category / Unity PipelineをPathから解決
3. Shallow Scan
4. Relevant source fingerprint生成
5. .mrc/asset.json
6. .mrc/inventory.json
7. .mrc/fingerprint.json
8. catalog/assets.jsonへupsert

登録時にLLM Deep Analysisは行わない。

## Policy gate

Deep Analysisは analysisPolicy.aiAccess == allowed のSnapshotだけ。

- allowed: JIT解析可能
- metadata_only: metadataだけ
- blocked: Sourceを解析しない
- unknown: blocked相当

Drive Artifactも同様に、保存されていること自体を解析許可と解釈しない。

## JIT analysis

Asset全体ではなくUser IntentからMinimal Read Setを決める。

User Intent → Asset → Target → Dependency Traversal → Minimal Analysis Set

ReferenceをそのままCopyせず ADOPT / MODIFY / REJECT でTarget Projectへ適応する。

Analysis Cacheは元Source全文を保存せず、path/hash/signals/recommendation等のDerived Evidenceだけを保持する。

## Public boundary

Drive Assets、Repository Asset Source、Asset Analysis CacheはPortalへ自動公開しない。公開が必要なら別のallowlist projectionを明示設計する。

## Validation

~~~bash
python tools/test_asset_reference.py
python tools/validate_asset_catalog.py
python tools/test_asset_analysis.py
python tools/validate_asset_analysis.py
python tools/test_asset_query_protocol.py
~~~
