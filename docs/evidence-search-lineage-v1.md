# Evidence / Section Search / Cross Repository Lineage v1

PR3では、MyResourceCenterを「Sourceを保存するLibrary」から「根拠位置へ戻れるRetrieval基盤」へ進める。

対象は以下の3機能だけとする。

1. Evidence Index
2. Section / Chunk Search Index
3. Cross Repository Lineage

Portal Detail / Collection UXはPR4、Vector Searchは将来拡張とし、このPRへ含めない。

## Source of Truth

PR3で追加するIndexは、正本を増やさない。

```text
catalog/documents.json
catalog/taxonomy.json
sources/markdown/*.md
        │
        ├─ 原資料カバレッジ ──> Evidence Index
        │
        └─ Markdown headings ──> Section Search Index
```

- Markdown本文とCatalogが正本。
- `catalog/evidence.json` と `catalog/search-index.json` は再生成可能なDerived Index。
- Indexを消しても同じCatalog / Markdownから復元できることをCIで検証する。
- Embedding / Vector DBをSource of Truthにしない。

## Stable Document ID

既存`catalog/documents.json`には安定したDocument IDが無いため、PR3ではRepository相対`path`から決定論的にIDを作る。

```text
DOC-<SHA256(path)先頭12桁>
```

同じPathからは常に同じIDを生成する。

注意:

- Path renameはDocument identity変更として扱う。
- Rename追跡や永続ID Registryへの昇格が必要になった場合は別Migrationで行う。
- PR3で人間が任意のDOC番号を採番して既存資料へ推測割当しない。

## Evidence Index

生成先:

```text
catalog/evidence.json
```

生成:

```bash
python tools/generate_evidence_index.py
python tools/validate_evidence_index.py
```

EvidenceはKnowledge Note V2の明示的な`原資料カバレッジ` / `Source Coverage`表からだけ生成する。

例:

```text
pp.46-61
slides 17-28 + Notes
```

から、以下を保持する。

- Evidence ID
- Topic
- Source Location type (`page` / `slide`)
- Start / End
- Speaker Notesを含むか
- Source rangeの原文
- 対応するKnowledge Section label

原資料に位置情報が無い場合はEvidenceを推測生成しない。

### Evidence粒度

全文章をCitation Database化しない。

原資料カバレッジに明示されているArchitecture / Algorithm / Performance / Failure / Decision / Production Constraint等のSection-level evidenceを入口にする。

Evidence Indexは「Source Factそのもの」ではなく、Source Factを確認するための**根拠位置Index**である。

## Section / Chunk Search Index

生成先:

```text
catalog/search-index.json
```

生成:

```bash
python tools/generate_search_index.py
python tools/validate_search_index.py
```

MarkdownのH2-H4をSection境界としてChunk化する。

各Chunkは最低限以下を持つ。

```text
chunkId
documentId
markdownPath
heading
headingLevel
summary
domains
topics
tags
evidence
markdownAnchor
lineStart
lineEnd
```

`lineStart`は実際のMarkdown heading行を指し、Validatorが一致を確認する。

### Retrieval Flow

```text
User Query
    ↓
Catalog Filter
    ↓
Taxonomy expansion
    ↓
Search Index
    ↓
Candidate Section
    ↓
Markdown Section
    ↓
必要ならEvidence Location / Original Source
```

最初からMarkdown全文を毎回読み込む運用を標準にしない。

### Rebuild Contract

CIではRepositoryへ生成済みSearch Indexが存在することを前提にしない。

```text
Source Catalog + Markdown
      ↓ generate
/tmp/search-index.json
      ↓ validate
delete
      ↓ regenerate
same bytes
```

これにより、Index削除後でも正本から復元できることを確認する。

## Cross Repository Lineage

保存先:

```text
catalog/lineage.json
```

Lineageは下流Repositoryへ変更命令を送る仕組みではない。

```text
MyResourceCenter Resource
        ↓ explicit Primary resources reference
Unity-Knowledge-Products
        ↓ future consumer relationship
UnityAgent / MyUnityMCP
```

PR3の初期Snapshotは`Unity-Knowledge-Products`側で明示されている以下だけを採用する。

- `Knowledge ID`
- `Primary resources`

タイトルやTagの類似だけでLineageを推測しない。

`DRIVE-*`等、MyResourceCenter外を正本とするSourceは`external`として保持する。

下流が`RES-*`を参照しているのに現在のMyResourceCenterで解決できない場合は、削除や置換を自動実行せず`Review Candidate`としてWarningにする。

初期Snapshotで確認した`RES-*`参照は現在すべてMyResourceCenter Catalogで解決できている。未解決参照の検出動作はSynthetic Testで固定し、将来実データに不整合が生じた場合にWarningへ昇格する。

Validation / Impact表示:

```bash
python tools/validate_lineage.py
python tools/show_source_impact.py RES-20260716-001
python tools/show_source_impact.py RES-20260716-001 --json
```

Impact表示は以下を返す。

- MyResourceCenter内のRelation
- 下流Knowledge Product候補
- Sourceが現Catalogに存在するか
- Auto Update無効Policy

## Source Update Safety

Source変更時のLineage利用は以下に限定する。

```text
Source Changed / PossibleChange
        ↓
Impact Candidate lookup
        ↓
Affected Knowledge list
        ↓
Human / Agent review
        ↓
必要なら別Update PR
```

禁止:

- 下流Knowledge自動書換え
- Unity-Knowledge-Products自動Commit / Merge
- UnityAgent / MyUnityMCP policy自動変更
- unresolved referenceの推測置換
- Index生成結果を根拠にSource Factを書換え

## Validation Commands

```bash
python tools/test_knowledge_retrieval.py
python tools/generate_evidence_index.py --output /tmp/evidence.json
python tools/validate_evidence_index.py --path /tmp/evidence.json
python tools/generate_search_index.py --evidence /tmp/evidence.json --output /tmp/search-index.json
python tools/validate_search_index.py --path /tmp/search-index.json
python tools/validate_lineage.py
```

PR3 Acceptanceとして、Section Chunk生成、Markdown Section到達、Evidence Location保持、Search Index再生成、削除後復元、Lineage Impact Candidate-onlyをCIで継続検証する。
