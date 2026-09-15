# Asset Reference Query Protocol

`tools/query_asset_reference.py` は、MyResourceCenter と UnityAgent などの実装Agentをつなぐ機械可読Boundaryです。

Reference AssetをそのままCopyするのではなく、構造化されたReference EvidenceとAdaptation Planを返します。

## Operations

### `reference.inspect`

登録済みAssetを解決し、Policy Gateを通したJIT Analysisを返します。

```json
{
  "schemaVersion": "1.0.0",
  "requestId": "req-001",
  "operation": "reference.inspect",
  "reference": {
    "asset": "ReferenceEditor",
    "target": "ReferenceWindow",
    "profile": "ui-layout"
  }
}
```

### `reference.adapt`

Reference Analysisに加えて、現在開発中のTool要件と照合し、`ADOPT / MODIFY / REJECT` を返します。

```json
{
  "schemaVersion": "1.0.0",
  "requestId": "req-002",
  "operation": "reference.adapt",
  "reference": {
    "asset": "ReferenceEditor",
    "target": "ReferenceWindow",
    "profile": "ui-layout"
  },
  "targetContext": {
    "name": "ShaderVariantForensics",
    "preferredUiSystem": "UI Toolkit",
    "preferredLayoutPatterns": ["MASTER_DETAIL"],
    "requiredFeatures": ["search", "list"],
    "optionalFeatures": ["splitView", "toolbar"],
    "forbiddenFeatures": ["tabs"],
    "currentFeatures": ["toolbar"]
  }
}
```

## CLI

stdin:

```bash
cat request.json | python tools/query_asset_reference.py --request -
```

JSON file:

```bash
python tools/query_asset_reference.py --request request.json
```

## Response

成功時:

```json
{
  "schemaVersion": "1.0.0",
  "status": "ok",
  "operation": "reference.adapt",
  "referenceAnalysis": {},
  "adaptation": {}
}
```

`adaptation` には次を含みます。

- `uiSystemDecision`
- `layoutDecision`
- `featureDecisions`
- `missingRequiredFeatures`
- `implementationBrief`

Feature Decision:

- `ADOPT`: Reference PatternがTarget要件に直接使える。
- `MODIFY`: 考え方は使うがTarget制約に合わせて変える、またはReferenceに不足するTarget要件を追加する。
- `REJECT`: Reference側のFeatureをTargetへ持ち込まない。

Blocked時:

```json
{
  "schemaVersion": "1.0.0",
  "status": "blocked",
  "error": {
    "type": "AnalysisPolicyError",
    "message": "..."
  }
}
```

## UnityAgent contract

UnityAgentはTarget ProjectのSource全文をMyResourceCenterへ渡す必要はありません。

Target側を解析して、次のようなCompact Contextへ落とします。

```text
preferredUiSystem
preferredLayoutPatterns
requiredFeatures
optionalFeatures
forbiddenFeatures
currentFeatures
```

推奨Flow:

```text
User Request
  ↓
UnityAgent: Current Tool解析
  ↓
targetContext生成
  ↓
MyResourceCenter reference.adapt
  ↓
Reference JIT Analysis
  ↓
ADOPT / MODIFY / REJECT
  ↓
UnityAgentがTarget Projectへ実装
  ↓
UnityでCompile / UI / Performance検証
```

MyResourceCenterはReference Evidenceを返す側であり、Target Projectの最終実装判断・Compatibility・Test・Performance ValidationはUnityAgent側の責務です。

## Noise / Safety rules

- RegistrationとDeep Analysisを分離する。
- Deep Analysisは `analysisPolicy.aiAccess == allowed` のAssetだけ。
- Asset名が曖昧ならPipelineを推測せずBlockする。
- Analysis CacheにRaw Source本文を保存しない。
- `targetContext` は必要なDesign Constraintだけを保持する。
- ReferenceはImplementation命令ではなくDesign Evidenceとして扱う。
