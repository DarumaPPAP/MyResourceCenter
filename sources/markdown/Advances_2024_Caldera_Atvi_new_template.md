# Caldera — Call of Duty: Warzone OpenUSD データセット

**結論:** Caldera は「ゲーム用巨大シーンを OpenUSD へどう落とし込み、第三者が実際のプロダクション規模を観察・検証できる形にするか」を学ぶための実データセットである。重要なのは単なるアセット配布ではなく、約1,750万 Primitive級のWorld、Material / Texture、Player Dataを、階層・Payload・変換処理を含むUSD構造として公開している点にある。

本Noteでは、SIGGRAPH Advances 2024のCaldera資料から、巨大シーン構造、データ変換、Player Dataの3点を実装・検証視点で再構成する。

## 適用範囲

この資料が特に有効なのは次の用途。

- OpenUSDをゲーム開発のScene / Asset interchangeへ導入する設計
- 大規模WorldのHierarchy、Payload、遅延ロード設計の比較材料
- 独自Engine FormatからUSDへ変換するExporter / Converter設計
- DCC、Offline Tool、Validation Tool向けの実データ検証
- GeometryだけでなくGame / Player Dataも含む交換形式の検討
- 巨大Sceneを扱うImporterのMemory / Traversal / Filtering性能試験

Caldera自体は特定のUnity実装手順を示す資料ではない。Unityへ適用する場合は、USD側の構造とUnity側のScene / Prefab / Addressables境界を別途設計する。

## 1. Calderaが提供するもの

CalderaはCall of Duty: WarzoneのCaldera mapを題材にしたOpenUSD Datasetで、実際のAAA Production規模に近いScene Dataを外部へ提供することを目的としている。

小規模なUSD Sampleと違い、ここでは「実際に巨大データを読み込んだときに何が起きるか」を検証できることが価値になる。Importerが数千Objectでは問題なくても、数千万Primitive級ではTraversal、Layer Composition、Material Resolution、Texture I/Oなど別のボトルネックが露出する。

![Caldera Scene Statistics](images/caldera__statistics_reconstructed_ja.svg)

資料で示される代表規模は以下。

| 項目 | 規模 |
|---|---:|
| Disk Size | 約5.1 GB |
| Files | 25,207 |
| Primitives | 17,468,385 |
| Materials | 1,978 |
| Unique image textures | 3,686,799 |
| Unique texture sets | 2,432,761 |

これらは「一般的なUSD Sceneはこの規模」という主張ではなく、Caldera datasetの規模を理解するためのSource値として扱う。

## 2. 巨大SceneではHierarchyそのものが性能設計になる

巨大Worldを単一のFlatなSceneとして扱うと、読み込み、探索、変更、Visibility判断のいずれも高コストになりやすい。Caldera資料ではRoot Layer以下を複数の意味的な階層へ分け、必要なデータをPayloadとして遅延展開できる構造が重要になる。

概念的には次のように考えられる。

```text
Root Layer
├─ XMODEL
│  └─ static / reusable model data
├─ MAPENTITIES
│  └─ placed world entities
└─ XANIM
   └─ animation-related data
```

USD Payloadは「参照関係だけ先に知り、重い実体は必要になった時点でLoadする」境界として使える。これはゲームEngineのStreaming CellやAddressablesと完全に同じ仕組みではないが、**巨大Worldではデータ境界を先に設計し、全量展開をDefaultにしない**という考え方は共通する。

## 3. Payloadの意味

Payloadを単なるFile分割と考えると設計を誤りやすい。

重要なのは以下。

1. RootからScene全体の存在を把握できる
2. 重いSubtreeは未展開のまま保持できる
3. Tool側が目的に応じて必要部分だけLoadできる
4. Layer / Asset単位でInspectionやValidationを分離できる

例えばMaterial監査だけをしたいToolが、全Animationや全Geometryを完全展開する必要はない。逆にSpatial Validationを行うならPlacement情報を優先してLoadする。

この「目的に応じて必要なデータだけ展開する」という思想が、大規模DatasetをToolingへ使う際の本質になる。

## 4. 独自Game FormatからOpenUSDへ変換する

Calderaは元からUSDで制作されたSceneをそのまま配布したものではなく、Production側のデータを公開可能なUSD表現へ変換する工程を持つ。

![Caldera Conversion Pipeline](images/caldera__conversion_reconstructed_ja.svg)

実装上は次のようなPipelineとして理解するとよい。

```text
Internal Game Data
        ↓
Source-specific Reader
        ↓
Semantic Conversion
  ├─ Model / Mesh
  ├─ Placement / Entity
  ├─ Material / Texture
  ├─ Animation
  └─ Game / Player Data
        ↓
USD Schema / Layer / Payload Authoring
        ↓
Validation
        ↓
Portable Caldera Dataset
```

ポイントは、Binaryを機械的に別形式へCopyすることではない。Source側の意味をUSDのPrimitive、Attribute、Relationship、Layer、PayloadへどうMappingするかを決める必要がある。

## 5. Converterで最初に固定するContract

独自Format→USD Converterを作るなら、最初に少なくとも次を固定する。

```text
Coordinate System
Unit Scale
Transform Convention
Asset Identity
Material Identity
Texture Reference Rule
Animation Time / Sampling
Entity Identity
Layer Ownership
Payload Boundary
Missing Data Policy
```

このContractが曖昧だと、Geometryは表示できても、Animationがずれる、Material参照が重複する、Instanceが展開される、World座標が壊れるなどの事故につながる。

## 6. GeometryだけではProduction Sceneを再現できない

Caldera資料で重要なのがPlayer Dataである。

![Caldera Player Data](images/caldera__player_data_reconstructed_ja.svg)

ゲームWorldの意味はMeshだけでは決まらない。実際にはDynamic Entity、Animation、Gameplay上の設定、配置情報などがSceneの挙動を構成する。

そのため交換形式を設計するとき、次の2層を分けて考える必要がある。

```text
Visual Scene
├─ Mesh
├─ Material
├─ Texture
└─ Transform

Game Semantics
├─ Entity identity
├─ Dynamic state / category
├─ Animation relation
├─ Player / gameplay data
└─ Runtime-specific configuration
```

OpenUSDへ何でもRuntime Stateとして埋め込むべき、という意味ではない。どこまでをPortable Authoring Dataとして残し、どこからをEngine固有Runtime Dataとして切るかが設計判断になる。

## 7. Asset Identityを潰さない

巨大SceneでImporterを実装するとき、すべてをUnique Mesh / Unique Materialへ展開するとMemoryとBuild Sizeが急増する。

CalderaのようなDatasetを使う場合は、少なくとも次を観察する。

- 同一Assetの参照回数
- Instance可能なGeometry
- Material共有率
- Texture Setの重複
- Layer間の参照
- Payload単位の再利用

Importer評価では「Sceneを表示できた」で終わらず、SourceのIdentityがDestinationでも適切に共有されているか確認する。

## 8. Tool検証用Datasetとしての使い方

Calderaの価値は、特定Rendering Algorithmの正解データではなく**巨大World用Toolを壊す入力**として強い点にある。

例えば次を試せる。

### Importer Stress Test

```text
計測:
- First open time
- Payload open time
- Traversal time
- Peak memory
- Material resolution time
- Texture metadata scan time
- Incremental re-import cost
```

### Scene Analyzer

```pseudo
for each selected payload:
    open payload
    collect primitive count
    collect referenced assets
    detect duplicated material identities
    detect unresolved references
    close payload when no longer needed
```

全Sceneを常に展開する実装と、対象Payloadだけ処理する実装を比較すると、Tool Architectureの差が明確になる。

## 9. Unityへ持ち込む場合の考え方

以下は資料そのものの仕様ではなく、Calderaから導けるUnity向け応用案。

USDのPayload境界をそのままUnity Sceneへ1:1変換する必要はない。Unity側では用途に応じて、

- Additive Scene
- Prefab / Model Asset
- Addressables Group
- Streaming Cell
- Editor-only Source Asset

などへ変換できる。

重要なのは**Source側の意味的境界を失わず、Runtime向け境界へ再配置する**こと。

例えばEditor Import段階ではUSD Hierarchyを保持し、Build前の変換工程でRuntime用CellへBakeする構成も取れる。

## 10. よくある失敗

### 全Payloadを常にOpenする

Payloadを持っていてもImporterが起動時に全部展開すれば、遅延ロード境界の意味が消える。

### File単位でしかAsset Identityを見ない

USD内のReference / Instance / Layer関係を無視すると、Destination側で重複Assetを大量生成しやすい。

### Geometryだけを成功条件にする

見た目が表示できても、Material、Animation、Entity Semanticsが失われている可能性がある。

### Source固有情報を無理に汎用Schemaへ押し込む

Portableであることと、Sourceの意味を消すことは別。標準Schemaで表現できない情報はCustom Metadataや変換時のSidecar Contractを検討する。

### Datasetの数値を一般化する

CalderaのPrimitive数やFile数はDataset固有。Engine一般のBudgetとして使用しない。

## 11. Representation Decision

この資料では3種類のFigureを残す価値が高い。

1. **Statistics** — Dataset規模を一目で把握する
2. **Conversion Flow** — 独自FormatからUSDへ意味を移す工程
3. **Player Data** — Visual AssetだけでなくGame Semanticsを扱うこと

Figureは元Slideの装飾を複製せず、実装判断に必要な意味だけを再構成している。

## 12. 実装チェックリスト

- [ ] Coordinate / Unit / Transform Conventionを固定した
- [ ] Asset IdentityのMappingを定義した
- [ ] Payload境界を全量Loadしない設計にした
- [ ] Geometry / Material / Texture / Animationの責務を分離した
- [ ] Game / Player Dataの保持範囲を決めた
- [ ] Missing Reference時のPolicyを定義した
- [ ] ImporterのPeak MemoryとTraversal Timeを計測した
- [ ] Shared AssetがDestinationで重複生成されていないか確認した
- [ ] Source Dataset固有値を一般Budgetとして扱っていない
- [ ] Runtime用変換とEditor Source保持を分けて検討した

## 13. Evidence Quality

- Source: `Advances_2024_Caldera_Atvi_new_template.pptx`
- Document ID: `DOC-01794D3365E5`
- Source type: SIGGRAPH Advances 2024 presentation / Activision
- Evidence use: dataset scale、OpenUSD structure、conversion、player data
- Figure policy: source semanticsを保持した再構成図。元SlideのPixel Copyではない。

数値はCaldera資料に示されたDataset値として扱う。Unity向け節はSourceの直接仕様ではなく応用判断として明示的に分離した。

## 参考資料

- `Advances_2024_Caldera_Atvi_new_template.pptx`
- MyResourceCenter Evidence Workspace: `sources/evidence/DOC-01794D3365E5/`
