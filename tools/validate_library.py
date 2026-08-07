from pathlib import Path
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
cat = root / 'catalog'
meta = json.loads((cat / 'meta.json').read_text(encoding='utf-8'))
docs = json.loads((cat / 'documents.json').read_text(encoding='utf-8'))

IMAGE_RE = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')
HEADING_RE = re.compile(r'^#{1,3}\s+\S+', re.MULTILINE)
FIGURE_TYPE_RE = re.compile(r'knowledge-figure-design type:\s*(.+?)\s*-->')
FIGURE_GENERATION_MARKER = 'knowledge-figure-design generation: full-redesign-v2'

# KNOWLEDGE_ENHANCED_V1 documents are conference / technical knowledge notes,
# not short abstracts. These checks intentionally remain modest: they catch
# accidental "summary + a few figures" registrations without forcing every
# source into the same chapter count or prose length.
MIN_ENHANCED_NONSPACE_CHARS = 3500
MIN_ENHANCED_HEADINGS = 8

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


def validate_knowledge_depth(document, text, errors):
    if '<!-- KNOWLEDGE_ENHANCED_V1 -->' not in text:
        return

    nonspace_chars = len(re.sub(r'\s+', '', text))
    heading_count = len(HEADING_RE.findall(text))

    if '## この資料で分かること' not in text:
        errors.append(f'missing knowledge overview section: {document["file"]}')
    if nonspace_chars < MIN_ENHANCED_NONSPACE_CHARS:
        errors.append(
            f'knowledge note too thin: {document["file"]}: '
            f'{nonspace_chars} non-space chars < {MIN_ENHANCED_NONSPACE_CHARS}'
        )
    if heading_count < MIN_ENHANCED_HEADINGS:
        errors.append(
            f'knowledge note has too few sections: {document["file"]}: '
            f'{heading_count} headings < {MIN_ENHANCED_HEADINGS}'
        )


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

for d in docs:
    p = root / d['path']
    if not p.exists():
        errors.append(f'missing document: {p}')
        continue

    txt = p.read_text(encoding='utf-8')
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
    f'OK: {len(resources)} resources, {len(web)} websites, {len(docs)} documents, '
    f'{len(display_unique)} displayed figures, {len(localized_unique)} localized SVGs, '
    f'{len(source_unique)} source figures, {len(display_unique | source_unique)} image assets; '
    f'enhanced knowledge depth >= {MIN_ENHANCED_NONSPACE_CHARS} chars / '
    f'{MIN_ENHANCED_HEADINGS} headings; all localized SVGs use semantic full-redesign-v2; '
    f'27 knowledge figure diagram types; public Portal artifacts separated'
)
