# register-website

## Purpose
Web URLをMyResourceCenterへ登録する。Web本文を勝手にUnity Context化しない。

## Input
- URL
- 任意: 登録理由、カテゴリ候補

## Procedure
1. `catalog/websites.json` と `catalog/resources.json` でURL完全一致・canonical URL・タイトル重複を確認する。
2. 未登録なら公開元、著者、公開日、資料種別、技術領域、要約、確認済み事実、制約、タグ、信頼度、鮮度を取得する。
3. Source Factと推測を分離する。本文未取得なら `status=Inbox` / `confidence=Unverified` とし、推測で埋めない。
4. 新しいResource IDを発行し `catalog/resources.json` と `catalog/websites.json` を更新する。
5. `sources/websites/registered-websites.md` と `websites.html` を再生成する。
6. Unity固有の実装案が必要な場合は別タスクとしてUnity-Knowledge-ProductsへContext化する。

## Prohibited
- Website登録と同時にUnity採用判断を確定しない。
- URLだけ確認できた資料をReviewed扱いにしない。
- Secret / private project dataをSource Catalogへ登録しない。
