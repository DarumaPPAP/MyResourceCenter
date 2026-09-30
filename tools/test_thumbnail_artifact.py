"""Codec, publication and full-page delivery regressions (real image bytes)."""
import io
import struct
import zlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from thumbnail_artifact import validate_thumbnail_asset,write_delivery_thumbnail,stable_thumbnail_path,no_symlink_path

class ThumbnailTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
    def image(self,size=(1200,800),suffix='.webp'):
        path=self.root/('image'+suffix);Image.new('RGB',size,'white').save(path,'WEBP' if suffix=='.webp' else 'PNG');return path
    def test_valid_static_webp_and_png_with_bounded_dimensions(self):
        self.assertTrue(validate_thumbnail_asset(self.image()))
        self.assertTrue(validate_thumbnail_asset(self.image(suffix='.png')))
        self.assertFalse(validate_thumbnail_asset(self.image((1201,800))))
    def test_extension_signature_and_fully_decoded_bitstream_must_agree(self):
        source=self.image();data=source.read_bytes()
        for bad in [b'%PDF original source',data[:-1],data+b'extra',b'RIFF'+struct.pack('<I',16)+b'WEBPVP8 '+struct.pack('<I',4)+b'junk']:
            source.write_bytes(bad);self.assertFalse(validate_thumbnail_asset(source))
        png=self.root/'wrong.png';png.write_bytes(data);self.assertFalse(validate_thumbnail_asset(png))
    def test_private_metadata_and_animation_are_not_delivery_artifacts(self):
        p=self.image();data=p.read_bytes();extra=b'EXIF'+struct.pack('<I',6)+b'private'[:6]
        p.write_bytes(data[:4]+struct.pack('<I',len(data+extra)-8)+data[8:]+extra)
        self.assertFalse(validate_thumbnail_asset(p))
        p=self.root/'animated.webp';Image.new('RGB',(100,100),'white').save(p,'WEBP',save_all=True,append_images=[Image.new('RGB',(100,100),'black')],duration=100)
        self.assertFalse(validate_thumbnail_asset(p))
    def test_png_requires_decodable_static_pixels_without_private_chunks(self):
        p=self.image((100,100),'.png')
        def chunk(kind,payload):return struct.pack('>I',len(payload))+kind+payload+struct.pack('>I',zlib.crc32(kind+payload)&0xffffffff)
        data=p.read_bytes();ihdr=data[8:33]
        for payload in [b'x',zlib.compress(b'wrong scanlines'),zlib.compress(bytes(30100))+b'trailing']:
            p.write_bytes(data[:8]+ihdr+chunk(b'IDAT',payload)+chunk(b'IEND',b''))
            self.assertFalse(validate_thumbnail_asset(p))
        from PIL.PngImagePlugin import PngInfo
        metadata=PngInfo();metadata.add_text('privateSource','secretDriveId')
        Image.new('RGB',(100,100)).save(p,pnginfo=metadata)
        self.assertFalse(validate_thumbnail_asset(p))
        Image.new('RGB',(100,100),'white').save(p,save_all=True,append_images=[Image.new('RGB',(100,100),'black')])
        self.assertFalse(validate_thumbnail_asset(p))
        p=self.image((100,100),'.png')
        with patch.dict('sys.modules',{'PIL':None}):self.assertTrue(validate_thumbnail_asset(p))

    def test_missing_decoder_fails_closed_for_webp(self):
        p=self.image()
        with patch.dict('sys.modules',{'PIL':None}):self.assertFalse(validate_thumbnail_asset(p))
    def test_full_page_delivery_preserves_aspect_and_all_four_corners(self):
        p=self.image((1600,800),'.png');before=p.read_bytes()
        with Image.open(p) as image:
            for x,y,color in [(0,0,'red'),(1500,0,'blue'),(0,700,'green'),(1500,700,'black')]:
                image.paste(color,(x,y,x+100,y+100))
            image.save(p)
        before=p.read_bytes();result=write_delivery_thumbnail(p,self.root/'out','DOC-A')
        with Image.open(self.root/'out'/Path(result).name) as image:
            self.assertEqual(image.size,(1200,600))
            self.assertGreater(image.getpixel((20,20))[0],200)
            self.assertGreater(image.getpixel((1180,20))[2],200)
            self.assertGreater(image.getpixel((20,580))[1],70)
            self.assertLess(max(image.getpixel((1180,580))),30)
        self.assertEqual(p.read_bytes(),before)
    def test_codec_absent_keeps_valid_lossless_png_instead_of_fake_webp(self):
        p=self.image(suffix='.png')
        with patch.dict('sys.modules',{'PIL':None}):result=write_delivery_thumbnail(p,self.root/'out','DOC-A')
        self.assertTrue(result.endswith('.png'));self.assertTrue(validate_thumbnail_asset(self.root/'out'/Path(result).name))
    def test_no_symlink_or_nonstable_paths(self):
        p=self.image();link=self.root/'link.webp';link.symlink_to(p)
        self.assertFalse(validate_thumbnail_asset(link));self.assertFalse(no_symlink_path(link,self.root))
        folder=self.root/'linkdir';folder.symlink_to(self.root,target_is_directory=True)
        self.assertFalse(no_symlink_path(folder/p.name,self.root))
        for bad in ['../DOC-A.webp','assets/generated/documents/DOC-B.webp','https://example.com/DOC-A.webp','assets/generated/documents/DOC-A.jpg']:
            self.assertFalse(stable_thumbnail_path(bad,'DOC-A'))
        self.assertTrue(stable_thumbnail_path('assets/generated/documents/DOC-A.webp','DOC-A'))
    def test_file_size_is_bounded(self):
        p=self.image();p.write_bytes(p.read_bytes()+b'0'*(4*1024*1024));self.assertFalse(validate_thumbnail_asset(p))

if __name__=='__main__':unittest.main()
