# Contributing / Library Operations

## Web resource
`register-website` Skillに従う。

## Document resource
Google Drive `KnowledgeLibrary/Sources/未登録` → format別原本保管 → Markdown化 → strengthen → figure extraction → Catalog更新 → Validation → Merge の順。

## Separation contract
- `MyResourceCenter`: private Source of Truth。Source Fact / general knowledge / converted documents / figures / catalogs / skills / validationを保持する。
- `MyResourceCenter-Portal`: Human向け公開Portal。HTML / CSS / JS / GitHub Pages / public-safe metadataのみを保持する。
- `Unity-Knowledge-Products`: Unity implementation contextを保持する。

同じ成果物を複数repoへ二重管理しない。

- Portal UIは `MyResourceCenter-Portal` のみで管理する。
- Markdown本文・図版・原資料追跡情報は `MyResourceCenter` のみを正本とする。
- Portalへ同期する場合はpublic-safe metadataへ限定する。
- Unity-Knowledge-ProductsはResource ID / URL / MyResourceCenter pathを参照して派生Knowledgeを作る。
