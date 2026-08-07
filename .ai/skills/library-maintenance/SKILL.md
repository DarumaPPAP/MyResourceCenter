# library-maintenance

## Purpose
MyResourceCenterの人間向けIndexとAI向けCatalogを同期し、Source Libraryを壊さず運用する。

## Rules
1. AIは `catalog/*.json` を一次Indexとして使う。
2. 人間向けHTMLは最低2ページに分離する。現在はHome / Websites / Markdownの3ページ。
3. Website一覧とMarkdown一覧を同一巨大ページへ混在させない。
4. 新規Website登録時は `resources.json`, `websites.json`, `registered-websites.md`, `websites.html` を同期更新する。
5. 新規Document登録時は `documents.json`, `originals.json`, `documents.html` を同期更新する。
6. Markdown内の全ローカル画像リンクが存在することを検証する。
7. Source RegistryにはUnity固有の採用判断を入れない。Unity ContextはUnity-Knowledge-Productsへ送る。
8. 100 MiB超の原本は通常Gitへcommitしない。Drive参照を保持する。
