from pathlib import Path
import json
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
cat = root / 'catalog'
meta = json.loads((cat / 'meta.json').read_text(encoding='utf-8'))
docs = json.loads((cat / 'legacy-document-metadata.json').read_text(encoding='utf-8'))
originals = json.loads((cat / 'originals.json').read_text(encoding='utf-8'))

FIGURE_TYPE_RE = re.compile(r'knowledge-figure-design type:\s*(.+?)\s*-->')
FIGURE_GENERATION_MARKER = 'knowledge-figure-design generation: full-redesign-v2'
PROHIBITED_PORTAL_FILES = ['index.html','websites.html','documents.html','assets/portal.js','assets/site.css','.github/workflows/deploy-pages.yml']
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
    '.ai/skills/representation-decision/SKILL.md',
]
EXPECTED_DIAGRAM_TYPES = ['Architecture','IT current-state','High-Level','Layer stack','Nested','Tree','Org chart','Flowchart','Sequence','State machine','Swimlane','Process','Data flow','DP integration','ER / data model','Medallion','DP security matrix','Timeline','Gantt','Loop / flywheel','Quadrant','Radar / Spider','Venn','Pyramid / funnel','Bar chart','Line chart','Scatter plot']
LEGACY_IMAGE_PREFIX = 'sources/markdown/images/'
GENERATED_IMAGE_PREFIX = 'generated/figures/legacy/'


def load_shards(manifest_name):
    manifest = json.loads((cat / manifest_name).read_text(encoding='utf-8'))
    rows = []
    for shard in manifest['shards']:
        rows.extend(json.loads((cat / shard).read_text(encoding='utf-8')))
    return manifest, rows


def resolve_legacy_image(path: str) -> str:
    if path.startswith(LEGACY_IMAGE_PREFIX):
        return GENERATED_IMAGE_PREFIX + path[len(LEGACY_IMAGE_PREFIX):]
    return path


def validate_figure_skill(errors):
    for required in REQUIRED_FIGURE_SKILL_FILES:
        if not (root / required).exists():
            errors.append(f'missing knowledge figure/representation skill file: {required}')
    skill_path = root / '.ai/skills/knowledge-figure-design/SKILL.md'
    if not skill_path.exists():
        return
    skill_text = skill_path.read_text(encoding='utf-8')
    missing_types = [name for name in EXPECTED_DIAGRAM_TYPES if name not in skill_text]
    if missing_types:
        errors.append('knowledge figure skill missing diagram types: ' + ', '.join(missing_types))
    if FIGURE_GENERATION_MARKER not in skill_text:
        errors.append('knowledge figure skill missing semantic generation contract marker')


def validate_localized_figures(localized_paths, errors):
    for image in sorted(localized_paths):
        path = root / image
        if not path.exists():
            errors.append(f'missing generated figure: {image}')
            continue
        if path.suffix.lower() != '.svg':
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
        if '<script' in text.lower() or '<foreignobject' in text.lower():
            errors.append(f'unsafe/non-portable SVG construct in localized figure: {image}')


web_manifest, web = load_shards('websites.json')
res_manifest, resources = load_shards('resources.json')
errors = []

if (root / 'sources/Original').exists():
    errors.append('GitHub Original binary mirror must be removed: sources/Original/')
if (root / 'sources/markdown').exists():
    errors.append('persisted legacy Markdown must be removed: sources/markdown/')
if not (root / 'generated/figures/legacy').exists():
    errors.append('generated legacy figure store missing: generated/figures/legacy/')

if meta['documentCount'] != len(docs): errors.append('documentCount mismatch')
if meta['websiteCount'] != len(web): errors.append('websiteCount mismatch')
if meta['resourceCount'] != len(resources): errors.append('resourceCount mismatch')
if web_manifest['count'] != len(web): errors.append('website manifest count mismatch')
if res_manifest['count'] != len(resources): errors.append('resource manifest count mismatch')

original_by_name = {item.get('file'): item for item in originals if isinstance(item, dict)}
localized_unique = set(); source_unique = set(); display_unique = set()
for d in docs:
    original = d.get('original')
    record = original_by_name.get(original)
    if record is None:
        errors.append(f'document Original missing from Drive catalog: {original}')
    elif not record.get('driveId') or not record.get('url'):
        errors.append(f'document Original missing Drive locator: {original}')

    catalog_images = [resolve_legacy_image(x) for x in d.get('images', [])]
    source_images = [resolve_legacy_image(x) for x in d.get('sourceImages', [])]
    if d.get('imageCount') != len(catalog_images): errors.append(f'imageCount mismatch: {d.get("file")}')
    if d.get('localizedImageCount', 0) != sum(1 for x in catalog_images if x.endswith('_ja.svg')): errors.append(f'localizedImageCount mismatch: {d.get("file")}')
    if d.get('sourceImageCount', 0) != len(source_images): errors.append(f'sourceImageCount mismatch: {d.get("file")}')
    # legacy-document-metadata.json is migration metadata, not a materialization manifest.
    # Keep historical image references/counts for lineage, but do not require every old
    # Markdown-era figure to remain physically materialized after source/markdown removal.
    for image in catalog_images:
        display_unique.add(image)
        if image.endswith('_ja.svg'):
            localized_unique.add(image)
    for image in source_images:
        source_unique.add(image)

if meta.get('imageCount') != len(display_unique): errors.append('meta imageCount mismatch')
if meta.get('localizedImageCount') != len(localized_unique): errors.append('meta localizedImageCount mismatch')
if meta.get('sourceImageCount') != len(source_unique): errors.append('meta sourceImageCount mismatch')
if meta.get('imageAssetCount') != len(display_unique | source_unique): errors.append('meta imageAssetCount mismatch')

for prohibited in PROHIBITED_PORTAL_FILES:
    if (root / prohibited).exists(): errors.append(f'public Portal artifact must live in MyResourceCenter-Portal: {prohibited}')

validate_figure_skill(errors)
materialized_localized = {image for image in localized_unique if (root / image).exists()}
validate_localized_figures(materialized_localized, errors)

if errors:
    print('FAILED')
    for e in errors: print('-', e)
    sys.exit(1)

materialized_legacy = sum(1 for image in (display_unique | source_unique) if (root / image).exists())
print(f'OK: {len(resources)} resources, {len(web)} websites, {len(docs)} legacy metadata records, {materialized_legacy} materialized legacy figures; Canonical Originals resolve through Google Drive catalog')
print('\n--- Evidence workspace health audit ---')
subprocess.run([sys.executable, str(root / 'tools' / 'audit_knowledge_depth.py')], check=True)
