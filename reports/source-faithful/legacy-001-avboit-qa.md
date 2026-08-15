# Legacy #001 AVBOIT - Source-Faithful QA

> Source: `AVBOIT_SIG2025_MDROBOT-final.pdf`  
> Candidate: `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.source-faithful.md`  
> Preservation Map: `reports/source-faithful/legacy-001-avboit-preservation-map.md`  
> Date: 2026-08-15

## QA result

**PASS** - Source-faithful candidate is suitable to become the canonical Markdown replacement.

## Boundary checks

- Source pages: 136
- Preservation Map accounted: 136 / 136
- Unreadable: 0
- Omitted-with-reason: 2
  - p.124 SIGGRAPH / careers promotional slide, no unique AVBOIT technical information
  - p.136 closing boilerplate with no unique technical information
- No technical AVBOIT page is dropped.
- External paper facts are not added beyond the lecture's own explanation.
- Unity / Unreal implementation details are not injected because they are outside the source.

## Spot-check matrix

| Source pages | QA target | Result |
|---|---|---|
| 1-8 | Speaker / team / acknowledgements / production scenario context | PASS |
| 9-10 | Transparency ordering / Painter's Algorithm / transmittance-integral framing | PASS |
| 11-12 | Exact and stochastic solution families + pros/cons | PASS |
| 13-15 | Weighted blending equation, MRT0/MRT1/MRT2 render setup, full-screen resolve | PASS |
| 16-20 | Approximate blend problems, transmittance-function basis, two-pass weighted OIT | PASS |
| 21-26 | Call of Duty manual sort, Black Ops 4 9-layer A-Buffer, 4K memory/bandwidth, new requirements | PASS |
| 27-28 | MBOIT / WBOIT mathematical framing and stated failure properties | PASS |
| 29-34 | No OIT / MBOIT / WBOIT visual comparison and smoke silhouette / upsampling failure | PASS |
| 35-38 | MBOIT depth-complexity test harness, 1->2->3 event curve degradation | PASS |
| 39-44 | WBOIT complexity behavior, camera shift, frequency-boundary ringing / oscillation | PASS |
| 45 | Complexity-invariant + shift-invariant requirements and 4-method comparison | PASS |
| 46-52 | VBOIT volumetric analogy, basic steps, depth distribution, raster limitations, atomic extinction | PASS |
| 53-60 | U32/U8 performance, packed carry/overflow, spinlock cost, Overflow-Min, RGB packing | PASS |
| 61-74 | Integration, source/sample aliasing, linear splatting and RGB cost | PASS |
| 75-85 | Occupancy prepass, sparse clear/integrate, Zero-Transmittance depth and culling performance | PASS |
| 86-97 | Same-slice overlap failure and Adaptive Depth Warp / compaction | PASS |
| 98-110 | Shared framework, 4K PS5 comparison, RGB practical cost, long-distance behavior | PASS |
| 111-117 | Environment Art / VFX / 3D UI production contract and Gen8 / GTX1060 scaling | PASS |
| 118-122 | Extensions and Sparse Voxel Texture future work | PASS |
| 123 | Reference list | PASS |
| 124 | Non-technical promo; omission explicitly accounted | PASS |
| 125-126 | Q&A/contact and Bonus transition | PASS |
| 127-130 | Monochrome -> trans-pass extinction -> chroma skew -> RGB extinction progression | PASS |
| 131 | 0.125-inch two-glass slice-overlap hard fail and mitigation options | PASS |
| 132-135 | Memory-constrained chromaticity code, fog skew, self tint, self correction | PASS |
| 136 | Closing boilerplate; omission explicitly accounted | PASS |

## Visual checks

All 136 pages were rendered during SRC/MAP review. Visual-only information requiring explicit retention was checked again for the replacement candidate.

### MBOIT / WBOIT comparison sequence

- pp.29-31: same smoke emitter under No OIT / MBOIT / WBOIT
- pp.32-34: smoke-grenade scene, character silhouette visibility and coefficient-upsample artifact
- pp.35-38: test harness and reconstructed transmittance-curve deformation with increasing overlap
- pp.39-44: WBOIT stability at fixed placement and oscillation after camera/depth shift
- p.45: four-way comparison including VBOIT

Candidate retains the visual conclusions in source order instead of collapsing them into only `MBOIT bad / WBOIT bad`.

### Existing reconstructed figures

The three localized reconstructions remain useful but are classified as representation aids, not replacements for source information:

- `images/avboit__049_ja.svg` - depth distribution
- `images/avboit__061_ja.svg` - integration
- `images/avboit__100_ja.svg` - performance

The candidate retains source prose/numbers independently of those figures.

## Numeric / code checks

Verified retained examples include:

- Black Ops 4 memory: ~530 MB monochrome / ~754 MB RGB @4K
- Atomic splat: MRT 0.75 ms vs U32 0.91 ms @1080p PS5 / 17M overdraw
- Spinlock overflow: 1.95 ms vs Overflow-Min 0.91 ms
- RGB packed atomic: 0.95 ms example
- Sparse Clear+Integrate: 0.353 ms -> 0.050 ms example
- Zero-Transmittance quad depth: 0.014 ms vs 0.200 ms fullscreen `SV_DEPTH`
- 4K PS5 shared-framework table: MBOIT 5.705 / WBOIT 5.908 / AVBOIT 5.667 / AVBOIT+Cull 4.967 / No OIT 4.4 ms
- Practical RGB scene: 2.80 / 2.95 / 3.02 / 3.11 ms
- PS4 totals: 6.65 / 6.16 / 5.03 / 4.50 ms
- GTX1060: AVBOIT RGB 12.2 ms / No OIT 11.2 ms
- Bonus hard case: 0.125-inch depth delta between back-to-back glass surfaces

Code/pseudocode retained for:

- extinction conversion + `InterlockedAdd`
- overflow depth `InterlockedMin`
- memory-constrained chromaticity skew
- self-correction / inverse chroma skew

## QA conclusion

The replacement candidate restores the information that was compressed in the legacy Knowledge Note while retaining its strong implementation/performance coverage.

The candidate can be promoted to the canonical `sources/markdown/AVBOIT_SIG2025_MDROBOT-final.md` path. After promotion, synchronize evidence state, migration status, worklog, and catalog state, then mark Legacy #001 `DONE_SOURCE_FAITHFUL`.
