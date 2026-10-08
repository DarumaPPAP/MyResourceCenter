"""Lossless RES/DOC/Drive identity migration; never reads or changes Originals."""
from __future__ import annotations
import copy
import re
from pathlib import Path
from urllib.parse import urlparse
from knowledge_index import stable_document_id, stable_id

DRIVE_ID_RE = re.compile(r'/d/([A-Za-z0-9_-]+)(?:/|$)')

def safe_http_url(url) -> bool:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url) or re.search(r'[\x00-\x20\x7f\\]', url):
        return False
    try:
        parsed = urlparse(url)
        return (parsed.scheme in {'http', 'https'} and bool(parsed.hostname)
                and parsed.username is None and parsed.password is None
                and (parsed.port is None or 0 < parsed.port <= 65535))
    except ValueError:
        return False

def unsafe_url_values(value):
    if isinstance(value, dict):
        return [x for child in value.values() for x in unsafe_url_values(child)]
    if isinstance(value, list):
        return [x for child in value for x in unsafe_url_values(child)]
    if isinstance(value, str) and value.lower().startswith(('http:', 'https:')) and not safe_http_url(value):
        return [value]
    return []

def drive_id(url: str) -> str | None:
    if not safe_http_url(url): return None
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in {'drive.google.com', 'docs.google.com'}:
        return None
    match = DRIVE_ID_RE.search(parsed.path)
    return match.group(1) if match else None

def migrate_identity(resources, originals, legacy, evidence_states, existing=None):
    resources = copy.deepcopy(resources)
    known = {r['id']: r for r in resources}
    if len(known) != len(resources):
        raise ValueError('duplicate RES identity')
    by_drive = {}
    for r in resources:
        if r.get('kind') == 'document':
            key = drive_id(r.get('canonicalUrl') or r.get('url'))
            if not key: raise ValueError(f"invalid Document URL: {r['id']}")
            if key in by_drive: raise ValueError(f'duplicate Resource Drive identity: {key}')
            by_drive[key] = r
    original_by_drive = {}
    filename_counts = {}
    for o in originals:
        key = o.get('driveId')
        if not key or key in original_by_drive: raise ValueError('missing/duplicate Original Drive identity')
        if drive_id(o.get('url')) != key: raise ValueError('Original Drive URL mismatch')
        original_by_drive[key] = o
        filename_counts[o.get('file')] = filename_counts.get(o.get('file'), 0) + 1
    evidence_by_drive = {}
    historical_res = {}
    for state in evidence_states:
        key = state.get('source', {}).get('driveFileId')
        if not key: continue
        doc_id = state.get('documentId')
        if key in evidence_by_drive and evidence_by_drive[key] != doc_id:
            raise ValueError(f'conflicting Evidence DOC identities: {key}')
        evidence_by_drive[key] = doc_id
        historic_id = state.get("catalog", {}).get("resourceId")
        if isinstance(historic_id, str) and historic_id.startswith("RES-"):
            historical_res[key] = historic_id
    old = {d['driveId']: d for d in (existing or [])}
    if len(old) != len(existing or []): raise ValueError('duplicate persisted Drive identity')
    legacy_by_name = {d.get('original'): d for d in legacy}
    identities = []
    new_count = 0
    for key in sorted(set(by_drive) | set(original_by_drive)):
        original = original_by_drive.get(key)
        filename = original.get('file') if original else None
        # Filename-only association is safe only when it identifies one binary.
        legacy_row = legacy_by_name.get(filename, {}) if filename_counts.get(filename) == 1 else {}
        resource = by_drive.get(key)
        if resource is None:
            resource = {'id': historical_res.get(key) or stable_id('RES-DOC', key, length=12), 'kind':'document',
                        'title': Path(filename).stem, 'url':original['url'],
                        'reviewState':'Triaged', 'useState':'Reference', 'tags':[]}
            if resource['id'] in known: raise ValueError('generated RES identity collision')
            resources.append(resource); known[resource['id']] = resource; new_count += 1
        resource['kind'] = 'document'
        resource['canonicalUrl'] = resource.get('canonicalUrl') or resource['url']
        for field in ('tags', 'engine', 'level'):
            value = legacy_row.get(field)
            if value:
                resource[field] = list(dict.fromkeys(resource.get(field, []) + value)) if field == 'tags' else resource.get(field) or value
        if not resource.get('topics'):
            resource['topics'] = [x.strip() for x in str(resource.get('topic') or '').split('/') if x.strip()]
        document_id = evidence_by_drive.get(key) or (stable_document_id(legacy_row) if legacy_row else stable_id('DOC', 'drive', key, length=12))
        previous = old.get(key)
        if previous and previous['resourceId'] != resource['id']:
            raise ValueError('persisted RES mapping cannot be reassigned')
        if previous: document_id = previous['documentId']
        source_format = Path(filename).suffix.lstrip('.').upper() if filename else ('GOOGLE_DOC' if '/document/' in resource['url'] else 'GOOGLE_SLIDES' if '/presentation/' in resource['url'] else 'UNKNOWN')
        identity = {'resourceId':resource['id'], 'documentId':document_id, 'driveId':key,
                    'canonicalUrl':resource['canonicalUrl'], 'filename':filename, 'sourceFormat':source_format,
                    'sourceStatus':'PENDING_ORIGINAL_RETRIEVAL' if original else 'PENDING_SOURCE_VERIFICATION',
                    'extractedTitle':None, 'titleOverride':None,
                    'displayTitle':Path(filename).stem if filename else resource['title'],
                    'titleProvenance':'filename-fallback' if filename else 'legacy-input',
                    'titleStatus':'PENDING_TITLE_EXTRACTION', 'thumbnail':None,
                    'thumbnailStatus':'PENDING_ORIGINAL_RETRIEVAL',
                    'engine':resource.get('engine', 'General'), 'level':resource.get('level','unknown'),
                    'tags':list(resource.get('tags') or [])}
        if previous:
            identity.update(previous)
            for field in ('canonicalUrl','engine','level','tags'): identity[field] = resource.get(field, identity[field])
        # Document domains are canonical presentation metadata, not identity metadata.
        identity.pop('domains', None)
        identities.append(identity)
        resource['documentId'] = document_id
        resource['title'] = identity['displayTitle']
    errors = validate_identity(resources, identities)
    if errors: raise ValueError('; '.join(errors))
    return resources, identities, {'newResources':new_count,'documentMappings':len(identities),
                                 'sourceVerificationPending':sum(d['sourceStatus']=='PENDING_SOURCE_VERIFICATION' for d in identities)}

def validate_identity(resources, identities):
    errors = []
    by_id = {r.get('id'):r for r in resources}
    if len(by_id) != len(resources) or any(not isinstance(x,str) or not x.startswith('RES-') for x in by_id): errors.append('RES identity must be unique RES-*')
    invalid_kinds = sorted({str(r.get('kind')) for r in resources if r.get('kind') not in {'website', 'document', 'repository'}})
    if invalid_kinds: errors.append(f"unsupported Resource kind(s): {', '.join(invalid_kinds)}")
    for field in ('resourceId','documentId','driveId'):
        values = [d.get(field) for d in identities]
        if None in values or len(set(values)) != len(values): errors.append(f'{field} must be unique and present')
    mapped = set()
    for d in identities:
        res = by_id.get(d.get('resourceId'))
        if not res or res.get('kind') != 'document': errors.append(f"invalid Document RES mapping: {d.get('resourceId')}")
        elif res.get('documentId') != d.get('documentId'): errors.append('RES/DOC mismatch')
        mapped.add(d.get('resourceId'))
        if not str(d.get('documentId', '')).startswith('DOC-'): errors.append('invalid DOC identity')
        if drive_id(d.get('canonicalUrl')) != d.get('driveId'): errors.append('Drive pointer mismatch')
        if not isinstance(d.get('displayTitle'),str) or not d['displayTitle'].strip(): errors.append('displayTitle required')
        if not d.get('titleProvenance') or not d.get('sourceStatus') or not d.get('thumbnailStatus'): errors.append('provenance and pending state required')
        if 'domains' in d: errors.append(f"{d.get('documentId')}: domains belong in document-presentation, not document-identities")
    if {r['id'] for r in resources if r.get('kind')=='document'} != mapped: errors.append('every Document RES requires one DOC/Drive mapping')
    return errors
