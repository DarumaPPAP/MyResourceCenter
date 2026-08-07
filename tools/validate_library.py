from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[1]
cat=root/'catalog'
meta=json.loads((cat/'meta.json').read_text(encoding='utf-8'))
docs=json.loads((cat/'documents.json').read_text(encoding='utf-8'))

def load_shards(manifest_name):
    manifest=json.loads((cat/manifest_name).read_text(encoding='utf-8'))
    rows=[]
    for shard in manifest['shards']:
        rows.extend(json.loads((cat/shard).read_text(encoding='utf-8')))
    return manifest,rows

web_manifest,web=load_shards('websites.json')
res_manifest,resources=load_shards('resources.json')
errors=[]
if meta['documentCount'] != len(docs): errors.append('documentCount mismatch')
if meta['websiteCount'] != len(web): errors.append('websiteCount mismatch')
if meta['resourceCount'] != len(resources): errors.append('resourceCount mismatch')
if web_manifest['count'] != len(web): errors.append('website manifest count mismatch')
if res_manifest['count'] != len(resources): errors.append('resource manifest count mismatch')
for d in docs:
    p=root/d['path']
    if not p.exists(): errors.append(f'missing document: {p}')
    else:
        txt=p.read_text(encoding='utf-8')
        for ref in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',txt):
            target=(p.parent/ref).resolve()
            if not target.exists(): errors.append(f'broken image: {d["file"]}: {ref}')
for required in ['index.html','websites.html','documents.html']:
    if not (root/required).exists(): errors.append(f'missing {required}')
if errors:
    print('FAILED')
    for e in errors: print('-',e)
    sys.exit(1)
print(f'OK: {len(resources)} resources, {len(web)} websites, {len(docs)} documents, {meta["imageCount"]} images')
