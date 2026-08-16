# library-maintenance

## Purpose
MyResourceCenterをprivate Source of Truthとして維持し、AI向けCatalog・Original Source・Derived Markdown・Figure・追跡情報を壊さず運用する。

## Responsibility boundary
- `MyResourceCenter`: Original Source / Source Fact / Derived Markdown / Figure / Catalog / Skills / Validationの正本。
- `MyResourceCenter-Portal`: Human向けHTML / CSS / JS / GitHub Pagesと、公開可能なmetadataの投影先。
- `Unity-Knowledge-Products`: MyResourceCenterのSourceをUnity実装Contextへ変換した派生Knowledge。

## Document language routing
Documentを扱う場合は `.ai/skills/document-language-routing/SKILL.md` を優先する。

Canonical placement:

- Japanese Original: `sources/Japanese/`
- English Original: `sources/English/`
- Englishから生成した日本語Knowledge Note: `sources/markdown/`
- Generated Figure: `sources/markdown/images/`
- Evidence: `sources/evidence/`

### Japanese
日本語OriginalはHuman-readable Sourceとして扱い、原則Original-first。

- Originalを直接開く導線を優先。
- AIによる全文Markdown再生成はDefaultで行わない。
- Catalog / short description / tag / keywordのみ追加してよい。
- 通常Completionは `SRC → CAT → DONE_ORIGINAL`。

### English
English Originalは保持した上で日本語Source-faithful Noteを生成する。

- `SRC → MAP → TXT → VIS → NOTE → REP → QA → CAT`
- Completionは `DONE_JAPANESE_REBUILD`。
- Generated MarkdownはOriginalの代替ではない。

## Registered source reuse contract

ユーザーが登録済み資料を根拠として何かを依頼した場合は `.ai/skills/registered-source-grounding/SKILL.md` を必ず適用する。

これは要約だけでなく、次を含む。

- 分析
- 比較
- 問題作成
- 設計案
- Unity実装案
- コード生成
- 解説
- 資料作成
- 判断支援
- 発展案

Catalog / Markdown / Portal HTML / Generated Skillは対象Sourceを見つけるNavigationとして使ってよいが、Original Sourceを開かずに最終回答の根拠へしてはいけない。

English Sourceでも日本語Derived Noteだけで完結せず、Original English Sourceを確認する。

Originalが取得不能なら、DerivedだけをOriginalとして扱わず、その制約を明示する。

## Rules
1. AIは `catalog/*.json` を一次Indexとして使う。
2. Human PortalのHTML / CSS / JSをMyResourceCenterへ置かない。
3. Website登録時は `catalog/resources*.json`, `catalog/websites*.json`, `sources/websites/registered-websites.md` を正本として更新する。
4. Document登録時はSource languageを記録し、Original / Derivedの関係を明示する。
5. Japanese Originalは `sources/Japanese/`、English Originalは `sources/English/` を新規配置の正本とする。
6. 既存Legacy Originalをユーザー指示なしに一括移動しない。
7. English Sourceから生成する日本語Noteは `sources/markdown/` を維持する。
8. 公開用Portalへ必要な情報はpublic-safe metadataへ変換して `MyResourceCenter-Portal` へ同期する。private metadataやEvidenceをそのまま公開しない。
9. Japanese SourceはPortal / CatalogからOriginalを直接閲覧できる導線を優先する。
10. Portalの表示件数は正本Catalogから生成し、README等へ件数を重複ハードコードしない。
11. Markdown内の全ローカル画像リンクが存在することを検証する。
12. Source RegistryにはUnity固有の採用判断を入れない。Unity ContextはUnity-Knowledge-Productsへ送る。
13. GitHubの単一ファイル上限を超えるOriginalは無理にcommitしない。外部保管先 / Drive IDをCatalogへ保持する。
14. ユーザーがGitへ直接追加したOriginalをAIが勝手に移動・再圧縮・再エンコードしない。
15. 一時workflow、Deploy trigger、migration helperは作業完了後に削除し、恒久ファイルとして残さない。
16. 「登録資料を元に」のRuntime依頼ではOriginal Sourceを必ず直接参照する。
17. Derived Artifactだけを読んでOriginal参照済みと扱わない。
18. Sourceにない情報をSource Factとして混ぜない。外部補完は明示的に分離する。

## Original / Derived hierarchy

```text
Original Source
  ↓ derivedFrom
Japanese Knowledge Note
  ↓
Portal HTML / Generated Figure / Generated Agent Skill
```

Original Sourceが最上位Evidenceであり、Derived Artifactで上書きしない。

## Validation
- `tools/validate_library.py` を実行する。
- Catalog / Original / Markdown / Figureの整合を確認する。
- Source language / Original path / Derived relationを確認する。
- Portal同期が必要な変更では、公開対象にprivate-only情報が混入していないことを確認する。
