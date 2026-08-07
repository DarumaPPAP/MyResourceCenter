from pathlib import Path
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
cat = root / 'catalog'
meta = json.loads((cat / 'meta.json').read_text(encoding='utf-8'))
docs = json.loads((cat / 'documents.json').read_text(encoding='utf-8'))

IMAGE_RE = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')


def load_shards(manifest_name):
    manifest = json.loads((cat / manifest_name).read_text(encoding='utf-8'))
    rows = []
    for shard in manifest['shards']:
        rows.extend(json.loads((cat / shard).read_text(encoding='utf-8')))
    return manifest, rows


def repo_image_path(markdown_path, ref):
    target = (markdown_path.parent / ref).resolve()
    return target.relative_to(root.resolve()).as_posix()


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
    markdown_images = [repo_image_path(p, ref) for ref in IMAGE_RE.findall(txt)]
    catalog_images = d.get('images', [])
    source_images = d.get('sourceImages', [])

    if d.get('imageCount') != len(catalog_images):
        errors.append(f'imageCount mismatch: {d["file"]}')
    if d.get('localizedImageCount', 0) != sum(1 for x in catalog_images if x.endswith('_ja.svg')):
        errors.append(f'localizedImageCount mismatch: {d["file"]}')
    if d.get('sourceImageCount', 0) != len(source_images):
        errors.append(f'sourceImageCount mismatch: {d["file"]}')
    if markdown_images != catalog_images:
        errors.append(f'Markdown/catalog image list mismatch: {d["file"]}')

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

for required in ['index.html', 'websites.html', 'documents.html']:
    if not (root / required).exists():
        errors.append(f'missing {required}')

if errors:
    print('FAILED')
    for e in errors:
        print('-', e)
    sys.exit(1)

print(
    f'OK: {len(resources)} resources, {len(web)} websites, {len(docs)} documents, '
    f'{len(display_unique)} displayed figures, {len(localized_unique)} localized SVGs, '
    f'{len(source_unique)} source figures, {len(display_unique | source_unique)} image assets'
)
