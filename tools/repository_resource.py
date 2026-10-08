"""Public GitHub root contract for implementation references, without live facts."""
import re
from urllib.parse import urlparse
from resource_identity import safe_http_url

REQUIRED = ('id','kind','title','url','canonicalUrl','tags','reviewState','useState','confidence','freshness')
OPTIONAL = ('topics','summary','registeredAt','lastVerifiedAt','visibility')
FORBIDDEN = {'repositoryRole','contentType','category','provider','publisher','authors','publishedAt',
             'owner','repositoryName','stars','forks','contributors','primaryLanguage','defaultBranch','license',
             'githubTopics','githubRepositoryId','archived','languages','lastPushed'}

def canonical_repository_url(url):
    if not safe_http_url(url) or '?' in url or '#' in url:
        raise ValueError('repository URL must be credential-free http(s) GitHub root')
    parsed = urlparse(url)
    if parsed.netloc.lower() != 'github.com' or parsed.query or parsed.fragment or parsed.params:
        raise ValueError('repository URL must be a GitHub root without port, query or fragment')
    parts = parsed.path.removesuffix('/').split('/')
    if len(parts) != 3:
        raise ValueError('repository URL must contain exactly owner/repository; nested URLs are rejected')
    owner, name = parts[1], parts[2].removesuffix('.git')
    if (not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?', owner)
            or '--' in owner or not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', name)
            or name in {'.','..'}):
        raise ValueError('malformed GitHub owner/repository')
    return f'https://github.com/{owner}/{name}'

def repository_key(url):
    return canonical_repository_url(url).lower()

def validate_repository(row, schema, taxonomy):
    errors=[]; rid=row.get('id','<unknown>')
    for field in REQUIRED:
        if field not in row: errors.append(f'{rid}: missing required repository field: {field}')
    if row.get('kind') != 'repository': errors.append(f'{rid}: repository kind required')
    if not isinstance(row.get('title'),str) or not row['title'].strip(): errors.append(f'{rid}: repository title required')
    for field in ('url','canonicalUrl'):
        try:
            if canonical_repository_url(row.get(field)) != row.get('canonicalUrl'):
                errors.append(f'{rid}: noncanonical repository URL')
        except ValueError as error: errors.append(f'{rid}: {error}')
    for field in ('reviewState','useState','confidence','freshness'):
        if row.get(field) not in schema['enums'][field]: errors.append(f'{rid}: invalid {field}')
    tags=row.get('tags')
    if not isinstance(tags,list) or any(not isinstance(t,str) or t not in taxonomy.get('tags',{}) for t in tags):
        errors.append(f'{rid}: repository requires canonical tags')
    elif len(tags)!=len(set(tags)): errors.append(f'{rid}: duplicate repository tags')
    if FORBIDDEN & set(row): errors.append(f'{rid}: Website/live metadata forbidden on repository: {sorted(FORBIDDEN & set(row))}')
    for field in ('topics',):
        value=row.get(field,[])
        if not isinstance(value,list) or any(not isinstance(t,str) or not t.strip() for t in value): errors.append(f'{rid}: invalid {field}')
    if 'summary' in row and (not isinstance(row['summary'],str) or not row['summary'].strip()): errors.append(f'{rid}: invalid repository summary')
    if row.get('visibility','private') not in {'private','public-metadata'}: errors.append(f'{rid}: invalid repository visibility')
    return errors

def reject_repository_duplicate(url, resources):
    """Share GitHub root identity protection with Website intake."""
    try: key=repository_key(url)
    except ValueError: return
    for row in resources:
        try: existing=repository_key(row.get('canonicalUrl') or row.get('url'))
        except ValueError: continue
        if existing==key: raise ValueError('duplicate canonical repository URL')
