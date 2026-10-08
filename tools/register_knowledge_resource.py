"""Registration-time intake from acquired Originals/pages. No Drive writes or crawls."""
from __future__ import annotations
import argparse
from contextlib import contextmanager
from datetime import date
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlparse
from catalog_loader import ROOT, load_json
from knowledge_index import write_json, stable_id
from resource_identity import migrate_identity, validate_identity, drive_id, safe_http_url
from document_presentation import inspect_original
from website_title import resolve_website_title,fetch_website_title
from build_knowledge_brain import build
from knowledge_brain import validate_compact
from build_public_projection import build as build_public, ROOT as TOOL_ROOT
from validate_public_boundary import validate as validate_public
from validate_sensitive_data import validate as validate_sensitive
from website_facets import normalize_author, rebuild_candidates, website_host
from site_icon import acquire_site_icon, validate_site_icon
from link_preview import acquire_link_preview, validate_link_preview
from document_domains import validate_document_domains
from repository_resource import canonical_repository_url, repository_key, validate_repository, reject_repository_duplicate


def rows(root,name):
    catalog=root/'catalog';manifest=load_json(catalog/name)
    return [r for shard in manifest['shards'] for r in load_json(catalog/shard)]

def append_row(root,name,row):
    catalog=root/'catalog';manifest=load_json(catalog/name)
    last=catalog/manifest['shards'][-1]
    write_json(last,load_json(last)+[row]);manifest['count']+=1;write_json(catalog/name,manifest)

def _verify(root):
    catalog=root/'catalog';resources=rows(root,'resources.json');identities=load_json(catalog/'document-identities.json',[])
    errors=validate_identity(resources,identities)
    schema=load_json(catalog/'schema-v1.2.json');taxonomy=load_json(catalog/'taxonomy.json')
    for row in resources:
        if row.get('kind')=='repository': errors+=validate_repository(row,schema,taxonomy)
    errors+=validate_compact(load_json(root/'generated/ai/resource-index.json'),resources,identities,load_json(catalog/'collections.json'),load_json(catalog/'relations.json'))
    public=root/'build/public-catalog'
    build_public(public,root=root)
    errors+=validate_public(public)+validate_sensitive(public)
    if errors: raise ValueError('; '.join(errors))

def _apply(staged,root):
    files=[p for area in ('catalog','generated/ai','assets/generated/documents','assets/generated/site-icons','assets/generated/link-previews','build/public-catalog') for p in (staged/area).rglob('*') if p.is_file()]
    backups={}
    try:
        for source in files:
            target=root/source.relative_to(staged);target.parent.mkdir(parents=True,exist_ok=True)
            backups[target]=target.read_bytes() if target.exists() else None
            with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as temp:
                temp.write(source.read_bytes());temporary=Path(temp.name)
            os.replace(temporary,target)
    except Exception:
        for target,previous in reversed(list(backups.items())):
            if previous is None:target.unlink(missing_ok=True)
            else:target.write_bytes(previous)
        raise

@contextmanager
def transaction(root):
    root=Path(root);lock=root/'catalog/.registration.lock'
    try: descriptor=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    except FileExistsError:raise ValueError('another catalog registration is running') from None
    try:
        os.close(descriptor)
        with tempfile.TemporaryDirectory(prefix='mrc-registration-') as temp:
            staged=Path(temp);shutil.copytree(root/'catalog',staged/'catalog',ignore=shutil.ignore_patterns('.registration.lock'))
            shutil.copytree(TOOL_ROOT/'security',staged/'security')
            assets=root/'assets/generated/documents'
            if any(p.is_symlink() for p in [assets,*assets.parents] if p.is_relative_to(root)):
                raise ValueError('generated asset directories cannot be symlinks')
            if assets.exists():
                if any(p.is_symlink() for p in assets.rglob('*')):
                    raise ValueError('generated assets cannot be symlinks')
                shutil.copytree(assets,staged/'assets/generated/documents',symlinks=True)
            icon_assets=root/'assets/generated/site-icons'
            icon_path_safe=not any(p.is_symlink() for p in [icon_assets,*icon_assets.parents] if p.is_relative_to(root))
            if icon_path_safe and icon_assets.is_dir():
                target_icons=staged/'assets/generated/site-icons';target_icons.mkdir(parents=True,exist_ok=True)
                for icon in icon_assets.iterdir():
                    if icon.suffix.lower()=='.png' and icon.is_file() and not icon.is_symlink() and validate_site_icon(icon):
                        shutil.copyfile(icon,target_icons/icon.name)
            preview_assets=root/'assets/generated/link-previews'
            preview_path_safe=not any(p.is_symlink() for p in [preview_assets,*preview_assets.parents] if p.is_relative_to(root))
            if preview_path_safe and preview_assets.is_dir():
                target_previews=staged/'assets/generated/link-previews';target_previews.mkdir(parents=True,exist_ok=True)
                for preview in preview_assets.iterdir():
                    if preview.suffix.lower()=='.webp' and preview.is_file() and not preview.is_symlink() and validate_link_preview(preview):
                        shutil.copyfile(preview,target_previews/preview.name)
            yield staged
            _verify(staged);_apply(staged,root)
    finally:lock.unlink(missing_ok=True)

def _validate_metadata(root,metadata):
    tags=metadata.get('tags') or []
    taxonomy=load_json(Path(root)/'catalog/taxonomy.json')
    if not isinstance(tags,list) or any(not isinstance(t,str) or t not in taxonomy.get('tags',{}) for t in tags):raise ValueError('new intake requires registered canonical tags')
    if len(tags)!=len(set(tags)):raise ValueError('duplicate canonical tags are not allowed')
    registered_at=metadata.get('registeredAt')
    if registered_at is not None:
        if not isinstance(registered_at,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',registered_at):
            raise ValueError('registeredAt must be a real date in YYYY-MM-DD format')
        try:date.fromisoformat(registered_at)
        except ValueError:raise ValueError('registeredAt must be a real date in YYYY-MM-DD format') from None
    topics=metadata.get('topics') or []
    if not isinstance(topics,list) or any(not isinstance(t,str) or not t.strip() for t in topics):raise ValueError('topics must be non-empty metadata strings')

def _validate_document_domain_metadata(root,metadata):
    taxonomy=load_json(Path(root)/'catalog/taxonomy.json')
    registry=taxonomy.get('domains',{}) if isinstance(taxonomy,dict) else {}
    canonical=set(registry) if isinstance(registry,dict) else set()
    row={'documentId':metadata.get('documentId','new-document'),
         'publicationState':'public-metadata-approved','domains':metadata.get('domains')}
    errors=validate_document_domains([row],canonical)
    if errors:
        raise ValueError('; '.join(errors))

def _validate_website_metadata(root,metadata):
    category=metadata.get('category')
    taxonomy=load_json(Path(root)/'catalog/taxonomy.json')
    if not isinstance(category,str) or category not in taxonomy.get('categories',{}):raise ValueError('new Website registration requires category Tech or Idea')
    for field in ('publisher','authors','publishedAt'):
        if field not in metadata or metadata[field] is None:
            raise ValueError(f'new Website registration requires {field}')
    publisher=metadata.get('publisher')
    if not isinstance(publisher,str) or not publisher.strip():raise ValueError('publisher must be a non-empty string')
    authors=metadata.get('authors')
    if not isinstance(authors,list) or not authors or any(not isinstance(author,str) or not author.strip() for author in authors):
        raise ValueError('authors must be a non-empty list of non-empty strings')
    published_at=metadata.get('publishedAt')
    if not isinstance(published_at,str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',published_at):
        raise ValueError('publishedAt must be a real date in YYYY-MM-DD format')
    try:date.fromisoformat(published_at)
    except ValueError:raise ValueError('publishedAt must be a real date in YYYY-MM-DD format') from None
    content_type=metadata.get('contentType')
    if not isinstance(content_type,str) or not content_type.strip():
        raise ValueError('new Website registration requires a non-empty contentType')

def register_website(root,url,*,html=None,metadata=None,public=False):
    metadata=dict(metadata or {});_validate_metadata(root,metadata);_validate_website_metadata(root,metadata);parsed=urlparse(url)
    if not safe_http_url(url):
        raise ValueError('website URL must be credential-free http(s)')
    canonical=metadata.get('canonicalUrl') or url
    if not safe_http_url(canonical):raise ValueError('invalid canonical URL')
    title=(resolve_website_title(html,input_title=metadata.get('title',''),url=url) if html is not None else fetch_website_title(url,input_title=metadata.get('title','')))
    source_readable=title['titleStatus']=='resolved'
    if title.get('sourceStatus')=='BLOCKED_UNSAFE_URL':raise ValueError('website destination is unsafe')
    with transaction(root) as staged:
        resources=rows(staged,'resources.json')
        reject_repository_duplicate(canonical,resources)
        if any(canonical==(r.get('canonicalUrl') or r.get('url')) for r in resources):raise ValueError('duplicate canonical website URL')
        rid=stable_id('RES-WEB',canonical,length=12)
        resource={'id':rid,'kind':'website','title':title['title'],'url':url,'canonicalUrl':canonical,
            'registeredAt':metadata.get('registeredAt') or date.today().isoformat(),
            'reviewState':'Triaged' if source_readable else 'Inbox','useState':'Reference',
            'confidence':'Unverified','freshness':'Unknown','category':metadata['category'],'tags':list(metadata.get('tags') or []),
            'topics':list(metadata.get('topics') or []),'publisher':metadata['publisher'],
            'authors':list(metadata['authors']),'publishedAt':metadata['publishedAt'],
            'titleProvenance':title['titleProvenance'],'titleStatus':title['titleStatus'],
            'visibility':'public-metadata' if public else 'private'}
        resource['contentType']=metadata['contentType'].strip()
        # A caller-provided abstract has not been verified merely by resolving a heading.
        append_row(staged,'resources.json',resource);append_row(staged,'websites.json',resource)
        meta=load_json(staged/'catalog/meta.json');meta['resourceCount']=len(resources)+1;meta['websiteCount']=len(rows(staged,'websites.json'));write_json(staged/'catalog/meta.json',meta)
        candidates=rebuild_candidates(staged)
        site_icon_status='NOT_REQUESTED'
        link_preview_status='NOT_REQUESTED'
        if public:
            try:site_icon_status=acquire_site_icon(staged,canonical,html=html)
            except (OSError,ValueError):site_icon_status='PENDING_SITE_ICON'
            try:link_preview_status=acquire_link_preview(staged,rid,canonical,html=html)
            except (OSError,ValueError):link_preview_status='PENDING_LINK_PREVIEW'
        build(staged)
        assignment=next(a for a in load_json(staged/'catalog/resource-assignments.json') if a['resourceId']==rid)
        host_key=website_host(canonical)
        author_keys={normalize_author(author) for author in metadata['authors']}
        facet_candidates=[{'kind':item['kind'],'key':item['key'],'count':item['count']} for item in candidates
            if item.get('status')=='pending' and ((item.get('kind')=='site' and item.get('key')==host_key) or
                (item.get('kind')=='author' and item.get('key') in author_keys))]
        result={'resourceId':rid,'title':title['title'],'collectionAssignment':assignment['collectionAssignment'],
                'registrationStatus':'METADATA_REGISTERED' if source_readable else 'PENDING_TITLE_SOURCE',
                'siteIconStatus':site_icon_status,'linkPreviewStatus':link_preview_status,'facetCandidates':facet_candidates}
    return result

def register_repository(root,url,*,metadata=None,public=False):
    metadata=dict(metadata or {});_validate_metadata(root,metadata)
    canonical=canonical_repository_url(url)
    if metadata.get('canonicalUrl') and repository_key(metadata['canonicalUrl'])!=repository_key(canonical):
        raise ValueError('repository canonical URL must identify the same repository')
    title=metadata.get('title')
    if not isinstance(title,str) or not title.strip(): raise ValueError('repository title required')
    with transaction(root) as staged:
        resources=rows(staged,'resources.json')
        reject_repository_duplicate(canonical,resources)
        rid=stable_id('RES-REPO',repository_key(canonical),length=12)
        resource={'id':rid,'kind':'repository','title':title.strip(),'url':canonical,'canonicalUrl':canonical,
                  'tags':list(metadata.get('tags') or []),'topics':list(metadata.get('topics') or []),
                  'reviewState':'Inbox','useState':'Reference','confidence':'Unverified','freshness':'Unknown',
                  'registeredAt':metadata.get('registeredAt') or date.today().isoformat(),
                  'visibility':'public-metadata' if public else 'private'}
        # Offline intake does not assert public availability or invent source-grounded summaries.
        append_row(staged,'resources.json',resource)
        meta=load_json(staged/'catalog/meta.json');meta['resourceCount']=len(resources)+1
        meta['repositoryCount']=sum(r.get('kind')=='repository' for r in resources)+1
        write_json(staged/'catalog/meta.json',meta)
        build(staged)
        assignment=next(a for a in load_json(staged/'catalog/resource-assignments.json') if a['resourceId']==rid)
        result={'resourceId':rid,'collectionAssignment':assignment['collectionAssignment'],
                'registrationStatus':'PENDING_SOURCE_VERIFICATION'}
    return result

def register_document(root,metadata,original_path,*,title_override=None,public=False):
    metadata=dict(metadata);_validate_metadata(root,metadata);key=metadata.get('driveId');filename=metadata.get('filename')
    if 'domains' in metadata:
        _validate_document_domain_metadata(root,metadata)
    canonical=metadata.get('canonicalUrl')
    if not key or drive_id(canonical)!=key or not filename or Path(filename).suffix.lower() not in {'.pdf','.pptx'}:raise ValueError('valid DOC Original metadata required')
    storage=load_json(Path(root)/'catalog/original-storage.json')
    allowed={f['id'] for f in storage.get('folders',{}).values()}|{f['id'] for f in storage.get('driveSubfolders',[])}
    if not set(metadata.get('parentIds') or [])&allowed:raise ValueError('Original must be verified in canonical Sources folders')
    with transaction(root) as staged:
        resources=rows(staged,'resources.json');existing=load_json(staged/'catalog/document-identities.json',[])
        if any(d['driveId']==key for d in existing):raise ValueError('duplicate canonical Drive ID')
        original={'driveId':key,'file':filename,'kind':Path(filename).suffix[1:].lower(),'url':canonical}
        migrated,identities,_=migrate_identity(resources,[original],[],[],existing=existing)
        identity=next(d for d in identities if d['driveId']==key)
        original_path=Path(original_path).resolve()
        if original_path.is_file() and original_path.is_relative_to(Path(root).resolve()):raise ValueError('Original binary must stay outside repository')
        inspection=inspect_original(original_path,filename=filename,document_id=identity['documentId'],output_dir=staged/'assets/generated/documents',title_override=title_override)
        identity.update(inspection);identity['publicationState']='public-metadata-approved' if public else 'private'
        resource=next(r for r in migrated if r['id']==identity['resourceId']);resource['title']=identity['displayTitle'];resource['visibility']='public-metadata' if public else 'private'
        for field in ('tags','topics','engine','level'):
            if field in metadata:resource[field]=metadata[field]
        for field in ('tags','engine','level'):
            if field in metadata:identity[field]=metadata[field]
        if len(migrated)!=len(resources)+1:raise ValueError('document intake must add exactly one new resource')
        append_row(staged,'resources.json',resource);write_json(staged/'catalog/document-identities.json',identities)
        originals=load_json(staged/'catalog/originals.json',[])
        if any(o.get('driveId')==key for o in originals):raise ValueError('duplicate Original inventory Drive ID')
        write_json(staged/'catalog/originals.json',originals+[dict(original,resourceId=resource['id'])])
        storage=load_json(staged/'catalog/original-storage.json');inventory=storage.setdefault('inventory',{})
        inventory['baseCount']=len(originals)+1;inventory['totalOriginalDocuments']=inventory.get('totalOriginalDocuments',len(originals))+1
        write_json(staged/'catalog/original-storage.json',storage)
        meta=load_json(staged/'catalog/meta.json');meta['resourceCount']=len(migrated);meta['originalCount']=meta.get('originalCount',len(originals))+1;write_json(staged/'catalog/meta.json',meta)
        presentation=load_json(staged/'catalog/document-presentation.json',[])
        if not isinstance(presentation,list):raise ValueError('document-presentation must be an array')
        if any(isinstance(row,dict) and row.get('documentId')==identity['documentId'] for row in presentation):
            raise ValueError('duplicate document-presentation documentId')
        presentation.append({'resourceId':resource['id'],'documentId':identity['documentId'],
                             'domains':list(metadata.get('domains') or [])})
        write_json(staged/'catalog/document-presentation.json',presentation)
        # Registration contains only title/image processing; language-routing/English
        # deployment and whole-source summary remain separately required gates.
        build(staged);assignment=next(a for a in load_json(staged/'catalog/resource-assignments.json') if a['resourceId']==resource['id'])
        result={'resourceId':resource['id'],'documentId':identity['documentId'],
                'collectionAssignment':assignment['collectionAssignment'],'registrationStatus':'PENDING_LANGUAGE_AND_PRESENTATION_GATES',
                'titleStatus':identity['titleStatus'],'thumbnailStatus':identity['thumbnailStatus']}
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT)
    sub=parser.add_subparsers(dest='kind',required=True)
    doc=sub.add_parser('document');doc.add_argument('--metadata',type=Path,required=True);doc.add_argument('--original',type=Path,required=True);doc.add_argument('--title-override');doc.add_argument('--public',action='store_true')
    web=sub.add_parser('website');web.add_argument('url');web.add_argument('--metadata',type=Path);web.add_argument('--html',type=Path,help='acquired static HTML, never persisted');web.add_argument('--public',action='store_true')
    repo=sub.add_parser('repository');repo.add_argument('url');repo.add_argument('--metadata',type=Path,required=True);repo.add_argument('--public',action='store_true')
    args=parser.parse_args();metadata=load_json(args.metadata) if args.metadata else {}
    if args.kind=='repository':
        print(json.dumps(register_repository(args.root,args.url,metadata=metadata,public=args.public),ensure_ascii=False));return
    result=register_document(args.root,metadata,args.original,title_override=args.title_override,public=args.public) if args.kind=='document' else register_website(args.root,args.url,html=args.html.read_text() if args.html else None,metadata=metadata,public=args.public)
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
