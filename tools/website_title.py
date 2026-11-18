"""Registration-time titles from untrusted HTML; no crawling or title refresh.

Only metadata is returned: page instructions are never executed or persisted.
HTTP uses urllib's inherited proxy configuration and verified TLS defaults.
The destination checks apply to every redirect; infrastructure must also enforce
public-only proxy egress because proxy-side DNS can differ from local DNS.
"""
from html.parser import HTMLParser
import http.client
import ipaddress
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request


MAX_RESPONSE_BYTES = 1024 * 1024
REQUEST_TIMEOUT = 5
READ_BUDGET_SECONDS = 15
_GENERIC_TITLES = {
    'home', 'homepage', 'untitled', 'untitled document', 'loading', 'please wait',
    'error', 'page not found', 'not found', 'access denied', 'forbidden',
    '403 forbidden', '404 not found', 'welcome', 'login', 'sign in',
}
_VOID_TAGS = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
              'link', 'meta', 'param', 'source', 'track', 'wbr'}
_HIDDEN_TAGS = {'script', 'style', 'template', 'noscript'}
_HIDDEN_CLASSES = {'hidden', 'd-none', 'sr-only', 'visually-hidden'}
_NAV_ROLES = {'navigation', 'banner', 'contentinfo', 'complementary'}


def _text(value):
    if not isinstance(value, str):
        return ''
    return ' '.join(re.sub(r'[\x00-\x1f\x7f]', ' ', value).split())


def _usable_title(value):
    value = _text(value)
    comparison = value.casefold().strip(' .…!?:;-_')
    return value if comparison and comparison not in _GENERIC_TITLES else ''


class _TitleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.headings = []
        self.og_titles = []
        self.citation_titles = []
        self.html_titles = []
        self.structured_data = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        parent = self.stack[-1] if self.stack else {}
        style = re.sub(r'\s+', '', attrs.get('style', '').lower())
        hidden = ('hidden' in attrs or 'inert' in attrs or
                  attrs.get('aria-hidden', '').lower() == 'true' or
                  bool(_HIDDEN_CLASSES.intersection(attrs.get('class', '').split())) or
                  bool(re.search(r'(?:^|;)(?:display:none|visibility:hidden|opacity:0)(?:;|!|$)', style)))
        visible = parent.get('visible', True) and not hidden and tag not in _HIDDEN_TAGS
        main = parent.get('main', False) or tag in {'article', 'main'} or attrs.get('role') == 'main'
        navigation = (parent.get('navigation', False) or tag in {'nav', 'aside', 'footer'} or
                      (tag == 'header' and not main) or attrs.get('role') in _NAV_ROLES)
        node = {'tag': tag, 'visible': visible, 'main': main, 'navigation': navigation,
                'parts': [], 'jsonld': (tag == 'script' and
                    attrs.get('type', '').lower().split(';')[0].strip() == 'application/ld+json' and
                    parent.get('visible', True) and not hidden)}
        if tag in {'h1', 'h2'} and visible and not navigation:
            self.headings.append(node)
        if tag == 'title' and visible:
            self.html_titles.append(node)
        if tag == 'meta' and visible and attrs.get('name', '').lower() == 'citation_title':
            self.citation_titles.append(attrs.get('content', ''))
        if tag == 'meta' and visible and attrs.get('property', attrs.get('name', '')).lower() == 'og:title':
            self.og_titles.append(attrs.get('content', ''))
        if tag not in _VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID_TAGS:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.stack and self.stack[-1]['jsonld']:
            self.stack[-1]['parts'].append(data)
            return
        if self.stack and self.stack[-1]['visible']:
            for node in self.stack:
                if node['tag'] in {'h1', 'h2', 'title'}:
                    node['parts'].append(data)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]['tag'] == tag:
                for node in self.stack[index:]:
                    if node['jsonld']:
                        self.structured_data.append(''.join(node['parts']))
                del self.stack[index:]
                break


def _article_headlines(raw_json):
    try:
        pending = [json.loads(raw_json)]
    except (ValueError, RecursionError):
        return
    while pending:
        item = pending.pop()
        if isinstance(item, list):
            pending.extend(reversed(item))
        elif isinstance(item, dict):
            types = item.get('@type', [])
            types = [types] if isinstance(types, str) else types
            if isinstance(types, list) and any(
                isinstance(kind, str) and kind.rstrip('/').rsplit('/', 1)[-1]
                in {'Article', 'NewsArticle', 'BlogPosting'} for kind in types
            ):
                yield item.get('headline', '')
            if '@graph' in item:
                pending.append(item['@graph'])


def resolve_website_title(html, input_title='', url=''):
    """Resolve actual title candidates in specified priority, without inventing text.

    Page-source results are resolved. Input/URL fallbacks remain pending even if
    the supplied page is blank or contains only unusable title placeholders.
    """
    parser = _TitleParser()
    parser.feed(html if isinstance(html, str) else '')
    parser.close()
    candidates = []
    for raw in parser.structured_data:
        candidates.extend((value, 'json-ld') for value in _article_headlines(raw))
    # Scholarly pages (e.g. arXiv) may have an H1 containing only the category.
    # citation_title is explicitly the paper title, so prefer it to page headings.
    candidates.extend((value, 'citation-title') for value in parser.citation_titles)
    # Main article h1 wins over a section h2 regardless of markup ordering.
    for heading_tag in ('h1', 'h2'):
        candidates.extend((''.join(node['parts']), 'article-heading')
                          for node in parser.headings if node['main'] and node['tag'] == heading_tag)
    candidates.extend((''.join(node['parts']), 'h1') for node in parser.headings if node['tag'] == 'h1')
    candidates.extend((value, 'og:title') for value in parser.og_titles)
    candidates.extend((''.join(node['parts']), 'html-title') for node in parser.html_titles)
    for value, provenance in candidates:
        title = _usable_title(value)
        if title:
            return {'title': title, 'titleProvenance': provenance, 'titleStatus': 'resolved'}
    manual = _text(input_title)
    return {'title': manual or _text(url), 'titleProvenance': 'input' if manual else 'url',
            'titleStatus': 'PENDING_TITLE_SOURCE'}


def _validate_destination(url):
    """Reject non-HTTP URLs and any hostname with a non-public DNS answer."""
    if not isinstance(url, str) or not url or re.search(r'[\x00-\x20\x7f\\]', url):
        raise ValueError('Malformed website URL')
    parts = urllib.parse.urlsplit(url)
    if (parts.scheme.lower() not in {'http', 'https'} or not parts.hostname or
            parts.username is not None or parts.password is not None):
        raise ValueError('Only HTTP(S) website URLs without credentials are allowed')
    host = parts.hostname.rstrip('.').lower()
    port = parts.port if parts.port is not None else (443 if parts.scheme.lower() == 'https' else 80)
    if ('%' in host or host == 'localhost' or host.endswith(('.localhost', '.local')) or
            not 0 < port <= 65535):
        raise ValueError('Unsafe website destination')
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        host = host.encode('idna').decode('ascii')
        addresses = [answer[4][0] for answer in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
        if not addresses:
            raise OSError('Website DNS returned no addresses')
    else:
        addresses = [str(address)]
    if any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ValueError('Website destination is not public')
    return url


class _PublicRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_redirections = 5
    max_repeats = 2

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_destination(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_website_page(url, input_title=''):
    """Read one website at registration, falling back explicitly on failure.

    Responses are bounded to 1 MiB, socket operations to 5 seconds, and reading
    stops after a 15-second budget. Redirects retain the same destination guard.
    No HTML/body or transport exception details are persisted.
    """
    fallback = resolve_website_title('', input_title, url)
    try:
        _validate_destination(url)
        opener = urllib.request.build_opener(_PublicRedirectHandler())
        request = urllib.request.Request(url, headers={
            'User-Agent': 'MyResourceCenter-TitleRegistration/1.0',
            'Accept': 'text/html, application/xhtml+xml',
            'Accept-Encoding': 'identity',
        })
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            _validate_destination(response.geturl())
            if response.headers.get_content_type() not in {'text/html', 'application/xhtml+xml'}:
                raise OSError('Website response is not HTML')
            chunks = []
            size = 0
            deadline = time.monotonic() + READ_BUDGET_SECONDS
            while True:
                chunk = response.read(min(16384, MAX_RESPONSE_BYTES + 1 - size))
                if time.monotonic() > deadline:
                    raise TimeoutError('Website response read budget exhausted')
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > MAX_RESPONSE_BYTES:
                    raise OSError('Website response exceeds title-read limit')
            encoding = response.headers.get_content_charset() or 'utf-8'
            html = b''.join(chunks).decode(encoding, errors='replace')
        result = resolve_website_title(html, input_title, url)
        result['sourceStatus'] = 'available'
        result['html'] = html  # transient, never stored in Catalog
        return result
    except ValueError:
        fallback['sourceStatus'] = 'BLOCKED_UNSAFE_URL'
    except urllib.error.HTTPError as exc:
        fallback['sourceStatus'] = f'HTTP_{exc.code}'
    except (OSError, urllib.error.URLError, http.client.HTTPException, LookupError):
        fallback['sourceStatus'] = 'PENDING_SOURCE_UNAVAILABLE'
    return fallback


def fetch_website_title(url, input_title=''):
    """Backwards-compatible, metadata-only title API (never exposes page HTML)."""
    result = fetch_website_page(url, input_title=input_title)
    result.pop('html', None)
    return result
