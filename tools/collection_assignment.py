"""Precision-first metadata evaluation. Review queues never mutate canonical relations."""
from __future__ import annotations
import copy
import re
import unicodedata
from itertools import combinations
from knowledge_index import stable_id

ROLES=('foundation','overview','implementation','production-case','optimization','failure-case','research','advanced')
GENERIC={'unity','unreal','shader','optimization','graphics','gamedevelopment','programming','ai','tools','architecture','quality','geometry','lighting','transparency','modeling'}

def normalize(value):
    return re.sub(r'[^\w]+','',unicodedata.normalize('NFKC',str(value)).casefold())

def tokens(resource):
    values=list(resource.get('tags') or [])+list(resource.get('topics') or [])
    if resource.get('topic'): values+=str(resource['topic']).split('/')
    return {normalize(p.strip()) for value in values for p in str(value).split('/') if p.strip()}

def phrase_match(title, phrase):
    # Respect boundaries for short abbreviations (AI, OIT, ECS); no substring matches.
    if len(phrase)<=4 and phrase.isascii():
        return bool(re.search(r'(?<![A-Za-z0-9])'+re.escape(phrase)+r'(?![A-Za-z0-9])',title,re.I))
    return normalize(phrase) in normalize(title)

def evaluate(resource, collections, rules):
    metadata=tokens(resource); title=str(resource.get('title') or '')
    high=[]; medium=[]
    for collection in collections:
        rule=rules.get(collection['id'],{})
        anchors=rule.get('anchors',[])
        support=rule.get('support',collection.get('topics',[]))
        anchor_hits=[term for term in anchors if normalize(term) in metadata]
        support_hits=[term for term in support if normalize(term) in metadata]
        title_hits=[term for term in anchors if phrase_match(title,term)]
        evidence={'metadataAnchors':anchor_hits,'metadataSupport':support_hits,'titleAnchors':title_hits}
        # A specific canonical metadata anchor is indispensable. A second distinct
        # metadata concept or corroborating title is required; aliases count once.
        concepts={normalize(x) for x in anchor_hits+support_hits}
        strong=bool(anchor_hits) and (len(concepts)>=2 or bool(title_hits))
        if strong:
            role='implementation' if re.search(r'実装|implementation|implementing|algorithm',title,re.I) else 'overview'
            high.append({'collectionId':collection['id'],'role':role,'confidence':'High',
                         'reason':'specific topic plus independent metadata/title corroboration','evidence':evidence})
        elif anchor_hits or support_hits or title_hits:
            medium.append({'collectionId':collection['id'],'confidence':'Medium',
                           'reason':'insufficient independent canonical topic corroboration','evidence':evidence})
    state='assigned' if high else 'candidate' if medium else 'unassigned'
    return {'resourceId':resource['id'],'collectionAssignment':state,
            'reason':'high-confidence or reviewed membership' if high else 'review metadata candidates' if medium else 'no specific existing collection match',
            'assignments':high,'candidates':medium,'evaluationVersion':'1.0.0'}

def backfill(resources, collections, rules, assignment_decisions=()):
    # Closed human rejections apply to the RES/COL pair, even if metadata or
    # title changes later turn the automated score from Medium into High.
    rejected={(d.get('resourceId'),d.get('collectionId')) for d in assignment_decisions
              if d.get('status')=='rejected'}
    result=copy.deepcopy(collections); by_id={c['id']:c for c in result}
    resource_ids={r['id'] for r in resources}
    if len(resource_ids)!=len(resources): raise ValueError('duplicate Resource IDs')
    for c in result:
        ids=[m['id'] for m in c.get('resources',[])]
        if len(ids)!=len(set(ids)) or not set(ids)<=resource_ids: raise ValueError('duplicate/dangling collection member')
    assignments=[]; candidates=[]; additions=0
    for resource in sorted(resources,key=lambda x:x['id']):
        assignment=evaluate(resource,result,rules)
        rejected_matches=[p for p in assignment['assignments']+assignment['candidates']
                          if (resource['id'],p['collectionId']) in rejected]
        for key in ('assignments','candidates'):
            assignment[key]=[p for p in assignment[key]
                             if (resource['id'],p['collectionId']) not in rejected]
        for proposed in assignment['assignments']:
            collection=by_id[proposed['collectionId']]
            if not any(m['id']==resource['id'] for m in collection['resources']):
                collection['resources'].append({'id':resource['id'],'role':proposed['role']}); additions+=1
        # Previously reviewed roles remain the authority, even when current rules are narrower.
        memberships=[{'collectionId':c['id'],'role':m['role'],'confidence':'High',
                      'reason':'canonical reviewed membership'} for c in result for m in c['resources'] if m['id']==resource['id']]
        assignment['assignments']=memberships
        if memberships:
            assignment['collectionAssignment']='assigned'
            assignment['reason']='canonical membership retained or high-confidence assignment'
        elif assignment['candidates']:
            assignment['collectionAssignment']='candidate'
            assignment['reason']='review metadata candidates'
        else:
            assignment['collectionAssignment']='unassigned'
            assignment['reason']='all matching collections rejected by review' if rejected_matches else 'no specific existing collection match'
        assignments.append(assignment)
        for proposed in assignment['candidates']:
            if any(m['collectionId']==proposed['collectionId'] for m in memberships): continue
            candidates.append({'id':stable_id('CAN-ASSIGN',resource['id'],proposed['collectionId']),
                               'resourceId':resource['id'],**proposed,'status':'pending-review'})
    return result, assignments, candidates, {'automaticAdditions':additions,
        'assignedResources':sum(a['collectionAssignment']=='assigned' for a in assignments),
        'unassignedResources':sum(a['collectionAssignment']=='unassigned' for a in assignments),
        'candidateResources':sum(a['collectionAssignment']=='candidate' for a in assignments)}

def new_collection_candidates(resources, assignments, canonical_terms):
    assigned={a['resourceId'] for a in assignments if a['collectionAssignment']=='assigned'}
    canonical={normalize(t):t for t in canonical_terms if normalize(t) not in GENERIC}
    groups={}
    for resource in resources:
        if resource['id'] in assigned: continue
        for topic in sorted(tokens(resource)&set(canonical)):
            groups.setdefault(topic,[]).append(resource['id'])
    output=[]
    seen=set()
    for topic,members in sorted(groups.items()):
        members=sorted(set(members))
        if len(members)<3 or tuple(members) in seen: continue
        seen.add(tuple(members))
        output.append({'id':stable_id('CAN-COL',topic,*members),'suggestedTitle':canonical[topic],
                       'reason':'three or more unassigned resources share an explicit canonical topic',
                       'members':members,'sharedTopics':[canonical[topic]],
                       'suggestedReadingPath':[{'id':m,'role':'overview'} for m in members],
                       'status':'pending-review'})
    return output

def relation_candidates(resources, canonical_relations):
    existing={(min(e['from'],e['to']),max(e['from'],e['to'])) for e in canonical_relations}
    candidates=[]
    for left,right in combinations(sorted(resources,key=lambda x:x['id']),2):
        if (left['id'],right['id']) in existing: continue
        shared=sorted((tokens(left)&tokens(right))-GENERIC)
        if len(shared)<2: continue
        candidates.append({'id':stable_id('CAN-REL',left['id'],right['id'],'related'),
                           'from':left['id'],'to':right['id'],'relation':'related',
                           'reason':'two or more shared explicit metadata concepts; semantic relation requires review',
                           'evidence':[{'type':'metadata-match','topics':shared}], 'status':'pending-review'})
    return candidates

def merge_candidate_queue(generated, existing):
    """Keep human decisions and closed history when regenerating suggestions."""
    decisions={c['id']:c for c in existing}
    result=[]
    for candidate in generated:
        entry=copy.deepcopy(candidate)
        previous=decisions.get(entry['id'],{})
        if previous.get('status') in {'approved','rejected'}:
            entry['status']=previous['status']
        result.append(entry)
    generated_ids={c['id'] for c in generated}
    result.extend(copy.deepcopy(c) for c in existing if c['id'] not in generated_ids and c.get('status') in {'approved','rejected'})
    return sorted(result,key=lambda c:c['id'])
