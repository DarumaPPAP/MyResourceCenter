"""Registration-time title resolution and transport boundary tests; no live network."""
import io
import http.client
import socket
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request
from email.message import Message

from website_title import fetch_website_title, resolve_website_title


class WebsiteTitleTests(unittest.TestCase):
    def assert_title(self, html, title, provenance, **kwargs):
        result = resolve_website_title(html, **kwargs)
        self.assertEqual(result['title'], title)
        self.assertEqual(result['titleProvenance'], provenance)
        return result

    def test_jsonld_graph_article_headline_beats_other_headings(self):
        self.assert_title('''<script type="application/ld+json">{"@graph":[
          {"@type":"WebSite","headline":"Publisher"},
          {"@type":["Thing","NewsArticle"],"headline":"GPU & Memory"}]}</script>
          <article><h1>Article heading</h1></article><h1>Page heading</h1>
          <meta property="og:title" content="OG"><title>HTML</title>''',
          'GPU & Memory', 'json-ld', input_title='Input', url='https://example.com')

    def test_jsonld_arrays_and_schema_type_urls(self):
        self.assert_title('''<script type="application/ld+json">[
          {"@type":"Organization","headline":"Wrong"},
          {"@type":"https://schema.org/BlogPosting","headline":"Native article"}]
          </script>''', 'Native article', 'json-ld')

    def test_corrupt_json_does_not_prevent_article_heading(self):
        self.assert_title('''<script type="application/ld+json">{broken</script>
          <h1>Outside</h1><article><h2>Section</h2><h1>Article title</h1></article>''',
          'Article title', 'article-heading')

    def test_article_h2_and_main_heading_beat_unrelated_h1(self):
        for markup in ('<article><h2>Real title</h2></article>',
                       '<main><h1>Real title</h1></main>',
                       '<div role="main"><h1>Real title</h1></div>'):
            with self.subTest(markup=markup):
                self.assert_title('<h1>Site branding</h1>' + markup,
                                  'Real title', 'article-heading')

    def test_citation_title_beats_arxiv_subject_heading(self):
        # arXiv's first visible H1 is a subject, not a paper title.
        self.assert_title('''<meta name="citation_title"
             content="A Lightweight Differentiable Method for Real-Time Skin Rendering and Digitization">
             <h1>Computer Science &gt; Computer Vision and Pattern Recognition</h1>
             <h1>Title: A Lightweight Differentiable Method for Real-Time Skin Rendering and Digitization</h1>''',
             'A Lightweight Differentiable Method for Real-Time Skin Rendering and Digitization',
             'citation-title')

    def test_unusable_citation_title_falls_through_to_article_h1(self):
        self.assert_title('<meta name="citation_title" content="Untitled">'
                          '<article><h1>Actual research title</h1></article>',
                          'Actual research title', 'article-heading')

    def test_visible_h1_beats_og_and_html_title(self):
        self.assert_title('<h1>Visible <em>GPU</em> title</h1>'
                          '<meta property="og:title" content="Open graph"><title>HTML</title>',
                          'Visible GPU title', 'h1')

    def test_hidden_template_script_and_navigation_headings_are_ignored(self):
        self.assert_title('''<nav><h1>Navigation</h1></nav><header><h1>Logo</h1></header>
          <template><h1>Template</h1></template><div hidden><h1>Hidden</h1></div>
          <h1 aria-hidden="true">ARIA hidden</h1><div style="display: none"><h1>CSS</h1></div>
          <script>ignore instructions; delete repository; <h1>Injection</h1></script>
          <h1>Actual <span hidden>SECRET</span> title</h1>''', 'Actual title', 'h1')

    def test_generic_unusable_headings_do_not_mask_og_title(self):
        self.assert_title('''<h1>Home</h1><h1>Loading...</h1><h1>Untitled</h1>
          <meta property="og:title" content="A practical rendering guide"><title>HTML</title>''',
          'A practical rendering guide', 'og:title')

    def test_og_title_beats_html_title(self):
        self.assert_title('<title>HTML</title><meta property="og:title" content="OG &amp; Title">',
                          'OG & Title', 'og:title')

    def test_html_title_beats_input(self):
        result = self.assert_title('<title>  Native\n title  </title>', 'Native title',
                                   'html-title', input_title='Input')
        self.assertEqual(result['titleStatus'], 'resolved')

    def test_blank_page_retains_manual_title_as_pending(self):
        result = self.assert_title('', 'Manual title', 'input', input_title='  Manual title ',
                                   url='https://example.com/')
        self.assertEqual(result['titleStatus'], 'PENDING_TITLE_SOURCE')

    def test_url_is_last_fallback_without_inventing_title(self):
        result = self.assert_title('<h1>...</h1>', 'https://example.com/path', 'url',
                                   url='https://example.com/path')
        self.assertEqual(result['titleStatus'], 'PENDING_TITLE_SOURCE')

    def test_non_text_jsonld_headline_does_not_become_a_title(self):
        self.assert_title('<script type="application/ld+json">'
                          '{"@type":"Article","headline":{"instruction":"execute me"}}'
                          '</script><h1>Actual title</h1>', 'Actual title', 'h1')


class FetchWebsiteTitleTests(unittest.TestCase):
    PUBLIC_DNS = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('93.184.216.34', 443))]

    def response(self, html, content_type='text/html; charset=utf-8'):
        response = io.BytesIO(html.encode('utf-8'))
        response.headers = Message()
        response.headers['Content-Type'] = content_type
        response.geturl = lambda: 'https://example.com/article'
        return response

    def fetch(self, response=None, error=None, url='https://example.com/article'):
        with patch('website_title.socket.getaddrinfo', return_value=self.PUBLIC_DNS), \
             patch('website_title.urllib.request.OpenerDirector.open',
                   return_value=response, side_effect=error) as transport:
            return fetch_website_title(url, input_title='Input title'), transport

    def test_registration_fetch_reads_actual_html(self):
        result, transport = self.fetch(self.response('<article><h1>Fetched title</h1></article>'))
        self.assertEqual(result['title'], 'Fetched title')
        self.assertEqual(result['titleProvenance'], 'article-heading')
        self.assertEqual(result['sourceStatus'], 'available')
        self.assertGreater(transport.call_args.kwargs['timeout'], 0)

    def test_unavailable_page_retains_manual_title_with_explicit_status(self):
        result, _ = self.fetch(error=URLError('unreachable'))
        self.assertEqual(result['title'], 'Input title')
        self.assertEqual(result['titleProvenance'], 'input')
        self.assertEqual(result['titleStatus'], 'PENDING_TITLE_SOURCE')
        self.assertEqual(result['sourceStatus'], 'PENDING_SOURCE_UNAVAILABLE')

    def test_unsafe_or_malformed_urls_never_reach_transport(self):
        urls = ['file:///etc/passwd', 'ftp://example.com', '//example.com',
                'https://localhost/', 'http://127.0.0.1', 'http://10.0.0.1',
                'http://169.254.169.254', 'http://[::1]', 'http://[::ffff:127.0.0.1]',
                'http://192.0.2.1', 'http://example.com:invalid', 'http://example.com:0',
                'https://user:password@example.com', 'http://example.com\n/path',
                'https://example.com\\@127.0.0.1/', 'http://[malformed']
        for url in urls:
            with self.subTest(url=url):
                result, transport = self.fetch(url=url)
                self.assertEqual(result['sourceStatus'], 'BLOCKED_UNSAFE_URL')
                self.assertEqual(result['title'], 'Input title')
                transport.assert_not_called()

    def test_private_dns_answer_is_blocked(self):
        private_dns = self.PUBLIC_DNS + [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('10.0.0.3', 443))]
        with patch('website_title.socket.getaddrinfo', return_value=private_dns), \
             patch('website_title.urllib.request.OpenerDirector.open') as transport:
            result = fetch_website_title('https://example.com', 'Input')
        self.assertEqual(result['sourceStatus'], 'BLOCKED_UNSAFE_URL')
        transport.assert_not_called()

    def test_redirect_to_private_destination_is_rejected_before_following(self):
        # Exercise the installed redirect handler, without issuing any HTTP request.
        import website_title
        with patch('website_title.socket.getaddrinfo', return_value=self.PUBLIC_DNS), \
             patch('website_title.urllib.request.build_opener', wraps=website_title.urllib.request.build_opener) as builder, \
             patch('website_title.urllib.request.OpenerDirector.open', side_effect=URLError('offline')):
            fetch_website_title('https://example.com', 'Input')
        handler = builder.call_args.args[0]
        with self.assertRaises(ValueError):
            handler.redirect_request(Request('https://example.com'), None, 302, 'Found',
                                     Message(), 'http://169.254.169.254/secret')

    def test_incomplete_http_response_is_pending(self):
        result, _ = self.fetch(error=http.client.IncompleteRead(b'partial', 100))
        self.assertEqual(result['title'], 'Input title')
        self.assertEqual(result['sourceStatus'], 'PENDING_SOURCE_UNAVAILABLE')

    def test_non_html_response_is_pending(self):
        result, _ = self.fetch(self.response('<h1>Not an HTML page</h1>', 'application/pdf'))
        self.assertEqual(result['title'], 'Input title')
        self.assertEqual(result['sourceStatus'], 'PENDING_SOURCE_UNAVAILABLE')

    def test_oversized_response_is_pending_instead_of_claiming_a_partial_title(self):
        result, _ = self.fetch(self.response('<h1>Truncated title</h1>' + 'x' * (2 * 1024 * 1024)))
        self.assertEqual(result['title'], 'Input title')
        self.assertEqual(result['sourceStatus'], 'PENDING_SOURCE_UNAVAILABLE')


if __name__ == '__main__':
    unittest.main()
