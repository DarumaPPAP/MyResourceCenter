# Legacy #009 — 学園アイドルマスター Mobile Rendering Pipeline — Preservation Map

Primary source: `CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf`  
Google Drive ID: `1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft`  
Source units: **69 PDF pages**  
Visual review: **69 / 69**  
Speaker Notes: **not separately present in the source PDF**

Every PDF page 1-69 appears in exactly one inclusive range below.

| Pages | State | Source role / handling |
|---|---|---|
| 1-3 | `normalized` | Title, speaker and game/service context retained. |
| 4-5 | `visual-preserved` | Live-scene visual targets; no unique extractable text. |
| 6 | `normalized` | Agenda retained. |
| 7 | `merged-with-adjacent` | Rendering-pipeline section divider merged into following section. |
| 8-9 | `normalized` | Runtime environment and implementation principles retained. |
| 10 | `visual-preserved` | Resolution/downscale/upscale concept and image sequence retained. |
| 11 | `normalized` | Tile-based Deferred / Unity terminology retained. |
| 12 | `visual-preserved` | Tile Memory vs Texture / RenderPass diagram and constraints retained. |
| 13 | `normalized` | Pipeline feature inventory retained. |
| 14-15 | `visual-preserved` | Scene example and full pass-flow diagram retained/reconstructed. |
| 16 | `merged-with-adjacent` | DepthID-highlight pipeline frame merged with p.17. |
| 17 | `visual-preserved` | DepthID layout and visual normal example retained. |
| 18 | `merged-with-adjacent` | Shadow/Occlusion/Reflection highlight merged with p.19-20. |
| 19-20 | `visual-preserved` | Memoryless/Reflection/AO buffer layout and visual outputs retained. |
| 21 | `merged-with-adjacent` | GBuffer/Lighting highlight merged with following implementation pages. |
| 22-24 | `visual-preserved` | GBuffer layout, channel views and Decal editor visual retained. |
| 25 | `normalized` | Decal design claims retained. |
| 26-29 | `visual-preserved` | Environment Emission, Actor Forward buffer reuse and Emission outputs retained/reconstructed. |
| 30 | `merged-with-adjacent` | Downscale Transparent highlight merged with p.31. |
| 31 | `visual-preserved` | Quarter-resolution transparent composition example retained. |
| 32 | `merged-with-adjacent` | TAA highlight merged with p.33-35. |
| 33-35 | `visual-preserved` | TAA code and TAA/FXAA visual comparisons retained. |
| 36 | `merged-with-adjacent` | Reflection section divider merged into p.37. |
| 37-38 | `visual-preserved` | SSR motivation/basic raymarch visuals retained/reconstructed. |
| 39 | `normalized` | SSR pros/cons retained. |
| 40-51 | `visual-preserved` | Hi-Z, failure cases, actor exclusion, Planar integration, code, normals and final comparisons retained. |
| 52 | `merged-with-adjacent` | Lighting divider merged into p.53-62. |
| 53-62 | `visual-preserved` | Lighting scene, light placement, Monitor system, UV/node graph and decal-light variants retained. |
| 63 | `merged-with-adjacent` | Device-dependency divider merged into p.64-65. |
| 64-65 | `normalized` | iOS/Android device-specific observations retained without generalizing. |
| 66 | `merged-with-adjacent` | Summary divider merged into p.67. |
| 67 | `normalized` | Source conclusions and device-check guidance retained. |
| 68 | `omitted-with-reason` | Thank-you slide only; no unique technical information. |
| 69 | `normalized` | Appendix: Forward actor history and FSR operating notes retained. |

## Totals

- normalized: **14**
- merged-with-adjacent: **10**
- visual-preserved: **44**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **69 / 69**
