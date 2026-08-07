# register-website

## Purpose
Web URLをMyResourceCenterへ登録する。Web本文を勝手にUnity Context化せず、MyResourceCenterをSource Factの正本として維持する。

## Input
- URL
- 任意: 登録理由、カテゴリ候補

## Procedure
1. `catalog/websites.json` と `catalog/resources.json` でURL完全一致・canonical URL・タイトル重複を確認する。
2. 未登録なら公開元、著者、公開日、資料種別、技術領域、要約、確認済み事実、制約、タグ、信頼度、鮮度を取得する。
3. Source Factと推測を分離する。本文未取得なら `status=Inbox` / `confidence=Unverified` とし、推測で埋めない。
4. 新しいResource IDを発行し `catalog/resources.json` / Shard群 と `catalog/websites.json` / Shard群を更新する。
5. `sources/websites/registered-websites.md` を再生成する。
6. Human Portal更新が必要な場合は、公開可能なWebsite metadataだけを `MyResourceCenter-Portal` の公開Catalogへ同期する。MyResourceCenterへ `websites.html` を生成しない。
7. Unity固有の実装案が必要な場合は別タスクとしてUnity-Knowledge-ProductsへContext化する。

## Public boundary
- Portalへ出してよいのは公開URLとpublic-safe metadataのみ。
- private source metadata、Secret、Project情報をPortalへ複製しない。
- Portal UIのHTML / CSS / JSは `MyResourceCenter-Portal` 側だけで管理する。

## Prohibited
- Website登録と同時にUnity採用判断を確定しない。
- URLだけ確認できた資料をReviewed扱いにしない。
- Secret / private project dataをSource Catalogへ登録しない。
- MyResourceCenter側へHuman Portal HTMLを再導入しない。
