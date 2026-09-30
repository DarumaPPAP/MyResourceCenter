# Knowledge Brain / Human Portal 実装・移行報告

## 状態

- **Completed**: 共通 RES/DOC/Drive 対応、220件の Compact Index、分類・候補キュー、登録時タイトル処理、公開境界、Skills、Portal UI とローカル検証。
- **Blocked**: 34 Original は読取りコネクタで検出できたが、32 MiB のファイル取得上限を超え、実体を取得できない。Sources 外の旧16件は canonical membership 未確認。
- **Pending**: 全資料の言語判定・全文処理・必要な英語資料再構築、PR CI、レビュー・Merge・本番公開。
- **Required external action**: 34件を取得可能な読取り経路の用意、旧16件の Original/Sources 対応確認。レビュー後の Merge と公開は管理者が実施する。

## 1. Existing Architecture findings

初期状態は185 RES（Website 104、旧 kind=drive 81）、登録 Original 100（PDF79、PPTX21）、Collection12、canonical relation23。Document 用 legacy metadata28件と Evidence workspace14件が別管理され、共通 RES を持たない Original が35件あった。旧16 Drive RES は canonical Sources inventory に含まれなかった。

## 2. Root Cause

Original inventory・legacy metadata・Evidence DOC・RES を接続する一意の対応表がなく、Collection が参照できる RES も欠けていた。AVBOIT は Original と metadata があっても RES がなく、COL-OIT が空だった。Portal も旧ファイル名主体の表示と技術用途の metadata を混在させていた。

## 3. New Architecture

RES は Website/Document の共通 identity、DOC は処理・Evidence identity、Drive Original は事実確認の正本。`document-identities.json` が一意に接続する。Compact Index、private presentation、公開 allowlist projection を分離。Collection は複数所属可能な Reading Guide と役割を保持し、候補は独立 queue にする。Relation 候補の生成は canonical relation を変更しない。

## 4. Changed files

Backend: `tools/{resource_identity,collection_assignment,knowledge_brain,migrate_knowledge_brain,build_knowledge_brain,document_presentation,website_title,register_knowledge_resource,backfill_document_presentation,validate_knowledge_brain}.py` と対応テスト、公開 builder/validator、catalog loader、catalog の対応表・ルール・キュー・resource shards、AI/Reference 生成物、66 PNG、reports、security allowlist、CI、README/docs。

Portal: Home/Documents/Viewer/Websites/Collections/Trends と関連 detail、CSS/JS、技術環境 SVG、公開 catalog/PNG、公開・Viewer validator、Node テスト、CI、README/docs。詳細な差分は各 PR を参照する。Original PDF/PPTX、全体 Markdown、取得 receipt、認証 URL は追加していない。

## 5. Added/changed Skills

`register-document`、`register-website`、`library-maintenance`、`portal-presentation-publish`、`resource-center-governance` を更新し、共通 `references/knowledge-brain-contract.md` を追加。Drive 移動を登録処理から除去し、Read Only、候補レビュー、言語・公開 gate を明文化した。

## 6. Resource migration count

185→220 RES。Website104は保持、Document116（旧81＋追加35）。新規 RES は deterministic identity、Evidence に historical RES が残る場合はその ID を復元。既存 Evidence DOC を保持した。

## 7. DOC ↔ RES ↔ Drive mapping status

116件を一対一対応し、重複・欠落・pointer mismatch を validator で検証。登録 Original100件は全件 RES を持つ。旧16件は `PENDING_SOURCE_VERIFICATION` として保持し、Sources の正本と断定しない。

## 8. Collection Backfill count

旧手動所属47件・役割を保持し、全220 RESを再評価。今回の High 自動追加7件。COL-OIT は AVBOIT の `RES-DOC-9EDDB022345B` を含む。詳細は `reports/collection-backfill.json`。汎用 Mobile/Character は High anchor にせず、却下済み候補は将来の High でも自動昇格させない。

## 9. Unassigned count

134 RES は unassigned、41 RES は candidate-only、45 RES は canonical 所属を持つ。未所属は異常扱いせず理由を保存する。

## 10. Collection Candidate count

所属候補70件、新 Collection 候補2件。承認・却下と closed history を再生成時も保持し、候補だけでは canonical Collection を作らない。

## 11. Relation Candidate count

33件を pending-review として保存。canonical relation23件は変更なし。AI は同じメタデータ語を共有するだけで意味的関係を確定しない。

## 12. Document Title extraction status

手動 override→native main heading→拡張子を除く filename の順序。66件の取得実体から49件が native 見出し、17件が filename fallback。50件は取得・正本確認待ち。通常本文や長い紹介文を見出しに昇格させず、OCR・創作タイトルを使わない。Website は新規登録時だけ実ページの headline/h1 等を解決し、既存104件を定期巡回しない。

## 13. Thumbnail generation status

66件（PDF63、PPTX3）で実 page1/slide1 PNG を生成。34件はサイズ上限、旧16件は正本確認待ち。ページ全体を保持し、中央 crop を使わない。PNG は Presentation artifact で Evidence ではない。公開時は stable DOC path、symlink 排除、PNG chunk/CRC 内容検証を行う。

## 14. Google Drive access verification result

KnowledgeLibrary/Sources/pdf/pptx の canonical topology と100件のファイル metadata を読取りで確認。66件（PDF63/PPTX3）の Original 実体を取得し、sha256 を保存した。34件は32 MiB取得上限で blocked。Drive の rename/move/delete/upload/share/topology 操作は0件。読取り成功を、全資料の公開権限・言語 gate 完了の証拠にはしない。

## 15. AI Compact Index status

220件を deterministic build で整合確認。Display Title、topics/tags、Collection/Relation参照、DOC/Drive pointer、`source-grounded-derived` summary を持つ。既存の明示した Source Note/Evidence basis を持つ24 summary のみ継承し、first page だけから全文 summary を作らない。UI画像、全文、trace は含めない。top3–5→one hop→Evidence→Original の読取り契約を明文化した。

## 16. Portal UI changes

静的 HTML/CSS/JS を維持。Home に技術環境 SVG、Documents に実タイトル・実画像・format/engine/level/tags、Viewer＋Original と詳細導線、Websites に画像なしの密な行、Collections に category・最大3 step の Reading Path、Trends に editorial hierarchy を実装。空 Collection、欠落画像、フィルタ/reset/URL、キーボード、dark/responsive を検証。実装用ステータスを通常画面へ混入させない。

## 17. Existing Validation result

保存済み Baseline33コマンドを実行し全件 PASS。元の `start_skill` 本体はこの環境にはなく、保存済み実行記録を使用した。既存テストを削除せず、Validator の許可条件を緩めていない。既存 taxonomy warning は baseline と同様に存在し、今回の新規 intake は canonical tags を強制する。

## 18. New Test / Validator result

7 Python suite の106 unit cases と、新しい identity/queue/AI/presentation validator、Reference Snapshot再構築、public/sensitive boundary が PASS。Portal Node helper テスト、全4 validator、HTTP Playwright desktop1440/mobile390×light/dark の5画面・詳細・filter/history・画像失敗・keyboard・Viewer route が PASS。Viewer の remote request は interception で経路検証し、公開 Drive 実読取り完了とは主張しない。URL credential、symlink経由の Original 漏洩、曖昧分類、却下再昇格、本文誤認の回帰を追加した。

## 19. PR URL(s)

同名の専用 branch `feat/knowledge-brain-human-portal` を両リポジトリに使用。Backend→Portal の依存順で PR を作成する。正確な URL と CI 結果は最終報告に記載する。main に直接 push、Merge、公開はしない。

## 20. Remaining Blockers / Risks

上記の34サイズ超過、旧16正本未確認、全文/language/English routing gate が残る。HTML title fetch は static parser で JavaScript-only ページは fallback/pending。登録は lock/検証/失敗 rollback を持つが、複数ファイル更新中の process crash に対する完全な atomic storage ではない。外部サイト DNS/TLS/proxy の信頼境界は managed egress に依存する。未来の Collection taxonomy は人によるレビューが必要。

## 21. Recommended next action

PR CI と差分をレビューし、Backend を先に Merge、正確な source commit で Portal projection を更新してから Portal を Merge・公開する。サイズ超過 Original は取得可能な経路で read-only backfill、旧16件は Sources 対応確認、残りの全文/language gate を既存登録 Skills で完了する。
