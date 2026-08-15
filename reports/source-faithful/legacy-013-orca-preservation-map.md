# Legacy #013 Preservation Map — Speeding up Path Tracing via ORCA

- Document ID: `DOC-42A5A174297D`
- Primary Source: `ORCA Siggraph r3.4_ Advances.pptx`
- Google Drive ID: `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx`
- Source Units: **59 PPTX slides**
- Visual review: **59 / 59**
- Speaker Notes: **56 Notes relations / 49 substantive**
- Embedded video review: **slides 10 / 11 / 39 / 42 / 51; representative frames inspected**

## Preservation totals

- normalized: **30**
- merged-with-adjacent: **11**
- visual-preserved: **17**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **59 / 59**

## Unit map

| Slide | Source heading | State | Preservation note |
|---:|---|---|---|
| 1 | Jon Greenberg | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 2 | A Quick Intro to Path Tracing (aka PT) | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 3 | 1 SPP (sample per pixel) | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 4 | GPUs getting faster.. But consumer costs keep going up! | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 5 | How does Offline PT reduce convergence time? | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 6 | But first.. A detour. | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 7 | Started at Midway Games Chicago in July 2000 | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 8 | Joined EA-SEED in May 2020 | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 9 | Texture Space Shading (TSS) engine | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 10 | Project RayMachine | `visual-preserved` | Technical visual / embedded videoを含む。静止slideに加え埋め込み動画の代表frameも確認。 |
| 11 | More complicated, of course | `visual-preserved` | Technical visual / embedded videoを含む。静止slideに加え埋め込み動画の代表frameも確認。 |
| 12 | Look for a good solution to cache-pressure issues. | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 13 | Directionally oriented voxels in multiple volume textures? [McLaren2015][Crassin2011] | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 14 | Fast Path Space Filtering by Jittered Spatial Hashing | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 15 | Better hashing means worse memory coherence | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 16 | 1) Don’t use normals and/or voxel size in initial hash | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 17 | Trace indirect rays off surfaces | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 18 | Voxels sized to keep screen area coverage consistent relative to camera distance | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 19 | Can we do better? | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 20 | Range of scales, hash hits at each voxel scale | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 21 | Size range: 8-A..8B (eg, A= -2, B = 3) | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 22 | Size range: 8-A..8B (eg, A= -2, B = 3) | `merged-with-adjacent` | Voxel-downrezのprogressive sequenceとしてslides 21–25の同一節へ統合。各stepの順序は維持。 |
| 23 | Size range: 8-A..8B (eg, A= -2, B = 3) | `merged-with-adjacent` | Voxel-downrezのprogressive sequenceとしてslides 21–25の同一節へ統合。各stepの順序は維持。 |
| 24 | Size range: 8-A..8B (eg, A= -2, B = 3) | `merged-with-adjacent` | Voxel-downrezのprogressive sequenceとしてslides 21–25の同一節へ統合。各stepの順序は維持。 |
| 25 | Size range: 8-A..8B (eg, A= -2, B = 3) | `merged-with-adjacent` | Voxel-downrezのprogressive sequenceとしてslides 21–25の同一節へ統合。各stepの順序は維持。 |
| 26 | Nothing in this system is specific to Texture Space Shading | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 27 | Hierarchy means we have lots of spatial coverage! | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 28 | So let’s put this all together | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 29 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 30 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 31 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 32 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 33 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 34 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 35 | So let’s put this all together | `merged-with-adjacent` | ORCA pipelineのprogressive build-upとしてslides 28–35の同一節へ統合。各stepの順序は維持。 |
| 36 | No temporal state or history required here | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 37 | Reduce aggregation errors | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 38 | Use FAST noise [Donnelly2014] to pick a random number (16b unorm) | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 39 | Taking PT timings from XBox Series X: | `visual-preserved` | Technical visual / embedded videoを含む。静止slideに加え埋め込み動画の代表frameも確認。 |
| 40 | Need to account for detailed specular highlights needing more paths | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 41 | The Heuristics… | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 42 | So PT baseline for given shot @ 864p is 14.2ms | `visual-preserved` | Technical visual / embedded videoを含む。静止slideに加え埋め込み動画の代表frameも確認。 |
| 43 | So PT baseline for given shot @ 864p is 14.2ms | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 44 | Path count is now view dependent… and unbounded??!?!? | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 45 | So PT baseline for given shot @ 864p is 14.2ms | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 46 | Nothing so far relies on anything temporally aware | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 47 | Variance-Scoring Code Listing | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 48 | Some extra info for the previous listing | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 49 | Dubbed this system ORCA | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 50 | Focused on PS5 Pro performance | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 51 | F1 on PS5 Pro | `visual-preserved` | Technical visual / embedded videoを含む。静止slideに加え埋め込み動画の代表frameも確認。 |
| 52 | Fireflies polluting the cache? | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 53 | Sharper specular highlights may converge/denoise to reveal voxel-shapes! | `visual-preserved` | 図・比較・diagramが意味を担うためvisual evidenceとして本文の説明/再構築図に保持。 |
| 54 | Colin Barré-Brisebois, SEED | `normalized` | Slide text / substantive NotesをSource orderで本文へ正規化。 |
| 55 | Any Questions? | `omitted-with-reason` | Q&A-only separator. Technical FAQ is preserved in slides 57–59; slide 55 introduces no unique technical claim. |
| 56 | [Andersson2018] Shiny Pixels and Beyond: Rendering Research at SEED; Johan Andersson et al | `normalized` | Reference listをgrouped bibliographyとして保持。 |
| 57 | Frequently Asked Question (1/3) | `normalized` | FAQの技術境界・未検証案をSource wordingの強さを保って本文へ正規化。 |
| 58 | Frequently Asked Question (2/3) | `normalized` | FAQの技術境界・未検証案をSource wordingの強さを保って本文へ正規化。 |
| 59 | Frequently Asked Question (3/3) | `normalized` | FAQの技術境界・未検証案をSource wordingの強さを保って本文へ正規化。 |
