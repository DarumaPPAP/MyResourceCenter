"""Compact retrieval projection, separate from Human presentation and canonical facts."""
from __future__ import annotations
from urllib.parse import urlparse
from resource_identity import drive_id

ROW_FIELDS={'resourceId','kind','title','category','topics','tags','derivedSummary','collections','relations','sourcePointer'}
POINTER_FIELDS={'website':{'canonicalUrl'},'repository':{'canonicalUrl'},'document':{'documentId','driveId','canonicalUrl','sourceStatus'}}
SUMMARY_FIELDS={'text','classification','basis'}

def safe_summary(resource):
    summary=resource.get('derivedSummary')
    # Canonical repository summaries are manually source-confirmed metadata;
    # only an explicitly Reviewed row may expose one as a grounded retrieval aid.
    if summary is None and resource.get('kind')=='repository' and resource.get('reviewState')=='Reviewed':
        text=resource.get('summary')
        if isinstance(text,str) and text.strip():
            summary={'text':text,'classification':'source-grounded-derived',
                     'basis':[resource.get('canonicalUrl') or resource.get('url')]}
    if not isinstance(summary,dict) or summary.get('classification')!='source-grounded-derived': return None
    if not isinstance(summary.get('text'),str) or not summary['text'].strip() or not summary.get('basis'): return None
    basis=summary.get('basis')
    canonical=resource.get('canonicalUrl') or resource.get('url')
    allowed={canonical,resource.get('documentId')} - {None}
    if not isinstance(basis,list) or not all(isinstance(value,str) and value in allowed for value in basis): return None
    return {k:summary[k] for k in sorted(SUMMARY_FIELDS) if k in summary}

def build_compact(resources, identities, collections, relations):
    documents={d['resourceId']:d for d in identities}
    output=[]
    for resource in sorted(resources,key=lambda x:x['id']):
        rid=resource['id']; kind=resource['kind']; doc=documents.get(rid)
        if kind=='document':
            if not doc: raise ValueError(f'{rid}: missing DOC/Drive pointer')
            pointer={key:doc[key] for key in ('documentId','driveId','canonicalUrl','sourceStatus')}
        elif kind in {'website','repository'}:
            pointer={'canonicalUrl':resource.get('canonicalUrl') or resource['url']}
        else: raise ValueError(f'{rid}: kind must be website/document/repository')
        topics=list(resource.get('topics') or [])
        if not topics: topics=[x.strip() for x in str(resource.get('topic') or '').split('/') if x.strip()]
        output.append({'resourceId':rid,'kind':kind,'title':doc['displayTitle'] if doc else resource['title'],
                       'category':resource.get('category') if kind=='website' else None,
                       'topics':topics,'tags':list(resource.get('tags') or []),'derivedSummary':safe_summary(resource),
                       'collections':sorted(c['id'] for c in collections if any(m['id']==rid for m in c['resources'])),
                       'relations':[dict(e) for e in relations if rid in (e['from'],e['to'])], 'sourcePointer':pointer})
    return {'schemaVersion':'1.0.0','classification':'retrieval-projection-not-factual-source',
            'retrievalContract':{'topResources':'3-5','graphHops':1,'finalGrounding':'Evidence or Canonical Original',
                                 'rankingFields':['title','category','topics','tags','collections','derivedSummary','relations']},
            'count':len(output),'resources':output}

def validate_compact(index,resources,identities,collections,relations):
    errors=[]
    expected_ids={r['id'] for r in resources}; doc_by_id={d['resourceId']:d for d in identities}; cols={c['id'] for c in collections}
    rows=index.get('resources',[])
    if index.get('count')!=len(rows) or {r.get('resourceId') for r in rows}!=expected_ids or len(rows)!=len(expected_ids): errors.append('Compact resource coverage/uniqueness mismatch')
    if index.get('classification')!='retrieval-projection-not-factual-source': errors.append('Compact classification required')
    for row in rows:
        rid=row.get('resourceId');kind=row.get('kind')
        if set(row)!=ROW_FIELDS: errors.append(f'{rid}: unexpected/missing compact fields')
        if kind not in POINTER_FIELDS: errors.append(f'{rid}: invalid kind');continue
        if kind=='website' and (not isinstance(row.get('category'),str) or row.get('category') not in {'Tech','Idea'}): errors.append(f'{rid}: Website compact category must be Tech or Idea')
        if kind in {'document','repository'} and row.get('category') is not None: errors.append(f'{rid}: Document compact category must be null')
        pointer=row.get('sourcePointer',{})
        if set(pointer)!=POINTER_FIELDS[kind]: errors.append(f'{rid}: unexpected/missing source pointer fields')
        parsed=urlparse(str(pointer.get('canonicalUrl','')))
        if parsed.scheme not in {'https','http'} or not parsed.hostname: errors.append(f'{rid}: invalid canonical URL')
        if kind=='document':
            doc=doc_by_id.get(rid,{})
            if any(pointer.get(k)!=doc.get(k) for k in POINTER_FIELDS[kind]): errors.append(f'{rid}: direct Original pointer mismatch')
            if drive_id(pointer.get('canonicalUrl'))!=pointer.get('driveId'): errors.append(f'{rid}: Drive pointer invalid')
        if not set(row.get('collections',[]))<=cols: errors.append(f'{rid}: dangling collection')
        if sorted(row.get('collections',[]))!=sorted(c['id'] for c in collections if any(m['id']==rid for m in c['resources'])): errors.append(f'{rid}: collection projection mismatch')
        if row.get('relations')!=[e for e in relations if rid in (e['from'],e['to'])]: errors.append(f'{rid}: relation projection mismatch')
        summary=row.get('derivedSummary')
        if summary is not None:
            if not isinstance(summary,dict) or set(summary)!=SUMMARY_FIELDS or summary.get('classification')!='source-grounded-derived' or not isinstance(summary.get('text'),str) or not summary.get('basis') or not all(isinstance(value,str) for value in summary.get('basis',[])):
                errors.append(f'{rid}: invalid source-grounded-derived summary')
    try:
        if index!=build_compact(resources,identities,collections,relations): errors.append('Compact deterministic rebuild differs')
    except (ValueError,KeyError) as e: errors.append(str(e))
    return errors
