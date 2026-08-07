# MyResourceCenter

技術資料・Webサイト・PDF/PPTXから変換したMarkdownを集約する **Source Library の正本** です。

## Repository responsibility

```text
Google Drive / Sources / 未登録   ← raw intake
          │
          ├─ Website URL registration
          └─ Document conversion / translation / strengthening / figure extraction
                         ↓
MyResourceCenter                  ← private Source of Truth
          │                          Source Fact / Markdown / Catalog / Skills
          ├─ publish public-safe metadata
          │              ↓
          │      MyResourceCenter-Portal  ← Human Portal / GitHub Pages
          │
          └─ contextualize for Unity
                         ↓
Unity-Knowledge-Products           ← 「Unityで実装するなら」に変換したKnowledge Product
                         ↓ compress execution contract
UnityAgent / MyUnityMCP
```

### MyResourceCenterに置くもの

- 登録済みWebサイトとSource Fact
- PDF/PPTX由来の日本語Markdown
- Markdownに必要な重要図
- PDF/PPTX原本のインベントリとDrive参照
- AIが検索・運用するためのJSON Catalog
- 登録・変換・強化を再現するSkills
- Source LibraryのValidation / Maintenance Tool

### MyResourceCenterに置かないもの

- Human PortalのHTML / CSS / JS
- GitHub PagesのDeploy workflow
- 公開専用Catalogの複製
- 一時的なDeploy trigger / backup file
- 特定Unity Project固有の判断
- 「Unity 6 / URP 17ならどう実装するか」の適用解釈
- Unity実装Contract、禁止事項、Failure Signature
- Project Secret / 顧客情報 / 社内情報

Human Portalは `DarumaPPAP/MyResourceCenter-Portal`、Unity Contextは `Unity-Knowledge-Products` 側で管理します。

## Human Portal

人間向け公開Portalは別Repositoryへ分離しています。

- Repository: https://github.com/DarumaPPAP/MyResourceCenter-Portal
- GitHub Pages: https://darumappap.github.io/MyResourceCenter-Portal/

`MyResourceCenter` 側ではPortal UIを二重管理しません。公開可能なmetadataだけをPortalへ同期します。

## AI Index

AIはHTMLをスクレイピングせず、原則JSON Catalogから対象を絞り込んでMarkdown本文を読みます。

- `catalog/resources.json` — 一般Source RegistryのShard Manifest
- `catalog/websites.json` — 外部WebリソースのShard Manifest
- `catalog/documents.json` — 変換済みMarkdown metadata
- `catalog/originals.json` — PDF/PPTX原本インベントリ
- `catalog/meta.json` — 件数とschema versionの正本

現在件数は `catalog/meta.json` を参照してください。READMEへ件数を重複記載して更新漏れを作らない方針です。

## Documents

- `sources/markdown/` — 変換・日本語化・強化済みMarkdown
- `sources/markdown/images/` — Markdown埋め込み用重要図
- `sources/websites/registered-websites.md` — GitHub上で確認できるWeb一覧
- `sources/originals/README.md` — 原本一覧

> 100 MiBを超えるPPTXが複数存在するため、原本バイナリは通常Gitへ無理に複製せずGoogle Driveを保管場所として維持します。GitHubにはインベントリと変換成果物を置きます。

## Registration Skills

- `.ai/skills/register-website/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `.ai/skills/knowledge-figure-design/SKILL.md` — Knowledge Note向け日本語SVG設計。Architecture / Flow / Sequence / State / ER / Timeline / Chart等27 Diagram Type対応。
- `.ai/skills/library-maintenance/SKILL.md`

### Knowledge Figure flow

```text
Source Fact
   ↓
strengthen-markdown
   ↓ figure is useful?
knowledge-figure-design
   ↓
Diagram Type selection (27 types)
   ↓
Diagram Model
   ↓
SVG layout / routing
   ↓
Source Integrity + Visual QA
   ↓
Markdown + catalog/documents.json
```

図は装飾目的で増やさず、文章・表より速く正確に理解できる場合だけ作成します。再構成図はSource Factを保持し、原資料にない数値・因果・性能差を追加しません。

資料登録時は **Google Drive `KnowledgeLibrary/Sources/未登録` を最初に確認**し、対象が存在する場合にのみ変換を開始します。

## Validation

`tools/validate_library.py` と `.github/workflows/validate-library.yml` がSource Library / Catalog / Markdown参照 / Knowledge Figure Skill構成の整合性を検証します。
