import tempfile,unittest
from pathlib import Path
from relaxation.archive import pack,unpack

class ArchiveTests(unittest.TestCase):
 def test_lossless_roundtrip_and_compression(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);source=root/'video.mp4';source.write_bytes(bytes(range(256))*10000)
   archive=root/'video.mp4.zst';receipt=pack(source,archive)
   self.assertLess(receipt['size'],source.stat().st_size//10)
   restored=root/'restored.mp4';unpack(archive,restored,receipt['source_sha256'],receipt['source_size'])
   self.assertEqual(restored.read_bytes(),source.read_bytes())
 def test_wrong_checksum_preserves_existing_file(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);source=root/'source';source.write_bytes(b'video'*1000)
   archive=root/'archive';receipt=pack(source,archive);target=root/'video';target.write_bytes(b'previous')
   with self.assertRaises(ValueError):unpack(archive,target,'0'*64,receipt['source_size'])
   self.assertEqual(target.read_bytes(),b'previous');self.assertFalse((root/'video.partial').exists())
 def test_corrupt_archive_cannot_replace_video(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);archive=root/'archive';archive.write_bytes(b'broken');target=root/'video'
   with self.assertRaises(Exception):unpack(archive,target,'0'*64,1)
   self.assertFalse(target.exists());self.assertFalse((root/'video.partial').exists())

class BackupIntegrationTests(unittest.TestCase):
 def test_compressed_manifest_can_restore_original_video(self):
  from unittest.mock import Mock,patch
  from relaxation.publication import backup,restore_video,ESSENTIALS
  import json,shutil
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);source=b'original video bytes'*1000
   (root/'video.mp4').write_bytes(source);(root/'thumbnail.jpg').write_bytes(b'thumbnail')
   for name in ESSENTIALS:(root/name).write_text(json.dumps({}))
   store=Mock();store.upload.side_effect=lambda path,key:{'id':path.name};state={}
   with patch('relaxation.publication.enabled',return_value=True):backup(root,'123',{},store,state,lambda:None)
   self.assertTrue(state['backup_complete']);self.assertTrue(state['facebook_required'])
   self.assertEqual({item['name'] for item in state['media']},{'video.mp4.zst','thumbnail.jpg'})
   archive=(root/'video.mp4.zst').read_bytes();(root/'video.mp4').unlink()
   store.download.side_effect=lambda identity,path:path.write_bytes(archive)
   restore_video(root,'123',store,state)
   self.assertEqual((root/'video.mp4').read_bytes(),source)
