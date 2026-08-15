# Legacy #013 QA — Speeding up Path Tracing via ORCA

## Source identity

- Primary Source: `ORCA Siggraph r3.4_ Advances.pptx`
- Google Drive ID: `1olyBBMv7ioCNT0VayTXI48rbunSXM1jx`
- Original size: **446,946,351 bytes**
- Document ID: `DOC-42A5A174297D`
- Slides: **59**
- Speaker Notes: **56 Notes relations / 49 substantive**
- Embedded videos: **5** (`slides 10 / 11 / 39 / 42 / 51`)
- Primary Source acquisition: Google Drive Library mountからraw PPTXを無劣化materialize
- Visual review: **59 / 59 slides**
- Embedded-media review: five videosから10% / 50% / 90%付近の代表frameを抽出し確認

## Coverage QA

| State | Count |
|---|---:|
| normalized | 30 |
| merged-with-adjacent | 11 |
| visual-preserved | 17 |
| omitted-with-reason | 1 |
| unreadable | 0 |
| **accounted** | **59 / 59** |

- [x] 1–59の全slideがPreservation Mapにexactly onceで存在する。
- [x] slide orderを変更していない。
- [x] slide 55のみQ&A separatorとして`omitted-with-reason`。
- [x] slides 57–59 FAQは省略せず保持。
- [x] 5 embedded videosはposter frameだけでなく代表frameを確認。
- [x] Speaker Notesをslide textと再照合。
- [x] old derived Markdownをcanonical sourceとして使用していない。

## High-risk fact QA

### Path-tracing boundary

- Sourceの「PT」はslide 4以降、primary ray / direct lightingを除外した**indirect lighting path tracing**を主に指す。
- `<< 1 SPP`を目標とするSource framingを維持。
- RTX-5090価格などは講演時点のSource statementとしてのみ記載し、現在価格として一般化しない。

### RayMachine / TSS

- 8×8 texel patch。
- indirect ray incoherenceによりsingle-texel demandでもpatch allocationが起き、worst-case **64:1 overshading**。
- SSR / mip aggregationは着想として保持するが、Source自身がdiscontinuity問題でrobustでないとする境界を保持。

### GPU HashMap / hierarchy

- first hash = map address、second hash = checksum。
- collision resolution = linear probing。
- coarse spatial binning example: **17 bins**, `voxelSize*N`, example `N=32`。
- scale notationはSourceの`8^-A … 8^B`系表記を保持し、意味を勝手に再定義していない。
- downrezで**16.16 fixed point atomic accumulation**を使うNotesを保持。

### ORCA sparse / reconstruction

- Default sparse probability **1/16 = 6.25%**。
- cacheはdefaultで毎frame再構築。
- cache missはslide text `<1–2%`、Notesではrarely `>1%`というSource内の表現差を保持。
- first-hit + incoming direction hashをthin-wall/tunnelling対策として保持。
- FAQ direction quantization: octahedral 0..1 → 4 bits each → **256 directional slots**。

### Xbox Series X timings

条件: **1536×864 / PT part only**。

- Baseline: **14.2 ms**
- Full path count: **1,327,104**
- Sparse: **~82,944**
- Basic Sparse total: **5.035 ms**
- Heuristics 1: **~162k paths / 6.488 ms**
- Heuristics 2: **~330k paths / 10.639 ms**
- Balanced: **~84k paths / 7.26 ms**

各passのtable値をSource slide 39 / 42 / 43 / 45と再照合済み。

### Variance score

Source constantsを再照合:

- `kMinSamplesForVariance = 4`
- `kVariancePriorSamples = 4`
- `kMaxCv_sqr = 4`
- `kMaxHistory = 32`
- `kMeanLumaEps = 1e-4`

code listing全文は複製せず、reprojection → moments → confidence → CV² → `N*` → deficit → probabilityという構造を保持。

### F1 / PS5 Pro

Source table:

- Off 1080p: PT **38.42 ms**, frame **52.45 ms**
- ORCA On 1080p: PT **7.42 ms**, frame **21.75 ms**
- ORCA On 864p: PT **5.01 ms**, frame **14.31 ms**

Source境界:

- ORCAは**WIP**。
- SourceはF1がORCAをshipping済みとはしていない。
- measurement時点はmonolithic RayGen、multi-dispatch探索中。

### SHARC / ORCA FAQ

- SHARC: 10-bounce / long-term / path-tail missing-energy role。
- ORCA: 4-bounce / instantaneous / short-term role。
- SHARC seed **4%**、ORCA sparse **6.25%**。
- **64% = 4 / 6.25**のORCA sparse pathsがdouble-duty。
- SHARCを外してORCA bounce capを10へ上げる案はSource speakerが**未検証**と明示。

## Representation QA

Reconstructed visuals:

- `sources/markdown/images/orca__pipeline_reconstructed_ja.svg`
- `sources/markdown/images/orca__voxel_hierarchy_reconstructed_ja.svg`
- `sources/markdown/images/orca__sparse_reconstruction_reconstructed_ja.svg`
- `sources/markdown/images/orca__performance_reconstructed_ja.svg`

- [x] 4 SVG XML validation passed.
- [x] Source artworkのpixel-identical copyではなく説明用reconstructionであることを明示。
- [x] Sourceにないperformance値やalgorithm stepを追加していない。

## Gate status

`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT` = **8 / 8 CLOSED**

Catalog read-back:
- AIResourceDatabase Resources: **row 94**
- KnowledgePortal SourceData: **row 94**
- KnowledgePortal Catalog: **row 3485**

Status: `DONE_SOURCE_FAITHFUL`
