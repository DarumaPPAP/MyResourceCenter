# Time / Cycle Diagram Types

## 18. Timeline
**Use when:** event / release / experiment / incident等をtime axis上で比較する。

**Model:** `events[]` with `time / title / detail / category / source`。

**Layout:**
- time axisをleft→rightまたはtop→bottom固定。
- event intervalが不均等ならscaleが実時間かordinalか明記。
- milestoneは1〜2個だけfocal。
- date/timeはSource表記を保持する。

**Avoid:** 時間情報がない順序列をTimeline化、等間隔表示なのに実時間scaleと誤認させる。

## 19. Gantt
**Use when:** task / phase / duration / overlap / dependencyが主題。

**Model:** `tasks[] / start / end / phases[] / dependencies[] / milestones[]`。

**Layout:**
- row = task、x = time。
- phase groupを弱いbandで表示。
- dependency edgeは必要なものだけ。
- planned / actualがSourceにある場合は明確に区別。

**Avoid:** duration不明なのにbar長を推測、全dependencyを描いてspaghetti化。

## 20. Loop / flywheel
**Use when:** 最後のstepが最初へ戻るreinforcing cycle、feedback loop、shared-memory hubを持つ反復process。

**Model:** `stations[] / cycle_edges[] / hub / write_backs[] / focal`。

**Layout:**
- 4〜8 stationを円環または角丸loopに配置。
- cycle directionを1方向で明示。
- shared stateがある場合はcenter hub。
- write-back / feedbackはdashed secondary edge。

**Avoid:** 単なる繰り返し矢印をLoop扱い、因果reinforcementがないのにflywheelと呼ぶ。
