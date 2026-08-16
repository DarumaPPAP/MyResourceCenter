# Legacy 原資料インベントリ

このファイルは既存資料のLegacy inventory / Google Drive参照を維持するために残しています。

**2026-08-16以降の新規Original Sourceは言語別フォルダを正本とします。**

- Japanese Original: [`../Japanese/`](../Japanese/)
- English Original: [`../English/`](../English/)
- Englishから生成する日本語Knowledge Note: [`../markdown/`](../markdown/)
- 原本メタデータ正本: `../../catalog/originals.json`

## New routing policy

```text
Japanese Source
  → sources/Japanese/
  → OriginalをそのままHuman向け正本として利用
  → SRC + CAT
  → DONE_ORIGINAL

English Source
  → sources/English/
  → 日本語Source-faithful Knowledge Noteをsources/markdown/へ生成
  → SRC + MAP + TXT + VIS + NOTE + REP + QA + CAT
  → DONE_JAPANESE_REBUILD
```

既存Legacy原資料をこの変更だけで自動移動しません。移行は別作業として明示的に行います。

GitHubの単一ファイル上限を超えるPPTX等はGitへ無理に複製せず、Google Drive等のOriginal URLをCatalogで保持します。

## Legacy PDF inventory

- [large_scale_cbt_slides_siggraph_advances_2024.pdf](https://drive.google.com/file/d/1ra0PbNCNcUl7xj2NKkwrQwbzN4BnzRrV/view) — 12.2 MiB
- [SIGGRAPH Advances 2024 - Hemispheres Presentation Notes.pdf](https://drive.google.com/file/d/1sy6vys_8cikTUBdBwZe-q5hQtHdL_suw/view) — 47.0 MiB
- [Apers_Advances-s2024_Shipping-Dynamic-GI.pdf](https://drive.google.com/file/d/1Tox5QnuDzWDQ1Q_PVVeZSEbTv-satADk/view) — 7.0 MiB
- [AdavanceRealtimeRendering_NanoMesh0810.pdf](https://drive.google.com/file/d/1obT-tA734X8LlgmAzc6bok_QvMUsKv-c/view) — 2.6 MiB
- [Advances 2025 - Raytracing the world of Assassin's Creed Shadows.pdf](https://drive.google.com/file/d/1UvRLS-vA9eTU_EQ2n7rVMd5JfrrGZ9QL/view) — 13.6 MiB
- [AVBOIT_SIG2025_MDROBOT-final.pdf](https://drive.google.com/file/d/10sUfQ6bC9Xba1PAnoTZEpdRlait8lFUk/view) — 5.8 MiB
- [CEDEC2024_学園アイドルマスター_モバイル性能を限界まで引き出すレンダリングパイプライン.pdf](https://drive.google.com/file/d/1Fex6eoFhMVWsnmfaMkqSw3KTysZl1Xft/view) — 7.2 MiB
- [Frostbite PB and unified volumetrics.pdf](https://drive.google.com/file/d/1E2HT57uLj3v6Fghj2_4odWqII3uIOJWB/view) — 6.6 MiB

## Legacy PPTX inventory

- [Advances_SIGGRAPH_2024_VisibilityVRS-SIGGRAPH_Advances_2024.pptx](https://drive.google.com/file/d/1ERe4e4zE-U79lv8QPPV1VxbJXxDJOi37/view) — 34.7 MiB
- [Advances_2024_Caldera_Atvi_new_template.pptx](https://drive.google.com/file/d/1jiChGgro-bgeh398mF5V-vRUIheKanZP/view) — 139.4 MiB
- [Flexible and Extensible Shader Authoring in Frostbite with Serac-SIGGRAPH2024Advances_8.2.2024.pptx](https://drive.google.com/file/d/1bVURJft8uAdp6aCq9ueeHYAsyVfwkKwm/view) — 76.5 MiB
- [Advances_SIGGRAPH_2024_Neural_LightGrid - 29.07.pptx](https://drive.google.com/file/d/1nMUHUxJDiHzFET5cQwUanW4652DuL9zU/view) — 147.9 MiB
- [sss-siggraph-2025-advances-published.pptx](https://drive.google.com/file/d/1rYjv2_KuwqYUyqVdO9EdtxO7OTTOxybs/view) — 386.0 MiB
- [s2025_stb_lighting_v1.1.pptx](https://drive.google.com/file/d/1rpyyQc8HvaX5lStFa-YefposJjGO4xU0/view) — 106.3 MiB
- [SOUSA_SIGGRAPH_2025_Final.pptx](https://drive.google.com/file/d/1caexXCgoO1zDddHUl8bPsrsr5LNdIYa5/view) — 93.6 MiB
- [Strand Hair in IJGC - Final Slides (Post-Conference).pptx](https://drive.google.com/file/d/1EcWb7hDcGdfLmeooDze7yFad3KvTzKKz/view) — 111.6 MiB
- [ORCA Siggraph r3.4_ Advances.pptx](https://drive.google.com/file/d/1olyBBMv7ioCNT0VayTXI48rbunSXM1jx/view) — 426.2 MiB
- [AlexanderMueller_Smolder_Siggraph26.pptx](https://drive.google.com/file/d/14cxwI3iYkFCrhb1-gfVAKBThauz-zqRe/view) — 258.8 MiB
- [Frostbite PB and unified volumetrics.pptx](https://drive.google.com/file/d/1OkbS7E0wkly1drrra9afwBK1Zco8bT_k/view) — 154.1 MiB
