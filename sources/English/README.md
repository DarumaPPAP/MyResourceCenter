# English Sources

英語で作成された原資料を保持し、日本語Source-faithful Knowledge Noteを生成するための入力フォルダです。

## Policy

- English原資料自体をOriginal Sourceとして保持する。
- Human向けには、重要資料を日本語へSource-faithful再生成する。
- 日本語再生成物は既存互換のため `sources/markdown/` に置く。
- 原資料の説明順、具体例、数値、Code、Equation、Speaker Notes、Visual-only factsを可能な限り保持する。
- 再構築FigureはOriginal Sourceの代替にしない。

## Completion model

```text
English Original Source
  ↓
SRC
  ↓
MAP
  ↓
TXT
  ↓
VIS
  ↓
NOTE
  ↓
REP
  ↓
QA
  ↓
CAT
  ↓
DONE_JAPANESE_REBUILD
```

詳細は以下を参照する。

- `.ai/skills/document-language-routing/SKILL.md`
- `.ai/skills/register-document/SKILL.md`
- `.ai/skills/strengthen-markdown/SKILL.md`
- `docs/SOURCE_FAITHFUL_REBUILD_PROTOCOL.md`

## Original handling

AIはユーザーが直接追加した原資料を勝手に移動・再圧縮・再エンコードしない。GitHubの単一ファイル上限等で格納できない場合のみ、Catalogへ外部保管先を記録する。
