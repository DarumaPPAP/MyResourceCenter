import io
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_icon


def png_bytes(size=(32, 32)):
    stream=io.BytesIO()
    Image.new('RGBA',size,(12,34,56,180)).save(stream,'PNG')
    return stream.getvalue()


class SiteIconTests(unittest.TestCase):
    def test_icon_path_is_deterministic_and_rejects_traversal_hosts(self):
        self.assertEqual(site_icon.site_icon_path('Example.COM'),'assets/generated/site-icons/example.com.png')
        self.assertEqual(site_icon.site_icon_path('faß.de'),'assets/generated/site-icons/xn--fa-hia.de.png')
        self.assertNotEqual(site_icon.site_icon_path('2001:db8::1'),site_icon.site_icon_path('200:1db8::1'))
        self.assertNotEqual(site_icon.site_icon_path('a::b'),site_icon.site_icon_path('ip6-a--b'))
        for host in ('../secret', 'example.com/../../secret', ''):
            with self.subTest(host=host), self.assertRaises(ValueError):
                site_icon.site_icon_path(host)

    def test_existing_valid_hostname_cache_skips_network_fetch(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/site_icon.site_icon_path('example.com')
            target.parent.mkdir(parents=True);target.write_bytes(png_bytes())
            site_icon._record_provenance(root, 'example.com', 'site-provided', target.read_bytes(), 'success')
            with patch.object(site_icon,'fetch_icon_bytes',side_effect=AssertionError('cache should be reused')):
                self.assertEqual(site_icon.acquire_site_icon(root,'https://example.com/article'),'READY')

    def test_declared_cdn_icon_and_high_resolution_candidate_are_preferred(self):
        with tempfile.TemporaryDirectory() as temp:
            fetched = []

            def fetch(url):
                fetched.append(url)
                if url == 'https://bcdn.example.net/assets/favicon.ico':
                    return png_bytes((64, 64)), 'image/png'
                if url == 'https://example.com/assets/touch-icon.png':
                    return png_bytes((180, 180)), 'image/png'
                raise AssertionError(f'unexpected icon URL: {url}')

            html = ('<link rel="shortcut icon" href="https://bcdn.example.net/assets/favicon.ico">'
                    '<link rel="shortcut icon" href="/assets/touch-icon.png">'
                    '<link rel="icon" type="image/svg+xml" href="https://bcdn.example.net/favicon.svg">')
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=fetch):
                status = site_icon.acquire_site_icon(
                    Path(temp), 'https://example.com/article', html=html)

            self.assertEqual(status, 'READY')
            self.assertEqual(fetched, [
                'https://bcdn.example.net/assets/favicon.ico',
                'https://example.com/assets/touch-icon.png'])
            output = Path(temp) / site_icon.site_icon_path('example.com')
            self.assertTrue(site_icon.validate_site_icon(output))
            with Image.open(output) as image:
                self.assertEqual(image.size, (180, 180))
            self.assertEqual(
                site_icon._read_provenance(Path(temp))['hosts']['example.com']['origin'],
                'site-provided')

    def test_refresh_never_downgrades_verified_real_favicon(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = png_bytes((180, 180))
            target = root / site_icon.site_icon_path('example.com')
            target.parent.mkdir(parents=True)
            target.write_bytes(original)
            site_icon._record_provenance(root, 'example.com', 'site-provided',
                                         original, 'success')
            with patch.object(site_icon, 'fetch_icon_bytes',
                              return_value=(png_bytes((16, 16)), 'image/png')):
                self.assertEqual(site_icon.acquire_site_icon(
                    root, 'https://example.com/article', refresh=True), 'READY')
            self.assertEqual(target.read_bytes(), original)

    def test_off_host_icon_must_be_page_declared_https_not_arbitrary_link(self):
        html = ('<link rel="icon" href="http://cdn.example.net/favicon.ico">'
                '<link rel="stylesheet" href="https://cdn.example.net/icons.css">'
                '<link rel="icon" href="https://t1.daumcdn.net/favicon.png">')
        urls = site_icon._icon_urls('https://example.com/article', html, 'example.com')
        self.assertEqual(urls, [
            'https://t1.daumcdn.net/favicon.png',
            'https://example.com/favicon.ico'
        ])

    def test_malformed_page_declared_icons_are_skipped_without_aborting_batch(self):
        html = ('<link rel="icon" href="data:image/png;base64,deadbeef">'
                '<link rel="icon" href="javascript:alert(1)">'
                '<link rel="icon" href="mailto:somebody@example.com">'
                '<link rel="icon" href="https://cdn.example.net/icon.png">')
        self.assertEqual(site_icon._icon_urls(
            'https://example.com/article', html, 'example.com'), [
                'https://cdn.example.net/icon.png',
                'https://example.com/favicon.ico',
            ])

    def test_icon_download_blocks_private_declared_cdn_before_transport(self):
        with patch.object(site_icon, '_public_dns', return_value=False), \
             patch.object(site_icon, 'build_opener',
                          side_effect=AssertionError('network must not be used')):
            with self.assertRaisesRegex(ValueError, 'public same-host HTTPS'):
                site_icon.fetch_icon_bytes('https://cdn.example.net/favicon.ico')

    def test_invalid_active_oversized_and_symlink_icon_data_is_rejected_safely(self):
        for data in (b'<svg xmlns="http://www.w3.org/2000/svg"></svg>', b'<html>not an icon</html>'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                site_icon.normalize_icon_bytes(data)
        with self.assertRaises(ValueError):
            site_icon.normalize_icon_bytes(png_bytes((513, 20)))
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=root/site_icon.site_icon_path('example.com')
            target.parent.mkdir(parents=True)
            secret=root/'private.png';secret.write_bytes(png_bytes())
            target.symlink_to(secret)
            self.assertEqual(site_icon.acquire_site_icon(root,'https://example.com/article'),'PENDING_SITE_ICON')
            self.assertTrue(target.is_symlink())

    def test_fetch_failure_generates_a_tracked_fallback(self):
        with tempfile.TemporaryDirectory() as temp, \
             patch.object(site_icon,'fetch_icon_bytes',side_effect=OSError('offline')), \
             patch.object(site_icon,'fetch_service_icon_bytes',side_effect=OSError('offline')):
            root = Path(temp)
            self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')
            path = root / site_icon.site_icon_path('example.com')
            self.assertTrue(site_icon.validate_site_icon(path))
            self.assertEqual(path.read_bytes(), site_icon.generated_icon_bytes('example.com'))
            self.assertEqual(site_icon._read_provenance(root)['hosts']['example.com']['origin'], 'generated')

    def test_generated_cache_is_not_retried_implicitly_but_can_be_refreshed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')), \
                 patch.object(site_icon, 'fetch_service_icon_bytes', side_effect=OSError('offline')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=AssertionError('must not retry')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')
            with patch.object(site_icon, 'fetch_icon_bytes', return_value=(png_bytes(), 'image/png')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article', refresh=True), 'READY')
            self.assertEqual(site_icon._read_provenance(root)['hosts']['example.com']['origin'], 'site-provided')

    def test_failed_refresh_preserves_existing_site_icon(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(site_icon, 'fetch_icon_bytes', return_value=(png_bytes(), 'image/png')):
                site_icon.acquire_site_icon(root, 'https://example.com/article')
            before = (root / site_icon.site_icon_path('example.com')).read_bytes()
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article', refresh=True), 'READY')
            self.assertEqual((root / site_icon.site_icon_path('example.com')).read_bytes(), before)
            self.assertEqual(site_icon._read_provenance(root)['hosts']['example.com']['origin'], 'site-provided')

    def test_icon_audit_detects_missing_and_untracked_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / 'catalog'
            catalog.mkdir()
            (catalog / 'websites.json').write_text('{"shards":["websites-01.json"]}')
            (catalog / 'resources.json').write_text('{"shards":["resources-01.json"]}')
            (catalog / 'websites-01.json').write_text('[{"id":"RES-1","url":"https://example.com/article"}]')
            (catalog / 'resources-01.json').write_text('[{"id":"RES-1","visibility":"public-metadata"}]')
            self.assertEqual(site_icon.audit_site_icons(root)['problems'][0]['reason'], 'missing_or_invalid')
            generated = site_icon.generated_icon_bytes('example.com')
            target = root / site_icon.site_icon_path('example.com')
            target.parent.mkdir(parents=True)
            target.write_bytes(generated)
            self.assertEqual(site_icon.audit_site_icons(root)['problems'][0]['reason'], 'missing_provenance')
            site_icon._record_provenance(root, 'example.com', 'generated', generated, 'failed', 'no_acceptable_icon')
            self.assertEqual(site_icon.audit_site_icons(root)['problems'], [])
            target.write_bytes(png_bytes())
            self.assertEqual(site_icon.audit_site_icons(root)['problems'][0]['reason'], 'sha256_mismatch')

    def test_proxy_dns_fallback_allows_only_public_fqdn_hosts(self):
        with patch.object(site_icon.socket,'getaddrinfo',side_effect=socket.gaierror), patch.object(site_icon,'getproxies',return_value={'https':'proxy'}):
            self.assertTrue(site_icon._public_dns('example.com'))
            for host in ('localhost', 'service.internal', 'preview.test', 'example.local'):
                with self.subTest(host=host):
                    self.assertFalse(site_icon._public_dns(host))
            self.assertFalse(site_icon._public_dns('127.0.0.1'))
        with patch.object(site_icon.socket,'getaddrinfo',side_effect=socket.gaierror), patch.object(site_icon,'getproxies',return_value={}):
            self.assertFalse(site_icon._public_dns('example.com'))


    def test_generated_site_icon_backfill_uses_declared_link_and_upgrades(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / 'catalog'
            catalog.mkdir()
            (catalog / 'websites.json').write_text('{"shards":["websites-01.json"]}')
            (catalog / 'resources.json').write_text('{"shards":["resources-01.json"]}')
            (catalog / 'websites-01.json').write_text(
                '[{"id":"RES-1","url":"https://example.com/article"}]')
            (catalog / 'resources-01.json').write_text(
                '[{"id":"RES-1","visibility":"public-metadata"}]')
            original = site_icon.generated_icon_bytes('example.com')
            asset = root / site_icon.site_icon_path('example.com')
            asset.parent.mkdir(parents=True)
            asset.write_bytes(original)
            site_icon._record_provenance(
                root, 'example.com', 'generated', original, 'failed', 'initial-no-network')
            urls = []

            def fake_icon_fetch(url):
                urls.append(url)
                if url == 'https://example.com/assets/brand.png':
                    return png_bytes(), 'image/png'
                raise AssertionError(f'unexpected icon URL {url}')

            with patch.object(site_icon, 'fetch_icon_page_html',
                              return_value='<head><link rel="icon" href="/assets/brand.png"></head>') as html_fetch, \
                 patch.object(site_icon, 'fetch_icon_bytes', side_effect=fake_icon_fetch):
                report = site_icon.backfill_site_icons(root, refresh_generated=True, workers=2)
            self.assertEqual(report['attemptedHosts'], 1)
            self.assertEqual(report['upgradedHosts'], ['example.com'])
            self.assertEqual(report['siteProvided'], 1)
            self.assertEqual(urls, ['https://example.com/assets/brand.png'])
            self.assertEqual(html_fetch.call_count, 1)
            self.assertNotEqual(asset.read_bytes(), original)

    def test_failed_generated_refresh_keeps_original_icon_and_origin(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / 'catalog'
            catalog.mkdir()
            (catalog / 'websites.json').write_text('{"shards":["websites-01.json"]}')
            (catalog / 'resources.json').write_text('{"shards":["resources-01.json"]}')
            (catalog / 'websites-01.json').write_text(
                '[{"id":"RES-1","url":"https://example.com/article"}]')
            (catalog / 'resources-01.json').write_text(
                '[{"id":"RES-1","visibility":"public-metadata"}]')
            original = site_icon.generated_icon_bytes('example.com')
            asset = root / site_icon.site_icon_path('example.com')
            asset.parent.mkdir(parents=True)
            asset.write_bytes(original)
            site_icon._record_provenance(
                root, 'example.com', 'generated', original, 'failed', 'initial-no-network')
            with patch.object(site_icon, 'fetch_icon_page_html',
                              return_value='<link rel="icon" href="/missing.png">'), \
                 patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')), \
                 patch.object(site_icon, 'fetch_service_icon_bytes', side_effect=OSError('offline')):
                report = site_icon.backfill_site_icons(root, refresh_generated=True)
            self.assertEqual(report['attemptedHosts'], 1)
            self.assertEqual(report['upgradedHosts'], [])
            self.assertEqual(report['generated'], 1)
            self.assertEqual(asset.read_bytes(), original)

    def test_backfill_with_no_refresh_does_not_fetch_cached_icons(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / 'catalog'
            catalog.mkdir()
            (catalog / 'websites.json').write_text('{"shards":["websites-01.json"]}')
            (catalog / 'resources.json').write_text('{"shards":["resources-01.json"]}')
            (catalog / 'websites-01.json').write_text(
                '[{"id":"RES-1","url":"https://example.com/article"}]')
            (catalog / 'resources-01.json').write_text(
                '[{"id":"RES-1","visibility":"public-metadata"}]')
            asset = root / site_icon.site_icon_path('example.com')
            asset.parent.mkdir(parents=True)
            asset.write_bytes(png_bytes())
            site_icon._record_provenance(
                root, 'example.com', 'site-provided', asset.read_bytes(), 'success')
            with patch.object(site_icon, 'fetch_icon_page_html',
                              side_effect=AssertionError('must not fetch HTML')), \
                 patch.object(site_icon, 'fetch_icon_bytes',
                              side_effect=AssertionError('must not fetch icon')):
                report = site_icon.backfill_site_icons(root, refresh_generated=True)
            self.assertEqual(report['attemptedHosts'], 0)
            self.assertEqual(report['siteProvided'], 1)
            self.assertEqual(report['upgradedHosts'], [])

    def test_public_html_fetch_refuses_private_network_before_request(self):
        with patch.object(site_icon, '_public_dns', return_value=False), \
             patch.object(site_icon, 'build_opener',
                          side_effect=AssertionError('must not create network request')):
            self.assertIsNone(site_icon.fetch_icon_page_html(
                'https://example.com/article', 'example.com'))

    def test_bounded_icon_candidate_count(self):
        html = ''.join(
            f'<link rel="icon" href="/icon-{index}.png">'
            for index in range(20))
        urls = site_icon._icon_urls('https://example.com/article', html, 'example.com')
        self.assertEqual(len(urls), site_icon.MAX_ICON_CANDIDATES)
        self.assertEqual(urls[0], 'https://example.com/icon-0.png')
        self.assertEqual(urls[-1], 'https://example.com/favicon.ico')

    def test_provider_fallback_is_cached_and_not_called_on_repeat(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            calls = []

            def service(url, provider):
                calls.append((provider, url))
                return png_bytes((128 if provider == 'google-s2' else 64, 128 if provider == 'google-s2' else 64)), 'image/png'

            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')), \
                 patch.object(site_icon, 'fetch_service_icon_bytes', side_effect=service):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')
            self.assertEqual([entry[0] for entry in calls], ['google-s2', 'duckduckgo'])
            self.assertTrue(calls[0][1].startswith('https://www.google.com/s2/favicons?'))
            entry = site_icon._read_provenance(root)['hosts']['example.com']
            self.assertEqual(entry['origin'], 'provider')
            self.assertEqual(entry['lastFetch']['reason'], 'google-s2')
            with patch.object(site_icon, 'fetch_service_icon_bytes',
                              side_effect=AssertionError('provider should not be called')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')

    def test_provider_tiny_images_rejected_and_no_network_when_disabled(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')), \
                 patch.object(site_icon, 'fetch_service_icon_bytes',
                              return_value=(png_bytes((16, 16)), 'image/png')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article'), 'READY')
            self.assertEqual(site_icon._read_provenance(root)['hosts']['example.com']['origin'], 'generated')
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(site_icon, 'fetch_service_icon_bytes',
                              side_effect=AssertionError('provider must not be used')):
                self.assertEqual(site_icon.acquire_site_icon(Path(temp), 'https://example.com/article',
                                                             fetch_external=False), 'READY')

    def test_site_provided_icon_not_replaced_by_provider_even_on_refresh(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            png = png_bytes((32, 32))
            target = root / site_icon.site_icon_path('example.com')
            target.parent.mkdir(parents=True)
            target.write_bytes(png)
            site_icon._record_provenance(root, 'example.com', 'site-provided', png, 'success')
            with patch.object(site_icon, 'fetch_icon_bytes', side_effect=OSError('offline')), \
                 patch.object(site_icon, 'fetch_service_icon_bytes',
                              side_effect=AssertionError('provider must not overwrite site-provided')):
                self.assertEqual(site_icon.acquire_site_icon(root, 'https://example.com/article',
                                                             refresh=True), 'READY')
            self.assertEqual(target.read_bytes(), png)

    def test_service_redirect_rejects_arbitrary_cross_host(self):
        with patch.object(site_icon, '_public_dns', return_value=True):
            redirect = site_icon._ServiceRedirect('google-s2')
            self.assertIsNone(redirect.redirect_request(None, None, 302, 'Found', {},
                'https://example.evil/favicon.png'))
            self.assertIsNone(redirect.redirect_request(None, None, 302, 'Found', {},
                'http://t1.gstatic.com/faviconV2'))
            self.assertTrue(site_icon._service_host_allowed('google-s2', 't1.gstatic.com'))
            self.assertFalse(site_icon._service_host_allowed('duckduckgo', 't1.gstatic.com'))
            self.assertEqual(site_icon._favicon_service_urls('127.0.0.1'), [])
            self.assertEqual(site_icon._favicon_service_urls('server.internal'), [])
            self.assertEqual(site_icon._favicon_service_urls('intranet.local'), [])
            self.assertEqual(site_icon._favicon_service_urls('singlehost'), [])

    def test_backfill_rejects_unbounded_concurrency(self):
        with tempfile.TemporaryDirectory() as temp:
            for workers in (0, 9):
                with self.subTest(workers=workers), self.assertRaisesRegex(
                    ValueError, 'workers must be between'
                ):
                    site_icon.backfill_site_icons(Path(temp), workers=workers)


if __name__ == '__main__':
    unittest.main()
