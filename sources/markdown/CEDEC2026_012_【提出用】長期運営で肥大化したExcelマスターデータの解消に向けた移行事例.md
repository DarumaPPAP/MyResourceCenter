<!-- KNOWLEDGE_ENHANCED_V2 -->
<!--
tags: CEDEC2026, MasterData, Excel, GoogleSheets, GAS, Migration, Operations
level: production / migration
source_format: PDF
source_scope: full
coverage_status: complete
language: ja
-->

# 長期運営で肥大化したExcelマスターデータの解消に向けた移行事例

## この資料で分かること

この資料は「Excelが重いからGoogle Sheetsへ移した」という単純なTool置換ではない。長期運営で増えたMaster Dataを抱えながら、**従来の入稿UXを大きく壊さず、ゲーム開発を止めず、同時編集・差分確認・Data活用を改善するために運用Contractそのものを作り直した**Migration事例である。

元のExcel運用ではData量増加による処理落ち、File単位Lockによる待ち時間、GitでBinary管理されているためData差分や最新値を活用しづらい問題があった（p.15）。これに対し、移行先の機能だけを見るのではなく、排他制御、段階移行、教育、事故防止、UXまで設計対象にしている。

---

## Problem — Excelの弱点ではなく「運用のScale」が限界へ来た

長期運営ではMaster Dataの件数だけでなく、同時に触る人、更新頻度、参照用途も増える。資料で整理された主要課題は次の3つである。

| 課題 | Excel時代の症状 | Migrationで解く対象 |
|---|---|---|
| 処理落ち | Data数増大でOpen / Editが重い | Cloud処理・Sheet分割 |
| 待ち時間 | File単位Lockで他作業者が待つ | Sheet単位の排他制御 |
| Data活用 | Git Binaryで差分・最新Data参照が難しい | CSV化・差分可視化 |

最終比較では、Cloud処理とSheet分割により瞬時に開ける状態、CSV管理による差分可視化・最新Data参照、大人数で安全に同時作業できる運用へ移したと整理されている（p.110）。

---

## Requirements — 便利さを捨てて正しさだけ取らない

Migration Requirementとして資料が明示するのは、**従来の入稿の利便性を損なわないこと**と**ゲーム開発を止めないこと**である（p.26）。

これは重要な制約である。Data Storeを技術的に新しくしても、入力担当者の操作が大幅に悪化すれば運用は定着しない。逆に一括移行で開発を止めれば、Technical Migrationとして成功してもProductionとして失敗する。

したがって評価軸は、

- Data処理性能
- Concurrent Edit
- Safety
- Existing workflow compatibility
- Adoption / UX

を同時に持つ必要がある。

## Sheet単位Lock — Cloud共同編集をそのまま自由編集にしない

Google Sheetsの共同編集は便利だが、Master Dataでは誰でも全Sheetを同時変更できる状態も危険になる。資料では専用Management AccountをOwnerにし、全SheetをLockした上で、Userが必要なSheetをAPI経由でLock / Unlockする仕組みを作っている（p.47）。

ただしこの方式にもFailure Modeがある。

- LockされていないSheetは全Userが編集できる。
- UserがUnlockを忘れると別Memberが編集できない。

つまり「Cloudへ移したからLock問題が消えた」のではない。**File-level LockをSheet-level Lockへ細粒度化し、そのLifecycleをSystemで管理する問題へ変えた**と見るべきである。

---

## Migration — 6段階で移し、大型開発期間を避ける

移行は一括Cutoverではなく、**6段階に分け、間隔を空けて実施**している（p.62）。大型Contentの開発期間を避け、実際の入稿操作を動画Captureし、Narration付きでTeamへ説明する手段も使っている。

この進め方から読み取れるのは、MigrationをData変換JobではなくBehavior Changeとして扱っていることだ。

1. Production riskの低い単位から移す。
2. 実運用で問題を確認する。
3. 次の移行へ反映する。
4. Busy periodでは無理に進めない。
5. 操作教育もMigration Deliverableへ含める。

### 「事故らない運用」はSystemで強制する

移行後の教訓として、資料は**「事故らない運用」はSystemで強制すべき**とまとめている（p.89）。Manualや注意喚起だけではなく、Lock、差分、API等で事故しにくい経路を作る。

同時に、GASを使うSystemでは初期設計が重要であり、定着の成否を分けるのはUXだとも整理している。

これはMigrationのSuccess Criteriaを明確にする。

> 新しいData Storeが動くことではなく、日常業務で人が安全に使い続けられることが完了条件。

## Productionへ持ち帰る設計原則

- Migration前に「性能」「同時編集」「Data利用」「UX」の問題を分けて計測する。
- Existing workflowの便利さをRequirementとして明示する。
- Lock粒度を細かくした場合、その取得・解放Failureも設計する。
- 一括移行より段階移行を選び、Busy periodを避ける。
- Training MaterialまでMigration Deliverableへ含める。
- 「注意して使う」ではなくSystemでSafetyを強制する。

## 情報境界

本文は原資料のMigration事例を再構成した。6段階それぞれの対象Data名など、Evidence Ledgerで保持されていない詳細は補完していない。Cloud / GASが全Projectに最適という一般化も行っていない。
