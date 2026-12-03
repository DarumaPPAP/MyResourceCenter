"""Fast, best-effort Website batch registration.

One bounded page fetch per URL (plus at most one transient retry), skip invalid
or unreadable sources, commit valid entries in one existing Catalog transaction.
No original page HTML is persisted. Site images may be filled in later.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
from pathlib import Path

from catalog_loader import ROOT, load_json
from knowledge_index import stable_id, write_json
from register_knowledge_resource import (
    _validate_metadata, _validate_website_metadata, append_row, rows, transaction,
)
from resource_identity import safe_http_url
from repository_resource import reject_repository_duplicate
from website_metadata import UNKNOWN_AUTHOR, acquire_website_metadata
from website_facets import normalize_author, rebuild_candidates, website_host
from site_icon import acquire_site_icon
from build_knowledge_brain import build


RETRYABLE_SOURCES = {'PENDING_SOURCE_UNAVAILABLE', 'HTTP_408', 'HTTP_429',
                     'HTTP_500', 'HTTP_502', 'HTTP_503', 'HTTP_504'}


def _entry_metadata(entry):
    source = entry.get('metadata')
    if source is None:
        source = {key: value for key, value in entry.items() if key not in {'url', 'html'}}
    if not isinstance(source, dict):
        raise ValueError('metadata must be an object')
    return dict(source)


def _prepare(entry, root, *, acquire=acquire_website_metadata):
    url = entry.get('url') if isinstance(entry, dict) else None
    if not isinstance(url, str) or not safe_http_url(url):
        return {'url': str(url), 'status': 'SKIPPED_INVALID_URL'}
    try:
        metadata = _entry_metadata(entry)
        _validate_metadata(root, metadata)
        if metadata.get('category') not in {'Tech', 'Idea'}:
            raise ValueError('category must be Tech or Idea')
        canonical = metadata.get('canonicalUrl') or url
        if not safe_http_url(canonical):
            raise ValueError('canonicalUrl must be a safe HTTP(S) URL')
    except (ValueError, TypeError) as exc:
        return {'url': url, 'status': 'SKIPPED_INVALID_METADATA', 'reason': str(exc)}

    try:
        page = acquire(url, html=entry.get('html'), title=metadata.get('title', ''))
        source_status = page['title'].get('sourceStatus')
        if source_status in RETRYABLE_SOURCES and entry.get('html') is None:
            page = acquire(url, title=metadata.get('title', ''))
            source_status = page['title'].get('sourceStatus')
        if source_status != 'available':
            return {'url': url, 'status': 'SKIPPED_SOURCE_UNAVAILABLE',
                    'reason': source_status or 'UNKNOWN'}
        title = page['title']
        if title.get('titleStatus') != 'resolved':
            return {'url': url, 'status': 'SKIPPED_UNRESOLVED_TITLE'}
        # Prefer explicit source-grounded metadata. The unknown author
        # sentinel is not an attribution and yields to an extracted byline.
        for key, value in page['metadata'].items():
            if (metadata.get(key) in (None, '', [])
                    or (key == 'authors' and metadata[key] == [UNKNOWN_AUTHOR])):
                metadata[key] = value
        if metadata.get('authors') in (None, '', []):
            metadata['authors'] = [UNKNOWN_AUTHOR]
        missing = [key for key in ('publisher', 'authors', 'publishedAt', 'contentType')
                   if not metadata.get(key)]
        if missing:
            return {'url': url, 'status': 'SKIPPED_MISSING_METADATA',
                    'missingMetadata': missing}
        _validate_website_metadata(root, metadata)
        return {'url': url, 'canonicalUrl': canonical, 'status': 'READY',
                'metadata': metadata, 'title': title, 'html': page['html']}
    except (ValueError, TypeError, KeyError) as exc:
        return {'url': url, 'status': 'SKIPPED_INVALID_METADATA', 'reason': str(exc)}
    except (OSError, TimeoutError) as exc:
        return {'url': url, 'status': 'SKIPPED_SOURCE_UNAVAILABLE',
                'reason': type(exc).__name__}


def register_websites_batch(root, entries, *, public=False, workers=4,
                            acquire=acquire_website_metadata):
    """Return per-URL success/skip reasons. Unexpected staging failures roll back."""
    root = Path(root)
    if not isinstance(entries, list) or not all(isinstance(x, dict) for x in entries):
        raise ValueError('batch input must be an array of Website objects')
    if not 1 <= workers <= 8:
        raise ValueError('workers must be between 1 and 8')
    if not entries:
        return {'attempted': 0, 'registered': 0, 'skipped': 0, 'results': []}

    with ThreadPoolExecutor(max_workers=min(workers, len(entries))) as executor:
        prepared = list(executor.map(lambda item: _prepare(item, root, acquire=acquire), entries))

    existing = rows(root, 'resources.json')
    existing_canonicals = {row.get('canonicalUrl') or row.get('url') for row in existing}
    seen = set(existing_canonicals)
    valid = []
    results = []
    for candidate in prepared:
        if candidate['status'] != 'READY':
            results.append(candidate)
            continue
        canonical = candidate['canonicalUrl']
        if canonical in seen:
            results.append({'url': candidate['url'], 'status': 'SKIPPED_DUPLICATE'})
            continue
        try:
            reject_repository_duplicate(canonical, existing)
        except ValueError:
            results.append({'url': candidate['url'], 'status': 'SKIPPED_DUPLICATE'})
            continue
        seen.add(canonical)
        valid.append(candidate)
        results.append({'url': candidate['url'], 'status': 'READY'})

    if not valid:
        return {'attempted': len(entries), 'registered': 0,
                'skipped': len(entries), 'results': results}

    with transaction(root) as staged:
        # Recheck against the locked Catalog to avoid concurrent registration
        # races between preflight and the atomic transaction.
        current = rows(staged, 'resources.json')
        canonicals = {row.get('canonicalUrl') or row.get('url') for row in current}
        staged_entries = {}
        for candidate in valid:
            canonical = candidate['canonicalUrl']
            if canonical in canonicals:
                for result in results:
                    if result['url'] == candidate['url'] and result['status'] == 'READY':
                        result.update(status='SKIPPED_DUPLICATE')
                        break
                continue
            canonicals.add(canonical)
            metadata, title = candidate['metadata'], candidate['title']
            rid = stable_id('RES-WEB', canonical, length=12)
            resource = {
                'id': rid, 'kind': 'website', 'title': title['title'],
                'url': candidate['url'], 'canonicalUrl': canonical,
                'registeredAt': metadata.get('registeredAt') or date.today().isoformat(),
                'reviewState': 'Triaged', 'useState': 'Reference',
                'confidence': 'Unverified', 'freshness': 'Unknown',
                'category': metadata['category'], 'tags': list(metadata.get('tags') or []),
                'topics': list(metadata.get('topics') or []),
                'publisher': metadata['publisher'], 'authors': list(metadata['authors']),
                'publishedAt': metadata['publishedAt'], 'contentType': metadata['contentType'].strip(),
                'titleProvenance': title['titleProvenance'],
                'titleStatus': title['titleStatus'],
                'visibility': 'public-metadata' if public else 'private',
            }
            append_row(staged, 'resources.json', resource)
            append_row(staged, 'websites.json', resource)
            staged_entries[candidate['url']] = rid

            # Fast path: cached or deterministic generated icon only; never
            # block this batch on favicon or OG image network requests.
            if public:
                icon_status = acquire_site_icon(
                    staged, canonical, html=candidate['html'], fetch_external=False)
                if icon_status != 'READY':
                    raise ValueError(f'{rid}: failed to establish a local public Site Icon')

        meta = load_json(staged / 'catalog/meta.json')
        meta['resourceCount'] = len(rows(staged, 'resources.json'))
        meta['websiteCount'] = len(rows(staged, 'websites.json'))
        write_json(staged / 'catalog/meta.json', meta)
        candidates = rebuild_candidates(staged)
        build(staged)
        assignments = {a['resourceId']: a['collectionAssignment']
                       for a in load_json(staged / 'catalog/resource-assignments.json')}

        by_url = {item['url']: item for item in valid}
        for result in results:
            rid = staged_entries.get(result['url'])
            if rid and result['status'] == 'READY':
                candidate = by_url[result['url']]
                host = website_host(candidate['canonicalUrl'])
                author_keys = {normalize_author(a) for a in candidate['metadata']['authors']}
                facet_candidates = [
                    {'kind': value['kind'], 'key': value['key'], 'count': value['count']}
                    for value in candidates if value.get('status') == 'pending'
                    and ((value.get('kind') == 'site' and value.get('key') == host)
                         or (value.get('kind') == 'author' and value.get('key') in author_keys))
                ]
                result.update(status='REGISTERED', resourceId=rid,
                              collectionAssignment=assignments[rid],
                              siteIconStatus='READY' if public else 'NOT_REQUESTED',
                              linkPreviewStatus='PENDING_LINK_PREVIEW' if public else 'NOT_REQUESTED',
                              facetCandidates=facet_candidates)
        # transaction performs Public Projection and validators once; any
        # fatal error aborts the complete batch, not an arbitrary subset.

    registered = sum(item['status'] == 'REGISTERED' for item in results)
    return {'attempted': len(entries), 'registered': registered,
            'skipped': len(entries) - registered, 'results': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--input', type=Path, required=True,
                        help='JSON array or {"websites": [..]} (URL, category, tags, optional metadata)')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--public', action='store_true',
                        help='Only with explicit publication approval')
    args = parser.parse_args()
    data = load_json(args.input)
    entries = data['websites'] if isinstance(data, dict) else data
    print(json.dumps(register_websites_batch(args.root, entries, public=args.public,
                                             workers=args.workers), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
