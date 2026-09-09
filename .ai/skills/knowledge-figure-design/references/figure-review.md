# Figure Review

Generated / reconstructed visualはSource FactのDerived Representationであり、Originalの代替Evidenceではない。

## Required checks

1. **Source fidelity**: Node / Edge / Value / CausalityがCanonical OriginalまたはEvidenceにより支えられる。
2. **Semantic type**: `knowledge-figure-design type` が意図したdiagram familyと一致する。
3. **Readability**: desktop/mobile相当の縮小でも主要labelが読める。
4. **Overflow**: clipping / overlap / tiny textで情報を隠さない。
5. **Provenance**: `sources/evidence/<DOC-ID>/` またはdeployment recordからSource rangeへ戻れる。
6. **Storage**: reusable generated assetは `generated/figures/` に置く。Document Markdown配下へ埋め込まない。
7. **Safety**: `<script>` / unsafe external dependencyを含めない。

Final review後もFigureはDerived Artifactのままであり、AI groundingはCanonical Google Drive Originalへ戻る。
