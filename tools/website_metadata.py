"""Bounded, source-grounded Website metadata extraction for fast batch intake.

Raw HTML is transient. No inference of missing dates, authors or publishers.
"""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
import json
import re

from website_title import _TitleParser, _text, resolve_website_title, fetch_website_page


UNKNOWN_AUTHOR = "unknown"


ARTICLE_TYPES = {'Article': 'article', 'NewsArticle': 'news-article',
                 'BlogPosting': 'blog-post', 'TechArticle': 'technical-article',
                 'ScholarlyArticle': 'scholarly-article'}


def _date(value):
    if not isinstance(value, str):
        return None
    match = re.match(r'^([0-9]{4}-[0-9]{2}-[0-9]{2})(?:$|[Tt ]|Z)', value.strip())
    if not match:
        return None
    try:
        return date.fromisoformat(match.group(1)).isoformat()
    except ValueError:
        return None


def _name(value):
    if isinstance(value, dict):
        value = value.get('name')
    if isinstance(value, str):
        value = _text(value)
        if value and not value.startswith(('https://', 'http://')):
            return value
    return None


def _names(value):
    if not isinstance(value, list):
        value = [value]
    names = [_name(item) for item in value]
    return list(dict.fromkeys(name for name in names if name))


def _article_objects(raw):
    try:
        stack = [json.loads(raw)]
    except (ValueError, RecursionError):
        return
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(reversed(item))
        elif isinstance(item, dict):
            kinds = item.get('@type', [])
            kinds = [kinds] if isinstance(kinds, str) else kinds
            if isinstance(kinds, list):
                for kind in kinds:
                    if isinstance(kind, str) and kind.rstrip('/').rsplit('/', 1)[-1] in ARTICLE_TYPES:
                        yield item, ARTICLE_TYPES[kind.rstrip('/').rsplit('/', 1)[-1]]
                        break
            for key in ('@graph', 'mainEntity'):
                if key in item:
                    stack.append(item[key])


class _MetadataParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.article_element = False
        self.time_dates = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.article_element = True
        if tag == 'meta':
            key = (attrs.get('property') or attrs.get('name') or attrs.get('itemprop') or '').lower()
            value = _text(attrs.get('content', ''))
            if key and value:
                self.meta.setdefault(key, []).append(value)
        if tag == 'time' and attrs.get('itemprop', '').lower() == 'datepublished':
            self.time_dates.append(attrs.get('datetime', ''))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)


def extract_website_metadata(html):
    """Extract only facts explicitly carried by page metadata/structured data."""
    if not isinstance(html, str):
        return {}
    parser = _MetadataParser()
    parser.feed(html)
    title_parser = _TitleParser()
    title_parser.feed(html)
    title_parser.close()

    result = {}
    for raw in title_parser.structured_data:
        for item, content_type in _article_objects(raw):
            result.setdefault('contentType', content_type)
            if _date(item.get('datePublished')):
                result.setdefault('publishedAt', _date(item['datePublished']))
            if _names(item.get('author')):
                result.setdefault('authors', _names(item['author']))
            publisher = _name(item.get('publisher'))
            if publisher:
                result.setdefault('publisher', publisher)

    for field, candidates in (
        ('publishedAt', ('article:published_time', 'datepublished', 'date_published',
                         'pubdate', 'publishdate')),
    ):
        if field not in result:
            for key in candidates:
                value = next((_date(v) for v in parser.meta.get(key, []) if _date(v)), None)
                if value:
                    result[field] = value
                    break
    if 'publishedAt' not in result:
        result['publishedAt'] = next((_date(v) for v in parser.time_dates if _date(v)), None)

    if 'authors' not in result:
        for key in ('author', 'article:author', 'citation_author'):
            names = _names(parser.meta.get(key, []))
            if names:
                result['authors'] = names
                break
    if 'publisher' not in result:
        for key in ('og:site_name', 'application-name'):
            names = _names(parser.meta.get(key, []))
            if names:
                result['publisher'] = names[0]
                break
    if 'contentType' not in result and (
        'article' in parser.meta.get('og:type', []) or parser.article_element
    ):
        result['contentType'] = 'article'

    return {key: value for key, value in result.items() if value is not None}


def acquire_website_metadata(url, *, html=None, title=''):
    """Return title, transient HTML and extracted metadata; no guessed source facts."""
    if html is None:
        page = fetch_website_page(url, input_title=title)
    else:
        page = resolve_website_title(html, input_title=title, url=url)
        page.update(sourceStatus='available' if html.strip() else 'PENDING_SOURCE_UNAVAILABLE',
                    html=html)
    source = page.get('html')
    return {
        'title': {key: value for key, value in page.items() if key not in {'html'}},
        'html': source,
        'metadata': extract_website_metadata(source) if source else {},
    }
