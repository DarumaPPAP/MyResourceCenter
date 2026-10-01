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
            with patch.object(site_icon,'fetch_icon_bytes',side_effect=AssertionError('cache should be reused')):
                self.assertEqual(site_icon.acquire_site_icon(root,'https://example.com/article'),'READY')

    def test_same_origin_icon_metadata_is_cached_as_normalized_png(self):
        with tempfile.TemporaryDirectory() as temp:
            fetched=[]
            def fetch(url):
                fetched.append(url)
                return png_bytes(), 'image/png'
            with patch.object(site_icon,'fetch_icon_bytes',side_effect=fetch):
                status=site_icon.acquire_site_icon(Path(temp),'https://example.com/article',
                    html='<link rel="icon" href="https://icons.example.net/track.svg"><link rel="icon" href="/brand.png">')
            self.assertEqual(status,'READY')
            self.assertEqual(fetched,['https://example.com/brand.png'])
            self.assertTrue(site_icon.validate_site_icon(Path(temp)/site_icon.site_icon_path('example.com')))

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

    def test_icon_acquisition_failure_is_a_pending_presentation_state(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(site_icon,'fetch_icon_bytes',side_effect=OSError('offline')):
            self.assertEqual(site_icon.acquire_site_icon(Path(temp),'https://example.com/article'),'PENDING_SITE_ICON')

    def test_proxy_dns_fallback_allows_only_public_fqdn_hosts(self):
        with patch.object(site_icon.socket,'getaddrinfo',side_effect=socket.gaierror), patch.object(site_icon,'getproxies',return_value={'https':'proxy'}):
            self.assertTrue(site_icon._public_dns('example.com'))
            for host in ('localhost', 'service.internal', 'preview.test', 'example.local'):
                with self.subTest(host=host):
                    self.assertFalse(site_icon._public_dns(host))
            self.assertFalse(site_icon._public_dns('127.0.0.1'))
        with patch.object(site_icon.socket,'getaddrinfo',side_effect=socket.gaierror), patch.object(site_icon,'getproxies',return_value={}):
            self.assertFalse(site_icon._public_dns('example.com'))


if __name__ == '__main__':
    unittest.main()
