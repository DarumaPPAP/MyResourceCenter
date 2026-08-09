from pathlib import Path
import json
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
cat = root / 'catalog'
meta = json.loads((cat / 'meta.json').read_text(encoding='utf-8'))
docs = json.loads((cat / 'documents.json').read_text(encoding='utf-8'))

IMAGE_RE = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')
HEADING_RE = re.compile(r'^#{1,3}\s+\S+', re.MULTILINE)
FIGURE_TYPE_RE = re.compile(r'knowledge-figure-design type:\s*(.+?)\s*-->')
FIGURE_GENERATION_MARKER = 'knowledge-figure-design generation: full-redesign-v2'
V1_MARKER = '<!-- KNOWLEDGE_ENHANCED_V1 -->'
V2_MARKER = '<!-- KNOWLEDGE_ENHANCED_V2 -->'

# Legacy V1 checks remain intentionally modest so the existing library can be
# migrated without breaking all documents at once.
MIN_V1_NONSPACE_CHARS = 3500
MIN_V1_HEADINGS = 8

# V2 is a source-complete technical note, not an abstract. The char threshold
# is only a backstop; structural/source-coverage checks below are the primary
# acceptance criteria. Generic checklists and comments do not count toward it.
MIN_V2_SUBSTANTIVE_CHARS = 6500
MIN_V2_HEADINGS = 12
MIN_V2_COVERAGE_ROWS = 2

V2_REQUIRED_HEADING_PATTERNS = {
    'knowledge overview': re.compile(r'^##\s+この資料で分かること\s*$', re.MULTILINE),
    'source coverage': re.compile(r'^##\s+原資料カバレッジ\s*$', re.MULTILINE),
    'information boundary': re.compile(r'^##\s+情報境界\s*$', re.MULTILINE),
    'knowledge notes': re.compile(r'^##\s+Knowledge Notes(?:\s+—.*)?\s*$', re.MULTILINE),
}

V2_DETAIL_SIGNAL_PATTERNS = {
    'technical detail': re.compile(
        r'^#{2,3}\s+.*(?:Architecture|Pipeline|Algorithm|Math|実装詳細|技術詳細|Data|Buffer|Resource|構造|データ|パイプライン|アルゴリズム).*$'
        , re.MULTILINE | re.IGNORECASE
    ),
    'decision/performance': re.compile(
        r'^#{2,3}\s+.*(?:採用案|捨てた案|代替案|Trade[- ]?off|性能|Performance|品質|Failure|制約|Constraint|比較).*$'
        , re.MULTILINE | re.IGNORECASE
    ),
    'reproduction/validation': re.compile(
        r'^#{2,3}\s+.*(?:再現|検証|Validation|Reproduction|Debug).*$'
        , re.MULTILINE | re.IGNORECASE
    ),
}

# Human Portal implementation belongs only to MyResourceCenter-Portal.
PROHIBITED_PORTAL_FILES = [
    'index.html',
    'websites.html',
    'documents.html',
    'assets/portal.js',
    'assets/site.css',
    '.github/workflows/deploy-pages.yml',
]

# Knowledge Figure generation is part of the document-registration contract.
REQUIRED_FIGURE_SKILL_FILES = [
    '.ai/skills/knowledge-figure-design/SKILL.md',
    '.ai/skills/knowledge-figure-design/references/style-guide.md',
    '.ai/skills/knowledge-figure-design/references/svg-grammar.md',
    '.ai/skills/knowledge-figure-design/references/types-system.md',
    '.ai/skills/knowledge-figure-design/references/types-flow.md',
    '.ai/skills/knowledge-figure-design/references/types-data.md',
    '.ai/skills/knowledge-figure-design/references/types-time.md',
    '.ai/skills/knowledge-figure-design/references/types-compare.md',
    '.ai/skills/knowledge-figure-design/references/types-chart.md',
    '.ai/skills/knowledge-figure-design/references/figure-review.md',
    '.ai/skills/knowledge-figure-design/references/THIRD_PARTY_NOTICE.md',
]

EXPECTED_DIAGRAM_TYPES = [
    'Architecture',
    'IT current-state',
    'High-Level',
    'Layer stack',
    'Nested',
    'Tree',
    'Org chart',
    'Flowchart',
    'Sequence',
    'State machine',
    'Swimlane',
    'Process',
    'Data flow',
    'DP integration',
    'ER / data model',
    'Medallion',
    'DP security matrix',
    'Timeline',
    'Gantt',
    'Loop / flywheel',
    'Quadrant',
    'Radar / Spider',
    'Venn',
    'Pyramid / funnel',
    'Bar chart',
    'Line chart',
    'Scatter plot',
]


def load_shards(manifest_name):
    manifest = json.loads((cat / manifest_name).read_text(encoding='utf-8'))
    rows = []
    for shard in manifest['shards']:
        rows.extend(json.loads((cat / shard).read_text(encoding='utf-8')))
    return manifest, rows


def repo_image_path(markdown_path, ref):
    target = (markdown_path.parent / ref).resolve()
    return target.relative_to(root.resolve()).as_posix()


def substantive_text(text):
    # Do not let metadata/comments or the generic end checklist satisfy depth.
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.split(r'^##\s+Knowledge Notes(?:\s+—.*)?\s*$', text, maxsplit=1, flags=re.MULTILINE)[0]
    text = re.sub(r'^\s*- \[[ xX]\].*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'!\[[^\]]*\]\([^)]+\)', '', text)
    text = re.sub(r'^\*図:.*$', '', text, flags=re.MULTILINE)
    return text


def count_coverage_rows(text):
    match = re.search(
        r'^##\s+原資料カバレッジ\s*$\n(?P<body>.*?)(?=^##\s+|\Z)',
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match:
        return 0
    rows = []
    for line in match.group('body').splitlines():
        stripped = line.strip()
        if not (stripped.startswith('|') and stripped.endswith('|')):
            continue
        cells = [cell.strip() for cell in stripped.strip('|').split('|')]
        if cells and all(re.fullmatch(r':?-{3,}:?', cell) for cell in cells):
            continue
        rows.append(cells)
    # First non-separator row is the table header.
    return max(0, len(rows) - 1)


def validate_v1_depth(document, text, errors):
    nonspace_chars = len(re.sub(r'\s+', '', text))
    heading_count = len(HEADING_RE.findall(text))

    if '## この資料で分かること' not in text:
        errors.append(f'missing knowledge overview section: {document["file"]}')
    if nonspace_chars < MIN_V1_NONSPACE_CHARS:
        errors.append(
            f'knowledge note too thin: {document["file"]}: '
            f'{nonspace_chars} non-space chars < {MIN_V1_NONSPACE_CHARS}'
        )
    if heading_count < MIN_V1_HEADINGS:
        errors.append(
            f'knowledge note has too few sections: {document["file"]}: '
            f'{heading_count} headings < {MIN_V1_HEADINGS}'
        )


def validate_v2_depth(document, text, errors):
    body = substantive_text(text)
    substantive_chars = len(re.sub(r'\s+', '', body))
    heading_count = len(HEADING_RE.findall(text))

    if 'source_scope:' not in text:
        errors.append(f'V2 missing source_scope metadata: {document["file"]}')
    if 'coverage_status:' not in text:
        errors.append(f'V2 missing coverage_status metadata: {document["file"]}')

    for label, pattern in V2_REQUIRED_HEADING_PATTERNS.items():
        if not pattern.search(text):
            errors.append(f'V2 missing {label} section: {document["file"]}')

    for label, pattern in V2_DETAIL_SIGNAL_PATTERNS.items():
        if not pattern.search(text):
            errors.append(f'V2 missing {label} section: {document["file"]}')

    coverage_rows = count_coverage_rows(text)
    if coverage_rows < MIN_V2_COVERAGE_ROWS:
        errors.append(
            f'V2 source coverage table too small: {document["file"]}: '
            f'{coverage_rows} rows < {MIN_V2_COVERAGE_ROWS}'
        )

    if substantive_chars < MIN_V2_SUBSTANTIVE_CHARS:
        errors.append(
            f'V2 knowledge note too thin: {document["file"]}: '
            f'{substantive_chars} substantive non-space chars < {MIN_V2_SUBSTANTIVE_CHARS}'
        )

    if heading_count < MIN_V2_HEADINGS:
        errors.append(
            f'V2 knowledge note has too few sections: {document["file"]}: '
            f'{heading_count} headings < {MIN_V2_HEADINGS}'
        )


def validate_knowledge_depth(document, text, errors):
    if V2_MARKER in text:
        validate_v2_depth(document, text, errors)
        return
    if V1_MARKER in text:
        validate_v1_depth(document, text, errors)


def validate_figure_skill(errors):
    for required in REQUIRED_FIGURE_SKILL_FILES:
        if not (root / required).exists():
            errors.append(f'missing knowledge figure skill file: {required}')

    skill_path = root / '.ai/skills/knowledge-figure-design/SKILL.md'
    if not skill_path.exists():
        return

    skill_text = skill_path.read_text(encoding='utf-8')
    missing_types = [name for name in EXPECTED_DIAGRAM_TYPES if name not in skill_text]
    if missing_types:
        errors.append(
            'knowledge figure skill missing diagram types: ' + ', '.join(missing_types)
        )
    if FIGURE_GENERATION_MARKER not in skill_text:
        errors.append('knowledge figure skill missing semantic generation contract marker')


def validate_localized_figures(localized_paths, errors):
    for image in sorted(localized_paths):
        path = root / image
        if not path.exists():
            continue
        text = path.read_text(encoding='utf-8')
        match = FIGURE_TYPE_RE.search(text)
        if not match:
            errors.append(f'localized SVG not regenerated with knowledge-figure-design: {image}')
            continue
        figure_type = match.group(1).strip()
        if figure_type not in EXPECTED_DIAGRAM_TYPES:
            errors.append(f'unknown knowledge figure diagram type: {image}: {figure_type}')
        if FIGURE_GENERATION_MARKER not in text:
            errors.append(f'localized SVG missing semantic full-redesign contract: {image}')
        if '#0b1020' in text.lower():
            errors.append(f'legacy NanoMesh-era canvas token remains in localized SVG: {image}')
        if '<script' in text.lower() or '<foreignobject' in text.lower():
            errors.append(f'unsafe/non-portable SVG construct in localized figure: {image}')


web_manifest, web = load_shards('websites.json')
res_manifest, resources = load_shards('resources.json')
errors = []

if meta['documentCount'] != len(docs):
    errors.append('documentCount mismatch')
if meta['websiteCount'] != len(web):
    errors.append('websiteCount mismatch')
if meta['resourceCount'] != len(resources):
    errors.append('resourceCount mismatch')
if web_manifest['count'] != len(web):
    errors.append('website manifest count mismatch')
if res_manifest['count'] != len(resources):
    errors.append('resource manifest count mismatch')

localized_unique = set()
source_unique = set()
display_unique = set()
v1_count = 0
v2_count = 0

for d in docs:
    p = root / d['path']
    if not p.exists():
        errors.append(f'missing document: {p}')
        continue

    txt = p.read_text(encoding='utf-8')
    if V2_MARKER in txt:
        v2_count += 1
    elif V1_MARKER in txt:
        v1_count += 1
    validate_knowledge_depth(d, txt, errors)

    markdown_images = [repo_image_path(p, ref) for ref in IMAGE_RE.findall(txt)]
    catalog_images = d.get('images', [])
    source_images = d.get('sourceImages', [])

    if d.get('imageCount') != len(catalog_images):
        errors.append(f'imageCount mismatch: {d["file"]}')
    if d.get('localizedImageCount', 0) != sum(1 for x in catalog_images if x.endswith('_ja.svg')):
        errors.append(f'localizedImageCount mismatch: {d["file"]}')
    if d.get('sourceImageCount', 0) != len(source_images):
        errors.append(f'sourceImageCount mismatch: {d["file"]}')
    if len(markdown_images) != len(set(markdown_images)):
        errors.append(f'duplicate Markdown image reference: {d["file"]}')
    if sorted(markdown_images) != sorted(catalog_images):
        errors.append(f'Markdown/catalog image membership mismatch: {d["file"]}')

    for image in catalog_images:
        if not (root / image).exists():
            errors.append(f'missing catalog image: {d["file"]}: {image}')
        display_unique.add(image)
        if image.endswith('_ja.svg'):
            localized_unique.add(image)

    for image in source_images:
        if not (root / image).exists():
            errors.append(f'missing source image: {d["file"]}: {image}')
        source_unique.add(image)

if meta.get('imageCount') != len(display_unique):
    errors.append('meta imageCount mismatch')
if meta.get('localizedImageCount') != len(localized_unique):
    errors.append('meta localizedImageCount mismatch')
if meta.get('sourceImageCount') != len(source_unique):
    errors.append('meta sourceImageCount mismatch')
if meta.get('imageAssetCount') != len(display_unique | source_unique):
    errors.append('meta imageAssetCount mismatch')

for prohibited in PROHIBITED_PORTAL_FILES:
    if (root / prohibited).exists():
        errors.append(f'public Portal artifact must live in MyResourceCenter-Portal: {prohibited}')

validate_figure_skill(errors)
validate_localized_figures(localized_unique, errors)

if errors:
    print('FAILED')
    for e in errors:
        print('-', e)
    sys.exit(1)

print(
    f'OK: {len(resources)} resources, {len(web)} websites, {len(docs)} documents '
    f'(V1={v1_count}, V2={v2_count}), '
    f'{len(display_unique)} displayed figures, {len(localized_unique)} localized SVGs, '
    f'{len(source_unique)} source figures, {len(display_unique | source_unique)} image assets; '
    f'V1 depth >= {MIN_V1_NONSPACE_CHARS} chars / {MIN_V1_HEADINGS} headings; '
    f'V2 depth >= {MIN_V2_SUBSTANTIVE_CHARS} substantive chars / {MIN_V2_HEADINGS} headings '
    f'+ source coverage + technical/decision/validation sections; '
    f'all localized SVGs use semantic full-redesign-v2; '
    f'27 knowledge figure diagram types; public Portal artifacts separated'
)

print('\n--- Knowledge Note depth audit ---')
subprocess.run([sys.executable, str(root / 'tools' / 'audit_knowledge_depth.py')], check=True)
