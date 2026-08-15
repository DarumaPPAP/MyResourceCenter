# Legacy #004 — Caldera Preservation Map

Primary source: `Advances_2024_Caldera_Atvi_new_template.pptx`  
Google Drive file ID: `1jiChGgro-bgeh398mF5V-vRUIheKanZP`  
Source units: **14 slides**  
Speaker Notes: **reviewed and retained where present**

Every source slide is assigned exactly one Preservation Map state.

| Slide | Source topic | State | Preservation decision |
|---:|---|---|---|
| 1 | Open Sourcing Call of Duty: Warzone's Caldera Map | normalized | Title, Marc Chevalier, SIGGRAPH 2024, proceeding/write-up URLs, acknowledgements retained. |
| 2 | Agenda | normalized | Statistics → Demo → Access → Contribute order retained. |
| 3 | Caldera / largest USD donation / OpenUSD | normalized | 8×8 primary grid, independent streaming cells, PBR PNG references, proprietary material approximation and project motivation retained. |
| 4 | Dataset statistics | visual-preserved | Exact 8 metrics retained in table and `caldera__statistics_reconstructed_ja.svg`. Source CSV URL retained. |
| 5 | Demo / usdview / Omniverse | visual-preserved | Demo/viewer context and source URLs retained; screenshot's role represented in prose rather than copied. |
| 6 | Access repositories | normalized | OpenUSD, NVIDIA-Omniverse and Activision/caldera repositories and Notes context retained. |
| 7 | Data Game vs Data USD | merged-with-adjacent | Comparison, 772,722 files, blosc note, seasons/TOD, ~500MB cell, ~15s cell load and order-of-one-hour full load integrated into data-access section. |
| 8 | USD translation | merged-with-adjacent | Translation hierarchy and source/converted cells merged into one section and reconstructed figure. Slide timing and conflicting Speaker Notes timing are both retained without reconciliation. |
| 9 | Caldera Player Data | visual-preserved | Player-data fields and 4M-player-frame Notes value retained and reconstructed visually. |
| 10 | Activision Research access | normalized | Research URL, email and GitHub access note retained. |
| 11 | Thank You / Questions | normalized | Closing context and speaker identity retained. |
| 12 | All Caldera links QR | omitted-with-reason | Duplicate pointer to `https://github.com/Activision/caldera`; URL already preserved on slides 6 and 10. No unique technical content. |
| 13 | Appendix divider | merged-with-adjacent | Divider merged into slide 14 Appendix section; section boundary retained. |
| 14 | Referencing / Payloads / Camera | visual-preserved | Code screenshot semantics, USD references/payloads, variant/purpose/PointInstancer/metadata and camera Notes retained as code/prose. |

## Preservation totals

- `normalized`: **6**
- `merged-with-adjacent`: **3**
- `visual-preserved`: **4**
- `omitted-with-reason`: **1**
- `unreadable`: **0**
- accounted: **14 / 14**

## High-risk fidelity points

1. Slide 4 statistics are copied as authored; `580 GB` is contextualized from Speaker Notes as raw/shared game assets rather than silently relabeled as the Caldera USD package size.
2. Slide 8 contains an authored discrepancy. Slide body says **2 min / streaming cell** and **3 h / entire level**; Speaker Notes say **roughly 3 min / cell** and **about 6 h for all geometric data**. Both survive.
3. Slide 9's **4 million player frames** exists in Speaker Notes, not the visible slide body; it is preserved as a Notes-derived fact.
4. Slide 14 is image-heavy. Its code structure is transcribed semantically rather than treated as decorative imagery.
5. Slide 12 is the sole omission and is omitted only because its access URL is already retained elsewhere.
