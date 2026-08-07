from pathlib import Path
import json,re,sys
root=Path(__file__).resolve().parents[1]
meta=json.loads((root/'catalog/meta.json').read_text(encoding='utf-8'))
docs=json.loads((root/'catalog/documents.json').read_text(encoding='utf-8'))
web=json.loads((root/'catalog/websites.json').read_text(encoding='utf-8'))
errors=[]
if meta['documentCount'] != len(docs): errors.append('documentCount mismatch')
if meta['websiteCount'] != len(web): errors.append('websiteCount mismatch')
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
print(f'OK: {len(web)} websites, {len(docs)} documents, {meta["imageCount"]} images')
