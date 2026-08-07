# MyResourceCenter

技術資料・Webサイト・PDF/PPTXから変換したMarkdownを集約する **Source Library の正本** です。

## Human Portal

人間向けINDEX / PortalはGitHub Pagesで公開する構成です。

- Portal: https://darumappap.github.io/MyResourceCenter/
- Websites: https://darumappap.github.io/MyResourceCenter/websites.html
- Documents: https://darumappap.github.io/MyResourceCenter/documents.html

## Repository responsibility

```text
Google Drive / Sources / 未登録   ← raw intake
          │
          ├─ Website URL registration
          └─ Document conversion / translation / strengthening / figure extraction
                         ↓
MyResourceCenter                  ← Source Fact / Markdown / Catalog
                         ↓ contextualize for Unity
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

### 置かないもの

- 特定Unity Project固有の判断
- 「Unity 6 / URP 17ならどう実装するか」の適用解釈
- Unity実装Contract、禁止事項、Failure Signature
- Project Secret / 顧客情報 / 社内情報

これらUnity Contextは `Unity-Knowledge-Products` 側で管理します。

## Human Index

HTMLは情報を混在させないため3ページ構成です。

- [`index.html`](index.html) — Portal
- [`websites.html`](websites.html) — 登録Webサイト一覧（63件）
- [`documents.html`](documents.html) — 変換済みMarkdown一覧（19件）

## AI Index

- `catalog/resources.json` — KnowledgePortal由来の一般Source Registry (81件)
- `catalog/websites.json` — 外部Webリソース (63件)
- `catalog/documents.json` — 変換済みMarkdown (19件)
- `catalog/originals.json` — PDF/PPTX原本インベントリ (19件)
- `catalog/meta.json` — 件数とschema version

AIはHTMLをスクレイピングせず、原則JSON Catalogから対象を絞り込んでMarkdown本文を読む運用とします。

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
- `.ai/skills/library-maintenance/SKILL.md`

資料登録時は **Google Drive `KnowledgeLibrary/Sources/未登録` を最初に確認**し、対象が存在する場合にのみ変換を開始します。
