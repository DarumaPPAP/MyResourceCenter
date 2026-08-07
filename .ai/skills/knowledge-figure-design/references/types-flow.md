# Flow / Behavior Diagram Types

共通: 時間・責務・payloadのどれが主軸かを先に決め、文法を混ぜない。

## 8. Flowchart
**Use when:** decision logic、条件分岐、yes/no path。

**Model:** `steps[] / decisions[] / branches[] / terminals[]`。

**Layout:**
- primary pathはtop→bottom推奨。
- decisionは2〜3 branchまでを基本。
- branch labelは条件そのものを書く。
- terminal stateを明確にする。

**Avoid:** 単なるprocessをdiamondだらけにする、branch label欠落。

## 9. Sequence
**Use when:** actor間messageを時系列で追う必要がある場合。API handshake、render pass coordination、client/server flow等。

**Model:** `actors[] / messages[] / returns[] / notes[]`。

**Layout:**
- actorはleft→right、timeはtop→bottom。
- message順序をSource順で保持。
- return / asyncは線種を変える。
- long-lived activationを必要時だけ表示。

**Avoid:** component topologyをSequenceで表す、時間順が不明な横線乱立。

## 10. State machine
**Use when:** states + transitions + guard / triggerが主題。

**Model:** `states[] / transitions[] / initial / terminal`。

**Layout:**
- initial / terminalを識別。
- edge labelは`event [guard] / action`のうちSourceにある要素だけ。
- normal pathを強め、error / fallbackはsecondaryへ。

**Avoid:** process stepをstateと誤認、guardを推測で追加。

## 11. Swimlane
**Use when:** role / team / system別にprocess handoffを見たい場合。

**Model:** `lanes[] / steps[] / handoffs[]`。

**Layout:**
- lane数2〜5程度。
- flow axisはleft→rightまたはtop→bottom。
- 同一lane内処理とcross-lane handoffを視覚的に区別。
- lane labelは固定位置。

**Avoid:** laneごとに独立した無関係process、data payloadが主役なのにSwimlaneを使う。

## 12. Process
**Use when:** multi-actor sequential workflowだがlaneを常時見せるほどrole境界が主役ではない場合。

**Model:** `steps[] / owners[] / inputs[] / outputs[]`。

**Layout:**
- 4〜8 step程度。
- number / verb / outputを簡潔に。
- ownershipはsmall chipで補助。

**Avoid:** decision logicが主なのにProcessへ押し込む。

## 13. Data flow
**Use when:** typed payloadがrole / stageをまたいで移動することが主題。

**Model:** `lanes[] / stages[] / nodes[] / payloads[] / edges[]`。

**Layout:**
- lane = role、column = stageを基本。
- nodeにinput/output payload chipを必要時だけ付与。
- payload typeはtechnical identifierを維持。
- focal handoffは1つだけ強調。

**Avoid:** payloadがないbusiness process、色だけでdata typeを表しlegend依存にする。

## 14. DP integration
**Use when:** sources → platform core → downstream consumersというintegration topology。

**Model:** `sources[] / ingestion[] / core[] / services[] / consumers[] / external_edges[]`。

**Layout:**
- left: source、center: core、right: consumer。
- coreは1〜3主要blockへ絞る。
- external API / published edgeは`link`。
- security / governanceはboundaryとして補助表示。

**Avoid:** data platform以外へ無理に適用、core内部detailを詰め込みすぎる。
