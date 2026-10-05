"""Rebuild assignment queues, compact index and private presentation metadata."""
from __future__ import annotations
import json
from catalog_loader import ROOT, CATALOG, load_resources, load_json
from collection_assignment import backfill,new_collection_candidates,relation_candidates,merge_candidate_queue
from knowledge_brain import build_compact
from knowledge_index import write_json


def build(root=ROOT):
    catalog=root/'catalog'
    manifest=load_json(catalog/'resources.json')
    resources=[r for shard in manifest['shards'] for r in load_json(catalog/shard)]
    identities=load_json(catalog/'document-identities.json',[])
    rules=load_json(catalog/'collection-rules.json')
    assignment_decisions=load_json(catalog/'collection-assignment-candidates.json',[])
    collections,assignments,assignment_candidates,report=backfill(resources,load_json(catalog/'collections.json'),rules,assignment_decisions)
    relations=load_json(catalog/'relations.json')
    taxonomy=load_json(catalog/'taxonomy.json')
    existing_presentation=load_json(catalog/'document-presentation.json',[])
    if not isinstance(existing_presentation,list):
        raise ValueError('document-presentation must be an array')
    domains_by_document={}
    for index,row in enumerate(existing_presentation):
        if not isinstance(row,dict) or not isinstance(row.get('documentId'),str):
            raise ValueError(f'document-presentation[{index}] requires a documentId')
        document_id=row['documentId']
        if document_id in domains_by_document:
            raise ValueError(f'duplicate document-presentation documentId: {document_id}')
        domains_by_document[document_id]=row.get('domains',[])
    terms=set(taxonomy['tags'])|{topic for c in collections for topic in c['topics']}
    new_candidates=new_collection_candidates(resources,assignments,terms,collections=collections,rules=rules)
    relation_queue=relation_candidates(resources,relations)
    assignment_candidates=merge_candidate_queue(assignment_candidates,assignment_decisions)
    new_candidates=merge_candidate_queue(new_candidates,load_json(catalog/'collection-candidates.json',[]))
    relation_queue=merge_candidate_queue(relation_queue,load_json(catalog/'relation-candidates.json',[]))
    write_json(catalog/'collections.json',collections)
    write_json(catalog/'resource-assignments.json',assignments)
    write_json(catalog/'collection-assignment-candidates.json',assignment_candidates)
    write_json(catalog/'collection-candidates.json',new_candidates)
    write_json(catalog/'relation-candidates.json',relation_queue)
    write_json(root/'generated/ai/resource-index.json',build_compact(resources,identities,collections,relations))
    presentation=[]
    for doc in identities:
        presentation.append({'resourceId':doc['resourceId'],'documentId':doc['documentId'],'driveId':doc['driveId'],
            'title':doc['displayTitle'],'sourceFormat':doc['sourceFormat'],'thumbnail':doc.get('thumbnail'),
            'engine':doc.get('engine','General'),'level':doc.get('level','unknown'),'tags':doc.get('tags',[]),
            'domains':domains_by_document.get(doc['documentId'],[]),
            'canonicalUrl':doc['canonicalUrl'],'publicationState':doc.get('publicationState','private'),
            'titleProvenance':doc['titleProvenance'],'thumbnailStatus':doc['thumbnailStatus']})
    write_json(catalog/'document-presentation.json',presentation)
    report.update(documentMappings=len(identities),collectionAssignmentCandidates=len(assignment_candidates),
                  newCollectionCandidates=len(new_candidates),relationCandidates=len(relation_queue),compactResources=len(resources))
    return report

if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
