"""Explicit, idempotent migration of reviewed implementation-reference candidates."""
from pathlib import Path
from catalog_loader import ROOT, load_json
from knowledge_index import write_json
from register_knowledge_resource import transaction, rows
from repository_resource import REQUIRED, OPTIONAL, canonical_repository_url, repository_key
from build_knowledge_brain import build
from website_facets import rebuild_candidates

# Selected for implementation value (CAS HLSL integration / FSR2 temporal upscaling),
# not merely because their host is GitHub. No hostname-wide conversion.
CANDIDATES = {
    'https://github.com/gpuopen-effects/fidelityfx-cas',
    'https://github.com/gpuopen-effects/fidelityfx-fsr2',
}

def migrate(root=ROOT):
    root=Path(root);selected=[]
    for row in rows(root,'resources.json'):
        try: key=repository_key(row.get('canonicalUrl') or row.get('url'))
        except ValueError: continue
        if row.get('kind')=='website' and key in CANDIDATES: selected.append(row['id'])
    if not selected: return []
    with transaction(root) as staged:
        catalog=staged/'catalog'
        manifest=load_json(catalog/'resources.json')
        for shard in manifest['shards']:
            values=load_json(catalog/shard)
            for index,row in enumerate(values):
                if row['id'] not in selected: continue
                canonical=canonical_repository_url(row.get('canonicalUrl') or row['url'])
                values[index]={key:value for key,value in row.items() if key in REQUIRED+OPTIONAL}
                values[index].update(kind='repository',url=canonical,canonicalUrl=canonical)
            # Preserve unaffected shard formatting.
            if any(row['id'] in selected for row in values): write_json(catalog/shard,values)
        website_manifest=load_json(catalog/'websites.json')
        for shard in website_manifest['shards']:
            old=load_json(catalog/shard);values=[row for row in old if row['id'] not in selected]
            if old!=values: write_json(catalog/shard,values)
        website_manifest['count']=len(rows(staged,'websites.json'));write_json(catalog/'websites.json',website_manifest)
        meta=load_json(catalog/'meta.json');meta['websiteCount']=website_manifest['count']
        meta['repositoryCount']=sum(row.get('kind')=='repository' for row in rows(staged,'resources.json'))
        write_json(catalog/'meta.json',meta)
        rebuild_candidates(staged);build(staged)
    # The old resource-specific preview has no Website reference after commit.
    # Shared host icons are intentionally retained.
    for rid in selected:
        asset=root/'assets/generated/link-previews'/f'{rid}.webp'
        if asset.is_file() and not asset.is_symlink(): asset.unlink()
    return selected

if __name__=='__main__': print(migrate())
