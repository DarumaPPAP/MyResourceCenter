# Knowledge Organization / Health 2.0

## Scope

この文書はMyResourceCenter Next Generation StrengtheningのPR2で追加する以下の正本Contractを定義する。

- `catalog/relations.json`
- `catalog/collections.json`
- `tools/validate_relations.py`
- `tools/validate_collections.py`
- `tools/generate_health_report.py`

PR2ではEvidence / Search Index / Cross Repository Lineage / Portal Detail UIは実装しない。

## Knowledge Relations

RelationはAIがSourceを単独の点ではなくKnowledge Networkとして辿るための明示Edgeである。

使用可能なRelation Typeは以下だけに限定する。

- `related`
- `extends`
- `contrasts`
- `alternative`
- `implements`
- `derivedFrom`
- `supersedes`
- `validates`

`related` / `contrasts` / `alternative` は対称Relationとして扱う。同じ2 Resourceを逆向きに重複登録してはいけない。

`extends` / `implements` / `derivedFrom` / `supersedes` / `validates` は方向を持つ。

RelationはCatalogに存在するResource IDだけを参照する。未知ID、self relation、同一Relationの重複は禁止する。

Relationが存在しないSourceを低品質扱いしない。Relation Coverageは改善余地を示すHealth指標であり、削除・Merge Gateの根拠ではない。

## Collections

CollectionはRelation Graphとは別に、人間が技術を読む順序・目的別に辿るReading Guideとして扱う。

使用可能なRole:

- `foundation`
- `overview`
- `implementation`
- `production-case`
- `optimization`
- `failure-case`
- `research`
- `advanced`

同一Collection内で同じResourceを重複登録しない。

初期Collection:

- Temporal Rendering
- GPU Driven Rendering
- Order Independent Transparency
- Mobile Rendering
- Character Rendering
- Voxel / Geometry
- Unity ECS
- Shader Optimization
- Rendering Architecture
- Game Development AI
- AI Agent Engineering
- Development Tools

OITは現時点で安全に紐づけられるCatalog Resource IDが不足するため空Collectionとして保持する。資料内容からResource IDを推測生成しない。

## Document ID boundary

現行`catalog/documents.json`は内部Document IDを正本化していないため、PR2のRelation / Collectionは既存`catalog/resources.json`のResource IDのみを参照する。

Document Section / Evidence / stable Document IDを含む直接参照はPR3のAI Retrieval設計で扱う。PR2で仮のDOC IDを生成しない。

## Knowledge Health 2.0

HealthはValidationとは別物とする。

```text
Validation
壊れているか

Health
改善余地があるか
```

Health ScoreをMerge Gateとして使用しない。

主要Metric:

- Source Reachability
- Source Integrity Baseline Coverage
- Metadata Completeness
- Taxonomy Compliance
- Knowledge Depth
- Knowledge Freshness
- Relation Coverage
- Collection Coverage
- Original Metadata Integrity
- Original SHA-256 Coverage
- Knowledge Note V2 Migration

### Relation Coverage

1本以上のRelation edgeへ接続されたResource数 / 全Resource数。

Average Relations / Resourceはincident edge数をResource数で割る。

### Collection Coverage

1つ以上のCollectionへ参加するResource数 / 全Resource数。

### Knowledge Depth

内容をAIが主観採点しない。

移行状況を把握するため、透明なProxyとして以下を使用する。

- V2 = 1.0
- V1 = 0.5
- unmarked = 0.0

この値は技術品質そのものを意味しない。

### Knowledge Freshness

UnknownをCurrentとして扱わない。

最初に`Current/Aging/Stale`のいずれかまで確認されたSourceのCoverageを表示する。

### Overall

利用可能な%指標の単純平均を情報用途で表示する。

- Merge Gateにしない
- Source削除判断に使わない
- Validation緩和理由にしない

## Safety

以下は禁止する。

- RelationがないSourceの自動削除
- Collection未所属Sourceの自動削除
- Health Scoreを理由にKnowledge本文を自動変更
- AIによるRelation Typeの無制限追加
- 推測だけによるRelation大量生成
- Collection Coverageを上げるためだけの無意味な紐づけ
- Healthを通すためのValidation rule緩和

Relation / CollectionはSource Factへの到達性を高める補助構造であり、Source of Truthそのものを置き換えない。
