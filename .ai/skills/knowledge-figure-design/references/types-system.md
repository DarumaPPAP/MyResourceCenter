# System / Structure Diagram Types

共通: 主flow軸を1つ選び、focal 1〜2要素、zoneは補助に留める。

## 1. Architecture
**Use when:** Component + connection、runtime system overview、integration map。

**Model:** `zones[] / nodes[] / edges[] / focal[]`。

**Layout:**
- frontend → service → data、producer → core → consumer等のtier順。
- primary flowはleft→rightまたはtop→bottom固定。
- trust boundary / process boundaryは弱いzoneで表現。
- edge crossingよりnode位置変更を優先。

**Avoid:** 全node同一強調、無意味なbidirectional edge、zone過多。

## 2. IT current-state
**Use when:** legacy landscape、移行前構成、department別system乱立、modernizationのBefore状態。

**Model:** `domains[] / systems[] / dependencies[] / pain_points[]`。

**Layout:**
- domain / owner / eraでgroup。
- legacy / current / externalの違いはborder/fill差で表現。
- 問題箇所はSourceに根拠がある場合だけwarning callout。
- 将来構成を同じ図へ混ぜない。Before / Afterは分離。

**Avoid:** 現状と提案を1枚に混在、問題を色だけで断定。

## 3. High-Level
**Use when:** 詳細を捨てたend-to-end stack、system全体の入口→処理→出口を1枚で理解させたい場合。

**Model:** `stages[] / core_components[] / major_edges[]`。

**Layout:**
- 3〜6 stageを大きく配置。
- stage内は代表componentだけ。
- detailは別Architectureへ逃がす。

**Avoid:** High-Levelなのにclass / field / portを大量表示。

## 4. Layer stack
**Use when:** abstraction level、rendering pipeline layers、storage tiers、software stack。

**Model:** `layers[]` with `name / responsibility / dependencies / focal`。

**Layout:**
- bottom→topまたはtop→bottomの意味を明示。
- layer heightはimportanceではなく情報量に合わせる。
- cross-layer edgeは必要最小限。

**Avoid:** 単なる箇条書きをstack化、上下方向の意味が不明。

## 5. Nested
**Use when:** containment / scope / ownership boundary、あるsystem内にsubsystemが入る関係。

**Model:** `containers[] / children[] / cross_edges[]`。

**Layout:**
- depthは3階層程度まで。
- parent paddingを十分確保。
- cross-container edgeが多いならArchitectureへ変更。

**Avoid:** 4〜5階層以上の小箱地獄、入れ子とflowを同時に主役化。

## 6. Tree
**Use when:** parent→children、分類、decision taxonomy、asset hierarchy。

**Model:** `root / children[] / depth`。

**Layout:**
- rootを明確に1つ。
- siblingsは同一levelで揃える。
- branch orderに意味がある場合はSource順を保持。
- node数が多い場合は枝ごとにDetail図へ分割。

**Avoid:** network graphをTreeへ偽装、循環relationをTreeで表現。

## 7. Org chart
**Use when:** 人 / team / Agent / module ownership、reporting、routing、escalation。

**Model:** `actors[] / reports_to[] / routes_to[] / responsibilities[]`。

**Layout:**
- authority hierarchyとworkflow routingを線種で分ける。
- Agent/Toolの場合も「誰が何を担当するか」をnode subtitleへ。
- secondary escalationはdashed。

**Avoid:** system component graphをOrg chart扱い、reportingとdata flowの混同。
