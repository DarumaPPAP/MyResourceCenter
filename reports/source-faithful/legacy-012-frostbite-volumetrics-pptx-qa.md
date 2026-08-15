# Legacy #012 QA — Physically-Based & Unified Volumetric Rendering in Frostbite (PPTX)

## Source identity

- Primary Source: `Frostbite PB and unified volumetrics.pptx`
- Google Drive ID: `1OkbS7E0wkly1drrra9afwBK1Zco8bT_k`
- MIME: `application/vnd.openxmlformats-officedocument.presentationml.presentation`
- Original size: **161,581,047 bytes**
- Document ID: `DOC-A8BE92FD5EEA`
- Slides: **57**
- Speaker Notes files: **57 / 57**
- Substantive Speaker Notes: **52 / 57**
- Visual review: **57 / 57**

## Coverage

- normalized: **27**
- merged-with-adjacent: **3**
- visual-preserved: **26**
- omitted-with-reason: **1**
- unreadable: **0**
- accounted: **57 / 57**

## High-risk facts rechecked

- Default **8×8 volume tiles / 64 depth slices**; Frostbite light tiles **16×16**.
- PPTX Notes memory examples: 720p `160×90×64 ≈7 MB`, 1080p `240×135×64 ≈15 MB` per RGBA16F texture.
- V-Buffer: **RGBA16F ×2** with scattering/extinction and emissive/phase.
- Single-lobe HG phase; wavelength-independent extinction is explicitly a Source-era simplification.
- Temporal: Halton jitter, material+scattering synchronized jitter, history reprojection, **5% current blend**.
- Slide 28 naive accumulation remains explicitly **Wrong**; slide 29 analytic transmittance integral is retained as the correction.
- PS4 / 900p / 64 slices: **8×8 total 2.95 ms / 16×16 total 0.83 ms**.
- 8×8 scattering: local lights **1.1 ms**, sun **+0.5 ms**, temporal **+0.4 ms**.
- VSM: **3-level** camera-following clip-map; Notes add world-space snapping and atlas binding.
- VSM debug Notes retain **32³ / 48³** and Amanatides & Woo voxel traversal.
- Particle voxelization retains `1.0f → 2048u`, `InterlockedAdd`, UINT→Float16 conversion and extinction-conservative normalization.
- Source-era claims and future-work remain dated; no current-engine generalization added.

## PPTX-specific value vs PDF source

This Source is not treated as a duplicate transcription of the PDF. Speaker Notes add implementation rationale and failure boundaries, including light-list reuse motivation, extinction-vs-transmittance storage rationale, temporal deep-compositing problem, analytic integration derivation, VSM atlas/clip-map details, and atomic particle voxelization rationale.

## Representation QA

- 4 reconstructed SVGs are explanatory representations derived only from Source text/Notes.
- Original slide visuals remain accounted by visual review; reconstructed SVGs do not claim pixel-identical preservation.
- All SVG files parse as XML.

## Gates

`SRC / MAP / TXT / VIS / NOTE / REP / QA / CAT`

CAT read-back complete: `RES-20260816-012` / AIResourceDatabase row 93 / KnowledgePortal SourceData row 93 / KnowledgePortal Catalog row 3484. All gates are CLOSED.
