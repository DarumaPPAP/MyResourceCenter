from pathlib import Path
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
documents = json.loads((root / 'catalog' / 'documents.json').read_text(encoding='utf-8'))
V1_MARKER = '<!-- KNOWLEDGE_ENHANCED_V1 -->'; V2_MARKER = '<!-- KNOWLEDGE_ENHANCED_V2 -->'
HEADING_RE = re.compile(r'^#{1,3}\s+\S+', re.MULTILINE)
ADVISORY_V2_CHARS = 6500; ADVISORY_V2_HEADINGS = 12
SIGNALS = {
    'coverage': re.compile(r'^##\s+原資料カバレッジ\s*$', re.MULTILINE),
    'technical': re.compile(r'^#{2,3}\s+.*(?:Architecture|Pipeline|Algorithm|Math|実装詳細|技術詳細|Data|Buffer|Resource|構造|データ|パイプライン|アルゴリズム).*$', re.MULTILINE | re.IGNORECASE),
    'decision': re.compile(r'^#{2,3}\s+.*(?:採用案|捨てた案|代替案|Trade[- ]?off|比較|理由).*$', re.MULTILINE | re.IGNORECASE),
    'performance': re.compile(r'^#{2,3}\s+.*(?:性能|Performance|GPU|CPU|Memory|Bandwidth|品質).*$', re.MULTILINE | re.IGNORECASE),
    'failure': re.compile(r'^#{2,3}\s+.*(?:Failure|失敗|制約|Constraint|Artifact|課題|弱点).*$', re.MULTILINE | re.IGNORECASE),
    'validation': re.compile(r'^#{2,3}\s+.*(?:再現|検証|Validation|Reproduction|Debug).*$', re.MULTILINE | re.IGNORECASE),
    'boundary': re.compile(r'^##\s+情報境界\s*$', re.MULTILINE),
    'figure': re.compile(r'!\[[^\]]+\]\([^)]+\)'),
}

def substantive_text(text):
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', text)
    return text

def classify(text):
    if V2_MARKER in text: return 'V2'
    if V1_MARKER in text: return 'V1'
    return 'unmarked'

def audit(document):
    path = root / document['path']; text = path.read_text(encoding='utf-8')
    chars = len(re.sub(r'\s+', '', substantive_text(text))); headings = len(HEADING_RE.findall(text))
    signals = {name: bool(pattern.search(text)) for name, pattern in SIGNALS.items()}; missing = [n for n,p in signals.items() if not p]; version = classify(text)
    warnings=[]
    if version == 'V2' and chars < ADVISORY_V2_CHARS: warnings.append(f'substantiveChars<{ADVISORY_V2_CHARS}')
    if version == 'V2' and headings < ADVISORY_V2_HEADINGS: warnings.append(f'headings<{ADVISORY_V2_HEADINGS}')
    # Coverage table is optional in Human Note. Detailed QA lives in evidence workspace.
    missing_required = sorted({'boundary'}.intersection(missing))
    if version == 'V2' and not missing_required: priority='ready'
    elif version == 'V1' and (chars < ADVISORY_V2_CHARS or headings < ADVISORY_V2_HEADINGS or len(missing) >= 4): priority='high'
    elif version == 'V1': priority='medium'
    else: priority='high'
    return {'file':document['file'],'path':document['path'],'title':document.get('title',document['file']),'version':version,'substantiveChars':chars,'headingCount':headings,'signals':signals,'missingSignals':missing,'densityWarnings':warnings,'migrationPriority':priority}

rows=[audit(d) for d in documents]
rows.sort(key=lambda r:({'high':0,'medium':1,'ready':2}.get(r['migrationPriority'],3),r['substantiveChars']))
summary={'documentCount':len(rows),'v1Count':sum(r['version']=='V1' for r in rows),'v2Count':sum(r['version']=='V2' for r in rows),'highPriorityCount':sum(r['migrationPriority']=='high' for r in rows),'mediumPriorityCount':sum(r['migrationPriority']=='medium' for r in rows),'readyCount':sum(r['migrationPriority']=='ready' for r in rows),'densityWarningCount':sum(bool(r['densityWarnings']) for r in rows)}
payload={'summary':summary,'documents':rows}
if '--json' in sys.argv: print(json.dumps(payload,ensure_ascii=False,indent=2))
else:
    print(f'Knowledge depth audit: {summary["documentCount"]} docs, V1={summary["v1Count"]}, V2={summary["v2Count"]}, high={summary["highPriorityCount"]}, medium={summary["mediumPriorityCount"]}, ready={summary["readyCount"]}, densityWarnings={summary["densityWarningCount"]}')
    print(); print('priority\tversion\tchars\theadings\twarnings\tmissing\tfile')
    for r in rows: print(f'{r["migrationPriority"]}\t{r["version"]}\t{r["substantiveChars"]}\t{r["headingCount"]}\t{",".join(r["densityWarnings"])}\t{",".join(r["missingSignals"])}\t{r["file"]}')
