"""Process previously acquired canonical Drive files; receipt paths stay outside Git."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
from catalog_loader import ROOT,CATALOG,load_json,load_resources
from knowledge_index import write_json
from migrate_knowledge_brain import save_resources
from document_presentation import inspect_original
from build_knowledge_brain import build


def backfill(access_manifest):
    access={r['driveId']:r for r in load_json(access_manifest)}
    identities=load_json(CATALOG/'document-identities.json')
    for identity in identities:
        receipt=access.get(identity['driveId'])
        if not receipt:continue
        if receipt['status']=='RETRIEVED':
            path=Path(receipt['workspacePath']).resolve()
            # An Original must remain external to the repository.
            if path.is_relative_to(ROOT.resolve()):raise ValueError('Original binary must stay outside repository')
            if path.stat().st_size!=receipt['bytes']:raise ValueError('Original acquisition size differs from receipt')
            result=inspect_original(path,filename=receipt['filename'],document_id=identity['documentId'],output_dir=ROOT/'assets/generated/documents',title_override=identity.get('titleOverride'))
            identity.update(result)
            identity['acquisition']='google-drive-connector-original'
        else:
            identity['sourceStatus']=receipt['status'];identity['thumbnailStatus']=receipt['status']
            identity['titleStatus']='PENDING_TITLE_EXTRACTION';identity['reason']=receipt['reason']
    by_res={d['resourceId']:d for d in identities}
    resources=load_resources()
    for resource in resources:
        if resource['id'] in by_res:resource['title']=by_res[resource['id']]['displayTitle']
    save_resources(resources);write_json(CATALOG/'document-identities.json',identities)
    report={'documentMappings':len(identities),'acquiredOriginals':sum(r['status']=='RETRIEVED' for r in access.values()),
            'sourceStatus':dict(Counter(d['sourceStatus'] for d in identities)),
            'titleStatus':dict(Counter(d['titleStatus'] for d in identities)),
            'thumbnailStatus':dict(Counter(d['thumbnailStatus'] for d in identities)),
            'scope':'native first page/slide only; no new whole-source summaries or language-routing completion',
            'pending':[{'resourceId':d['resourceId'],'documentId':d['documentId'],'sourceStatus':d['sourceStatus'],
                        'titleStatus':d['titleStatus'],'thumbnailStatus':d['thumbnailStatus'],'reason':d.get('reason')} for d in identities if d['thumbnailStatus']!='RENDERED' or d['titleStatus'] not in {'EXTRACTED','OVERRIDE'}]}
    write_json(ROOT/'reports/document-presentation-backfill.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='pending'},ensure_ascii=False))
    print(json.dumps(build(),ensure_ascii=False))
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--access-manifest',type=Path,required=True)
    backfill(parser.parse_args().access_manifest)
