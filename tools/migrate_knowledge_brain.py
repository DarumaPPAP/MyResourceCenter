"""Offline idempotent catalog migration. Drive input is metadata, never instructions."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from catalog_loader import ROOT, CATALOG, load_resources, load_originals, load_json
from knowledge_index import write_json
from resource_identity import migrate_identity


def save_resources(resources):
    manifest=load_json(CATALOG/'resources.json')
    by_id={r['id']:r for r in resources}; consumed=set()
    for shard in manifest['shards']:
        old=load_json(CATALOG/shard)
        rows=[by_id[r['id']] for r in old]
        consumed.update(r['id'] for r in rows)
        write_json(CATALOG/shard,rows)
    new=[r for r in resources if r['id'] not in consumed]
    if new:
        name=f"resources-{len(manifest['shards'])+1:02}.json"
        write_json(CATALOG/name,new);manifest['shards'].append(name)
    manifest['count']=len(resources);write_json(CATALOG/'resources.json',manifest)
    meta=load_json(CATALOG/'meta.json');meta['resourceCount']=len(resources);write_json(CATALOG/'meta.json',meta)

def migrate(inventory=None):
    originals=load_originals()
    verified={r['driveId']:r for r in (inventory or [])}
    for original in originals:
        metadata=verified.get(original['driveId'])
        if metadata:
            original.update(file=metadata['filename'],kind=metadata['format'].lower(),sizeBytes=metadata.get('sizeBytes'))
    states=[load_json(p) for p in sorted((ROOT/'sources/evidence').glob('DOC-*/state.json'))]
    existing=load_json(CATALOG/'document-identities.json',[])
    resources,identities,report=migrate_identity(load_resources(),originals,load_json(CATALOG/'legacy-document-metadata.json',[]),states,existing=existing)
    # All legacy resources and the 100 registered Originals already have an
    # approved public metadata route. This does not approve future intake.
    for resource in resources: resource.setdefault('visibility','public-metadata')
    for identity in identities: identity.setdefault('publicationState','public-metadata-approved')
    state_by_doc={s['documentId']:s for s in states}
    identity_by_res={d['resourceId']:d for d in identities}
    for resource in resources:
        if resource.get('derivedSummary'): continue
        if resource['kind']=='website' and resource.get('reviewState')=='Reviewed' and resource.get('sourceNote') and (ROOT/resource['sourceNote']).is_file() and resource.get('summary'):
            note=(ROOT/resource['sourceNote']).read_text()
            canonical=resource.get('canonicalUrl') or resource['url']
            if canonical in note and '## Source FactとInference' in note:
                resource['derivedSummary']={'text':resource['summary'],'classification':'source-grounded-derived','basis':[canonical]}
        elif resource['kind']=='document':
            identity=identity_by_res[resource['id']];state=state_by_doc.get(identity['documentId'],{})
            synthesis=load_json(ROOT/'sources/evidence'/identity['documentId']/'synthesis.json',{})
            if state.get('gates',{}).get('SRC')=='CLOSED' and state.get('source',{}).get('driveFileId')==identity['driveId'] and synthesis.get('summary'):
                resource['derivedSummary']={'text':synthesis['summary'],'classification':'source-grounded-derived','basis':[identity['documentId'],identity['canonicalUrl']]}
    save_resources(resources);write_json(CATALOG/'document-identities.json',identities)
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--inventory',type=Path,help='read-only connector metadata JSON outside repository')
    args=parser.parse_args();report=migrate(load_json(args.inventory) if args.inventory else None)
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
