# Contributing / Library Operations

## Web resource
`register-website` Skillに従う。

## Document resource
Google Drive `KnowledgeLibrary/Sources/未登録` → format別原本保管 → Markdown化 → strengthen → figure extraction → GitHub publish の順。

## Separation contract
- MyResourceCenter: Source Fact / general knowledge / converted documents
- Unity-Knowledge-Products: Unity implementation context

同じ情報を2repoへコピーするのではなく、Unity-Knowledge-ProductsはResource ID / URL / MyResourceCenter pathを参照して派生Knowledgeを作る。
