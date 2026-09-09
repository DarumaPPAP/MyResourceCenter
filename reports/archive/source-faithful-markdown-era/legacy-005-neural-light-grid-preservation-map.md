# Legacy #005 — Neural Light Grid Preservation Map

Primary source: `Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx`  
Google Drive ID: `1nMUHUxJDiHzFET5cQwUanW4652DuL9zU`  
Source slides: **97**  
Speaker Notes reviewed: **97 / 97**  
Visual review: **97 / 97**

Every source slide is assigned exactly one preservation state.

| Slide | Topic / role | State | Note |
|---:|---|---|---|
| 1 | Title / subtitle / credited authors | `normalized` |
| 2 | Introduction divider | `merged-with-adjacent` |
| 3 | Speaker / career | `normalized` |
| 4 | Activision Central Tech context | `normalized` |
| 5 | ML popularity / research context | `normalized` |
| 6 | ML-is-easy visual metaphor | `visual-preserved` |
| 7 | Success visual / source irony | `visual-preserved` |
| 8 | Talk plan | `normalized` |
| 9 | The Plan divider | `merged-with-adjacent` |
| 10 | Big question: modernize precomputed lighting | `normalized` |
| 11 | Call of Duty precomputed-lighting context | `visual-preserved` |
| 12 | Precomputed-lighting runtime value | `visual-preserved` |
| 13 | 60 Hz / hardware scalability motivation | `visual-preserved` |
| 14 | The Path divider | `merged-with-adjacent` |
| 15 | ML primer divider | `merged-with-adjacent` |
| 16 | Machine Learning definition | `normalized` |
| 17 | Neural-network layer diagram | `visual-preserved` |
| 18 | Training / loss / gradient descent | `normalized` |
| 19 | Computation / GPU / PyTorch / TensorFlow | `normalized` |
| 20 | Return to failed approaches | `merged-with-adjacent` |
| 21 | Idea 1 radiance approximation | `normalized` |
| 22 | Initial MLP / voxel setup | `normalized` |
| 23 | Idea 1 first neural-lighting result | `visual-preserved` |
| 24 | Virtualized volume plan | `normalized` |
| 25 | SH reconstruction caveat | `normalized` |
| 26 | Idea 1 virtual-volume result | `visual-preserved` |
| 27 | Voxel / cascade artifacts | `visual-preserved` |
| 28 | Prototype quality / noise before catch | `visual-preserved` |
| 29 | Bake / training cost failure | `normalized` |
| 30 | Idea 2 latent representation | `normalized` |
| 31 | GQN architecture / latent Gaussian | `visual-preserved` |
| 32 | GQN-to-baking adaptation | `visual-preserved` |
| 33 | GQN failed visual result | `visual-preserved` |
| 34 | Encoder vs decoder investigation | `normalized` |
| 35 | Decoder size / PS4 cost | `normalized` |
| 36 | 512-wide decoder visual result | `visual-preserved` |
| 37 | 768/1024-wide decoder visual result | `visual-preserved` |
| 38 | Ideas 3-N / common failure pattern | `normalized` |
| 39 | Time of despair visual | `visual-preserved` |
| 40 | Pivot / expecting too much | `normalized` |
| 41 | Existing lighting systems / references | `visual-preserved` |
| 42 | Light Grid lookup characteristics | `normalized` |
| 43 | New Plan grid + local MLP visual | `visual-preserved` |
| 44 | New Plan reference comparison | `visual-preserved` |
| 45 | Linearity / irradiance-volume realization | `normalized` |
| 46 | Irradiance-volume leaking / nudge comparison | `visual-preserved` |
| 47 | Formal optimization equation | `visual-preserved` |
| 48 | Reconstruction system overview | `visual-preserved` |
| 49 | Solved weighting-function behavior | `visual-preserved` |
| 50 | Key idea: generate weights locally | `normalized` |
| 51 | Generated weighting-function diffusion | `visual-preserved` |
| 52 | Learned vs generated comparison 1 | `visual-preserved` |
| 53 | Learned vs generated comparison 2 | `visual-preserved` |
| 54 | Learned vs generated comparison 3 | `visual-preserved` |
| 55 | Visibility BVH / connection structure | `visual-preserved` |
| 56 | Probe weighted integral / bake propagation | `visual-preserved` |
| 57 | 3→8→8→1 representation network | `visual-preserved` |
| 58 | Invalid support points visual | `visual-preserved` |
| 59 | Probe-inside-geometry fallback | `visual-preserved` |
| 60 | Adaptive hierarchy | `visual-preserved` |
| 61 | Training-as-function pivot | `visual-preserved` |
| 62 | Hypernetwork idea | `visual-preserved` |
| 63 | Generator network training | `normalized` |
| 64 | Generator network structure | `visual-preserved` |
| 65 | Generator result + refinement | `visual-preserved` |
| 66 | Complete system schematic | `visual-preserved` |
| 67 | Results divider | `merged-with-adjacent` |
| 68 | Sponza NLG result | `visual-preserved` |
| 69 | Sponza ground truth | `visual-preserved` |
| 70 | Cornell 2×2×2 comparison | `visual-preserved` |
| 71 | Cornell 2×2×2 error | `visual-preserved` |
| 72 | Cornell 9×9×9 comparison | `visual-preserved` |
| 73 | Cornell 9×9×9 error | `visual-preserved` |
| 74 | Shipped-map visual 1 | `visual-preserved` |
| 75 | Shipped-map visual 2 | `visual-preserved` |
| 76 | Shipped-map visual 3 | `visual-preserved` |
| 77 | Shipped-map visual 4 | `visual-preserved` |
| 78 | Shipped-map visual + probe density | `visual-preserved` |
| 79 | Precomputation timing table | `visual-preserved` |
| 80 | Memory table | `visual-preserved` |
| 81 | Runtime timing table (MLP) | `visual-preserved` |
| 82 | Per-pixel cost / search for alternative | `normalized` |
| 83 | ReLU Fields / limitation | `visual-preserved` |
| 84 | Product Field construction | `visual-preserved` |
| 85 | Variable-resolution benefit | `normalized` |
| 86 | Variable-resolution examples | `visual-preserved` |
| 87 | Product-field hypernetwork / resolution selection | `visual-preserved` |
| 88 | Product Field runtime table | `visual-preserved` |
| 89 | MLP vs Product Field visual | `visual-preserved` |
| 90 | Product Field not adopted | `normalized` |
| 91 | Volumetric leakage drawback | `visual-preserved` |
| 92 | Conclusions divider | `merged-with-adjacent` |
| 93 | Production success / no silver bullet | `normalized` |
| 94 | ML compute-cost conclusions | `normalized` |
| 95 | ML-in-games domain conclusions | `normalized` |
| 96 | Acknowledgements | `normalized` |
| 97 | Q&A title only | `omitted-with-reason` | Q&A title only; no unique technical content. |

## Totals

- normalized: **30**
- merged-with-adjacent: **7**
- visual-preserved: **59**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **97 / 97**

`visual-preserved` means the slide's visual/formula/table/comparison semantics were explicitly reviewed and retained in prose, tables, equations, or reconstructed diagrams. It does not imply that the original copyrighted screenshot was copied into the repository.

The only omitted unit is slide 97, a Q&A title slide with no unique technical content.
