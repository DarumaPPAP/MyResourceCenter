# library-maintenance

## Purpose
MyResourceCenterをprivate Source of Truthとして維持し、AI向けCatalog・Markdown・原資料追跡情報を壊さず運用する。

## Responsibility boundary
- `MyResourceCenter`: Source Fact / Markdown / Figure / Catalog / Skills / Validationの正本。
- `MyResourceCenter-Portal`: Human向けHTML / CSS / JS / GitHub Pagesと、公開可能なmetadataの投影先。
- `Unity-Knowledge-Products`: MyResourceCenterのSourceをUnity実装Contextへ変換した派生Knowledge。

## Rules
1. AIは `catalog/*.json` を一次Indexとして使う。
2. Human PortalのHTML / CSS / JSをMyResourceCenterへ置かない。
3. Website登録時は `catalog/resources*.json`, `catalog/websites*.json`, `sources/websites/registered-websites.md` を正本として更新する。
4. Document登録時は `catalog/documents.json`, `catalog/originals.json`, Resource Catalog, Markdown / Figureを正本として更新する。
5. 公開用Portalへ必要な情報はpublic-safe metadataへ変換して `MyResourceCenter-Portal` へ同期する。private metadataやMarkdown本文をそのまま公開しない。
6. Portalの表示件数は正本Catalogから生成し、MyResourceCenter README等へ件数を重複ハードコードしない。
7. Markdown内の全ローカル画像リンクが存在することを検証する。
8. Source RegistryにはUnity固有の採用判断を入れない。Unity ContextはUnity-Knowledge-Productsへ送る。
9. 100 MiB超の原本は通常Gitへcommitしない。Drive参照を保持する。
10. 一時workflow、Deploy trigger、migration helperは作業完了後に削除し、恒久ファイルとして残さない。

## Validation
- `tools/validate_library.py` を実行する。
- Catalog / Markdown / Figureの整合を確認する。
- Portal同期が必要な変更では、公開対象にprivate-only情報が混入していないことを確認する。
