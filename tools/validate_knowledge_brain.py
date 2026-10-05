"""Validate identity, registration evaluation, review queues and private AI projection."""
from __future__ import annotations
import re
from pathlib import Path
from catalog_loader import ROOT,CATALOG,load_resources,load_json,load_originals
from resource_identity import validate_identity
from document_presentation import resolve_title
from collection_assignment import backfill,new_collection_candidates,relation_candidates as generate_relation_candidates,merge_candidate_queue,ROLES
from knowledge_brain import validate_compact
from thumbnail_artifact import stable_thumbnail_path,validate_thumbnail_asset,no_symlink_path
from document_domains import validate_document_domains

SOURCE_STATES={'PENDING_ORIGINAL_RETRIEVAL','PENDING_SOURCE_VERIFICATION','SOURCE_READABLE','SOURCE_UNVERIFIED','BLOCKED_ORIGINAL_UNREADABLE','BLOCKED_TRANSPORT_SIZE_LIMIT'}
THUMB_STATES=SOURCE_STATES|{'RENDERED','PENDING_RENDERER','FAILED'}
TITLE_STATES={'PENDING_TITLE_EXTRACTION','EXTRACTED','OVERRIDE','FILENAME_FALLBACK'}


def validate_data(*,resources,identities,collections,relations,rules,assignments,assignment_candidates,collection_candidates,relation_candidates,compact,asset_root=None,presentations=None,domain_registry=None):
    errors=validate_identity(resources,identities)
    resource_ids={r['id'] for r in resources};collection_ids={c['id'] for c in collections}
    for d in identities:
        label=d['documentId']
        if d.get('sourceStatus') not in SOURCE_STATES:errors.append(f'{label}: invalid Original status')
        if d.get('thumbnailStatus') not in THUMB_STATES:errors.append(f'{label}: invalid thumbnail status')
        if d.get('titleStatus') not in TITLE_STATES:errors.append(f'{label}: invalid title status')
        if d.get('filename'):
            expected=resolve_title(d['filename'],d.get('extractedTitle'),d.get('titleOverride'))
            if expected['titleProvenance']=='native-heading':
                expected['titleProvenance']='first-page-native-heading' if d.get('sourceFormat')=='PDF' else 'first-slide-native-heading'
            if any(d.get(k)!=expected[k] for k in expected):errors.append(f'{label}: title priority/provenance mismatch')
        elif d.get('titleProvenance')!='legacy-input' or d.get('sourceStatus')!='PENDING_SOURCE_VERIFICATION':errors.append(f'{label}: unknown filename may only remain legacy pending')
        if d.get('sourceStatus')=='SOURCE_READABLE':
            if not re.fullmatch(r'[a-f0-9]{64}',str(d.get('sourceSha256',''))) or d.get('firstUnit')!=1:errors.append(f'{label}: acquired Original hash/first-unit provenance required')
        thumbnail=d.get('thumbnail')
        if thumbnail:
            if d.get('thumbnailStatus')!='RENDERED' or not stable_thumbnail_path(thumbnail,label):errors.append(f'{label}: invalid stable thumbnail/provenance')
            if asset_root is not None:
                p=asset_root/thumbnail
                if not no_symlink_path(p,asset_root) or not validate_thumbnail_asset(p):errors.append(f'{label}: missing/invalid thumbnail artifact')
        elif d.get('thumbnailStatus')=='RENDERED':errors.append(f'{label}: rendered thumbnail cannot be absent')
    ids=[a.get('resourceId') for a in assignments]
    if len(ids)!=len(set(ids)) or set(ids)!=resource_ids:errors.append('every Resource requires one Collection evaluation')
    try:
        _,expected_assignments,expected_candidates,_=backfill(resources,collections,rules,assignment_candidates)
        if assignments!=expected_assignments:errors.append('Collection evaluation deterministic rebuild mismatch')
        if assignment_candidates!=merge_candidate_queue(expected_candidates,assignment_candidates):errors.append('assignment review queue rebuild mismatch')
    except ValueError as exc:errors.append(str(exc))
    for c in collections:
        if not str(c.get('id','')).startswith('COL-'):errors.append('invalid COL identity')
        for member in c.get('resources',[]):
            if member.get('id') not in resource_ids or not str(member.get('id','')).startswith('RES-') or member.get('role') not in ROLES:errors.append('Collection member/role invalid')
    for queue in (assignment_candidates,collection_candidates,relation_candidates):
        ids=[q.get('id') for q in queue]
        if None in ids or len(ids)!=len(set(ids)):errors.append('candidate IDs must be unique')
        for item in queue:
            if item.get('status') not in {'pending-review','approved','rejected'} or not item.get('reason'):errors.append('candidate status/reason required')
    for c in assignment_candidates:
        if c.get('resourceId') not in resource_ids or c.get('collectionId') not in collection_ids or c.get('confidence')!='Medium':errors.append('invalid assignment candidate')
    for c in collection_candidates:
        members=c.get('members',[])
        if len(members)<3 or len(members)!=len(set(members)) or not set(members)<=resource_ids or not c.get('sharedTopics'):errors.append('invalid Collection cluster candidate')
        if any(m.get('id') not in members or m.get('role') not in ROLES for m in c.get('suggestedReadingPath',[])):errors.append('invalid suggested reading path')
        if c.get('status')=='pending-review':
            # Rebuild only from actual resource metadata. Closed legacy records
            # remain review history and are not retroactively promoted/rejected.
            expected=next((item for item in new_collection_candidates(resources,assignments,c.get('sharedTopics',[]),collections=collections,rules=rules) if item['id']==c.get('id')),None)
            if expected is None or any(c.get(field)!=value for field,value in expected.items()):
                errors.append('Collection candidate requires diverse evidenced roles and explainable progression')
    for c in relation_candidates:
        if c.get('from') not in resource_ids or c.get('to') not in resource_ids or c.get('from')==c.get('to') or c.get('relation')!='related' or not c.get('evidence'):errors.append('invalid Relation candidate')
    if relation_candidates!=merge_candidate_queue(generate_relation_candidates(resources,relations),relation_candidates):errors.append('Relation candidates deterministic rebuild mismatch')
    errors+=validate_compact(compact,resources,identities,collections,relations)
    if presentations is not None:
        errors.extend(validate_document_domains(presentations,domain_registry))
    return errors


def validate():
    resources=load_resources();identities=load_json(CATALOG/'document-identities.json')
    presentation=load_json(CATALOG/'document-presentation.json')
    taxonomy=load_json(CATALOG/'taxonomy.json')
    domain_registry=set(taxonomy.get('domains',{})) if isinstance(taxonomy.get('domains',{}),dict) else set()
    errors=validate_data(resources=resources,identities=identities,collections=load_json(CATALOG/'collections.json'),relations=load_json(CATALOG/'relations.json'),rules=load_json(CATALOG/'collection-rules.json'),assignments=load_json(CATALOG/'resource-assignments.json'),assignment_candidates=load_json(CATALOG/'collection-assignment-candidates.json'),collection_candidates=load_json(CATALOG/'collection-candidates.json'),relation_candidates=load_json(CATALOG/'relation-candidates.json'),compact=load_json(ROOT/'generated/ai/resource-index.json'),asset_root=ROOT,presentations=presentation,domain_registry=domain_registry)
    original_ids={o['driveId'] for o in load_originals()}
    if not original_ids<={d['driveId'] for d in identities}:errors.append('registered Original missing from RES/DOC mapping')
    taxonomy=load_json(CATALOG/'taxonomy.json');collections=load_json(CATALOG/'collections.json')
    terms=set(taxonomy['tags'])|{t for c in collections for t in c['topics']}
    expected=new_collection_candidates(resources,load_json(CATALOG/'resource-assignments.json'),terms,collections=collections,rules=load_json(CATALOG/'collection-rules.json'))
    if load_json(CATALOG/'collection-candidates.json')!=merge_candidate_queue(expected,load_json(CATALOG/'collection-candidates.json')):errors.append('new Collection candidates deterministic rebuild mismatch')
    if {d.get('resourceId') for d in presentation}!={d['resourceId'] for d in identities} or len(presentation)!=len(identities):errors.append('Document presentation coverage mismatch')
    byid={d['resourceId']:d for d in identities}
    for d in presentation:
        identity=byid.get(d.get('resourceId'),{})
        for field,source_field in [('documentId','documentId'),('driveId','driveId'),('title','displayTitle'),('canonicalUrl','canonicalUrl'),('thumbnail','thumbnail')]:
            expected=identity.get(source_field)
            if d.get(field)!=expected:errors.append('Document presentation identity/title/Original mismatch')
    return errors

if __name__=='__main__':
    errors=validate()
    if errors:
        print('FAILED: Knowledge Brain')
        for error in errors:print('-',error)
        raise SystemExit(1)
    print('OK: RES/DOC/Drive, Collection evaluation/queues, AI compact and document presentation integrity')
