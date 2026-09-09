# Legacy #002 NanoMesh - Source vs Markdown QA

> Source: `AdavanceRealtimeRendering_NanoMesh0810.pdf` (36 pages)  
> Canonical Markdown: `sources/markdown/AdavanceRealtimeRendering_NanoMesh0810.md`  
> Preservation Map: `reports/source-faithful/legacy-002-nanomesh-preservation-map.md`

## QA result

**PASS — Source-faithful completion candidate**

36 / 36 Source Units are accounted for. p.36のみunique technical informationのないThanks / contact slideとして`omitted-with-reason`。Technical pageの削除なし。

## Cross-check matrix

| Source range | QA target | Result |
|---|---|---|
| pp.1–5 | Speaker / motivation / 80M triangles / Mobile limitations / methodology | PASS |
| pp.6–8 | Cluster Rendering / VisBuffer / referenced background talks | PASS |
| pp.9–14 | Offline+Runtime pipeline / hierarchy / streaming / culling / 32-bit VisBuffer / material tiles | PASS |
| pp.15–16 | Skinned Mesh Main Bone Space bounds | PASS |
| pp.17–18 | Lightmap motivation / Hierarchical Voxel Brick GI | PASS |
| p.19 | Default Brick GI dimensions and 512×512×128m coverage | PASS |
| pp.20–21 | BrickGroupBitMask → Brick → Voxel → VisFace lighting lookup pseudocode | PASS |
| p.22 | 100+ objects / 1024² lightmaps / 160MB+ vs ~30MB / BrickGI ~3ms | PASS |
| p.23 | Brick GI texture memory breakdown / Total 28MB | PASS |
| pp.24–26 | Coarse cluster voxelization / shadow 200+ vs ~100 drawcalls / shadow caching | PASS |
| pp.27–30 | Benefits / 80M triangles / ~60fps / ~3ms vs ~20ms device classes | PASS |
| p.31 | Immortalis-G715 stage breakdown + IO Streaming 1.55ms / +36.56MB | PASS |
| p.32 | Low-end 1.08/1.79/3.25/2.67/3.42/7.31ms breakdown | PASS |
| p.33 | 10-minute power test | PASS |
| pp.34–35 | Conclusion / Memory / software VRS / IO / GI cost / no RT / future Mesh Shader+Bindless | PASS |

## Corrections made versus legacy Knowledge Note

- Session speaker / Tencent Games / original motivationを追加。
- Background referencesのcontextを復元。
- Brick GI default configurationを追加。
- Brick lookup / VisFace lighting retrievalをpseudocodeとして保持。
- Brick GIの28MB memory breakdownを各Texture単位で復元。
- High-end profilingのIO Streaming `1.55ms` / `+36.56MB`を復元。
- Low-end profilingの全stage costを復元。
- Future Workの“Ray Tracing未対応”とMesh Shader / Bindless future supportをSource boundary付きで明示。

## Representation QA

Existing reconstructed figures are retained only as representation aids and do not replace source prose / numbers:

- `nanomesh__cluster_visibility_overview_ja.svg`
- `nanomesh__render_pipeline_ja.svg`
- `nanomesh__skinned_mesh_main_bone_space_ja.svg`
- `nanomesh__gi_lightmap_vs_dynamic_ja.svg`
- `nanomesh__hierarchical_voxel_brick_gi_ja.svg`
- `nanomesh__shadow_coarse_cluster_comparison_ja.svg`
- `nanomesh__mobile_performance_ja.svg`

## Completion gate verdict

- SRC: CLOSED
- MAP: CLOSED
- TXT: CLOSED
- VIS: CLOSED
- NOTE: CLOSED
- REP: CLOSED
- QA: CLOSED
- CAT: pending synchronization in same execution window
