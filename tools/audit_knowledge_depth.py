from pathlib import Path
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
documents = json.loads((root / 'catalog' / 'documents.json').read_text(encoding='utf-8'))

V1_MARKER = '<!-- KNOWLEDGE_ENHANCED_V1 -->'
V2_MARKER = '<!-- KNOWLEDGE_ENHANCED_V2 -->'
HEADING_RE = re.compile(r'^#{1,3}\s+\S+', re.MULTILINE)
ADVISORY_V2_CHARS = 6500
ADVISORY_V2_HEADINGS = 12

SIGNALS = {
    'coverage': re.compile(r'^##\s+原資料カバレッジ\s*$', re.MULTILINE),
    'technical': re.compile(r'^#{2,3}\s+.*(?:Architecture|Pipeline|Algorithm|Math|実装詳細|技術詳細|Data|Buffer|Resource|構造|データ|パイプライン|アルゴリズム).*$', re.MULTILINE | re.IGNORECASE),
    'decision': re.compile(r'^#{2,3}\s+.*(?:採用案|捨てた案|代替案|Trade[- ]?off|比較|理由).*$', re.MULTILINE | re.IGNORECASE),
    'performance': re.compile(r'^#{2,3}\s+.*(?:性能|Performance|GPU|CPU|Memory|Bandwidth|品質).*$', re.MULTILINE | re.IGNORECASE),
    'failure': re.compile(r'^#{2,3}\s+.*(?:Failure|失敗|制約|Constraint|Artifact|課題|弱点).*$', re.MULTILINE | re.IGNORECASE),
    'validation': re.compile(r'^#{2,3}\s+.*(?:再現|検証|Validation|Reproduction|Debug).*$', re.MULTILINE | re.IGNORECASE),
    'boundary': re.compile(r'^##\s+情報境界\s*$', re.MULTILINE),
}


def substantive_text(text):
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.split(r'^##\s+Knowledge Notes(?:\s+—.*)?\s*$', text, maxsplit=1, flags=re.MULTILINE)[0]
    text = re.sub(r'^\s*- \[[ xX]\].*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', text)
    return text


def classify(text):
    if V2_MARKER in text:
        return 'V2'
    if V1_MARKER in text:
        return 'V1'
    return 'unmarked'


def audit(document):
    path = root / document['path']
    text = path.read_text(encoding='utf-8')
    chars = len(re.sub(r'\s+', '', substantive_text(text)))
    headings = len(HEADING_RE.findall(text))
    signals = {name: bool(pattern.search(text)) for name, pattern in SIGNALS.items()}
    missing = [name for name, present in signals.items() if not present]
    version = classify(text)

    density_warnings = []
    if version == 'V2' and chars < ADVISORY_V2_CHARS:
        density_warnings.append(f'substantiveChars<{ADVISORY_V2_CHARS}')
    if version == 'V2' and headings < ADVISORY_V2_HEADINGS:
        density_warnings.append(f'headings<{ADVISORY_V2_HEADINGS}')

    required_v2_signals = {'coverage', 'boundary'}
    missing_required = sorted(required_v2_signals.intersection(missing))
    if version == 'V2' and not missing_required:
        priority = 'ready'
    elif version == 'V1' and (chars < ADVISORY_V2_CHARS or headings < ADVISORY_V2_HEADINGS or len(missing) >= 4):
        priority = 'high'
    elif version == 'V1':
        priority = 'medium'
    else:
        priority = 'high'

    return {
        'file': document['file'], 'path': document['path'], 'title': document.get('title', document['file']),
        'version': version, 'substantiveChars': chars, 'headingCount': headings,
        'signals': signals, 'missingSignals': missing, 'densityWarnings': density_warnings,
        'migrationPriority': priority,
    }


rows = [audit(document) for document in documents]
rows.sort(key=lambda row: ({'high': 0, 'medium': 1, 'ready': 2}.get(row['migrationPriority'], 3), row['substantiveChars']))
summary = {
    'documentCount': len(rows),
    'v1Count': sum(1 for row in rows if row['version'] == 'V1'),
    'v2Count': sum(1 for row in rows if row['version'] == 'V2'),
    'highPriorityCount': sum(1 for row in rows if row['migrationPriority'] == 'high'),
    'mediumPriorityCount': sum(1 for row in rows if row['migrationPriority'] == 'medium'),
    'readyCount': sum(1 for row in rows if row['migrationPriority'] == 'ready'),
    'densityWarningCount': sum(1 for row in rows if row['densityWarnings']),
}
payload = {'summary': summary, 'documents': rows}

if '--json' in sys.argv:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
else:
    print('Knowledge depth audit: ' f'{summary["documentCount"]} docs, V1={summary["v1Count"]}, V2={summary["v2Count"]}, ' f'high={summary["highPriorityCount"]}, medium={summary["mediumPriorityCount"]}, ready={summary["readyCount"]}, densityWarnings={summary["densityWarningCount"]}')
    print()
    print('priority\tversion\tchars\theadings\twarnings\tmissing\tfile')
    for row in rows:
        print(f'{row["migrationPriority"]}\t{row["version"]}\t{row["substantiveChars"]}\t{row["headingCount"]}\t{",".join(row["densityWarnings"])}\t{",".join(row["missingSignals"])}\t{row["file"]}')
