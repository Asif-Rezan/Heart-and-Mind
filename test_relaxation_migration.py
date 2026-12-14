import hashlib,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import yaml
from relaxation import publication as pub
from relaxation.store import Store
from english_song.publication import SongStore

class MigrationTests(unittest.TestCase):
 def test_same_project_storage_and_only_new_daily_generation(self):
  self.assertIs(Store,SongStore)
  new=yaml.safe_load(Path('.github/workflows/relaxation-production.yml').read_text())
  old=yaml.safe_load(Path('.github/workflows/music.yml').read_text())
  events=new.get('on',new.get(True));old_events=old.get('on',old.get(True))
  self.assertEqual(events['schedule'],[{'cron':'0 18 * * *'},{'cron':'17,47 18 * * *'},{'cron':'17 19 * * *'},{'cron':'37 22 * * *'},{'cron':'37 0 * * *'}])
  from datetime import datetime,timezone
  from zoneinfo import ZoneInfo
  minute,hour,*daily=events['schedule'][0]['cron'].split()
  local=datetime(2026,12,1,int(hour),int(minute),tzinfo=timezone.utc).astimezone(ZoneInfo('Asia/Dhaka'))
  self.assertEqual((local.hour,local.minute),(0,0))
  self.assertEqual(daily,['*','*','*'])
  self.assertNotIn('schedule',old_events)
  self.assertIn("github.event_name != 'workflow_dispatch' || inputs.publish",new['env']['ENGLISH_SONG_PUBLISH_ENABLED'])
  self.assertTrue(events['workflow_dispatch']['inputs']['publish']['default'])
  self.assertIn("needs.daily-slot.outputs.run == 'true'",new['jobs']['preflight']['if'])
  self.assertEqual(new['env']['ENGLISH_SONG_FACEBOOK_ENABLED'],'false')
  self.assertEqual(new['env']['ENGLISH_SONG_CLEANUP_ENABLED'],new['env']['ENGLISH_SONG_PUBLISH_ENABLED'])
  self.assertIn('vars.FACEBOOK_PAGE_ID',new['jobs']['facebook']['env']['FACEBOOK_PAGE_ID'])
  self.assertNotIn('UCztvMrNCT34DO3DtzLPgWaw',str(new));self.assertNotIn('297892583408910',str(new))
  self.assertEqual(new['jobs']['images']['strategy']['max-parallel'],20)
  self.assertEqual(new['jobs']['images']['strategy']['matrix']['shard'],list(range(20)))
  self.assertEqual(new['jobs']['cleanup']['needs'],['daily-slot','youtube','facebook'])
  self.assertIn("needs.youtube.result == 'success'",new['jobs']['cleanup']['if'])
 def test_original_flags_keep_preview_nonpublishing(self):
  with patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'false','ENGLISH_SONG_DRIVE_BACKUP':'false','PUBLISH_ENABLED':'true'}),patch.object(pub,'Store',side_effect=AssertionError('cloud write')):
   self.assertEqual(pub.run('youtube','123',Path('/unused')),{'disabled':True})
   self.assertEqual(pub.run('cleanup','123',Path('/unused')),{'disabled':True})
 def state(self):
  return dict(backup_complete=True,youtube=dict(phase='published',video_id='yt-id',thumbnail_uploaded=True,upload_body={}),facebook_required=False,facebook={},media=[],deleted=[])
 def test_cleanup_preserves_other_files_and_rechecks_both_platforms(self):
  state=self.state();state['facebook_required']=True;state['facebook']={'video_id':'fb-id'}
  client=Mock();client.videos().list().execute.return_value={'items':[{'id':'yt-id'}]};store=Mock()
  with patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true','ENGLISH_SONG_CLEANUP_ENABLED':'true','ENGLISH_SONG_FACEBOOK_ENABLED':'false','EXPECTED_CHANNEL_ID':'heart','FACEBOOK_PAGE_ID':'123','FACEBOOK_PAGE_ACCESS_TOKEN':'configured'}),patch('pipeline.youtube_client',return_value=client),patch('upload_settings.verified_phase',return_value='published'),patch('facebook_publish.PAGE_ID','123'),patch('facebook_publish.Facebook'),patch('facebook_publish.verify_remote',return_value=False):
   with self.assertRaisesRegex(ValueError,'Facebook'):pub.cleanup(Path('/unused'),'123',store,state,Mock())
  store.client.files().delete.assert_not_called()
 def test_cleanup_is_exact_and_idempotent(self):
  state=self.state();key=pub.base('123')+'/video.mp4';state['media']=[dict(name='video.mp4',key=key,id='own-file',size=100,md5='verified')]
  store=Mock();store.folder='own-folder';store.client.files().get().execute.return_value=dict(id='own-file',name=key.replace('/','__'),parents=['own-folder'],mimeType='video/mp4',size='100',md5Checksum='verified',appProperties={'workflow_key':hashlib.sha256(key.encode()).hexdigest()})
  client=Mock();client.videos().list().execute.return_value={'items':[{'id':'yt-id'}]}
  with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true','ENGLISH_SONG_CLEANUP_ENABLED':'true','EXPECTED_CHANNEL_ID':'heart'}),patch('pipeline.youtube_client',return_value=client),patch('upload_settings.verified_phase',return_value='published'):
   for _ in range(2):pub.cleanup(Path(tmp),'123',store,state,Mock())
   report=json.loads((Path(tmp)/'cleanup-report.json').read_text());self.assertEqual(report['reclaimed_bytes'],100)
  store.client.files().delete.assert_called_once_with(fileId='own-file');store.check_private.assert_called_once_with('own-file')
 def test_instrumental_mode_reaches_actual_music_worker(self):
  import music_cpu,types
  from contextlib import nullcontext
  with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'REFERENCE_AUDIO_PATH':''}):
   root=Path(tmp);raw=root/'native.wav';raw.write_bytes(b'fixture')
   torch=Mock();torch.inference_mode.return_value=nullcontext()
   handler=Mock();handler.initialize_service.return_value=('ok',True);handler.device='cpu'
   params=Mock();infer=Mock(return_value=types.SimpleNamespace(success=True,audios=[dict(path=str(raw))]))
   request=dict(_segment=True,prompt='Sparse felt piano',lyrics='[Instrumental]',duration=24,bpm=60,language='en',instrumental=True)
   with patch.object(music_cpu,'checkpoints'),patch.object(music_cpu,'runtime',return_value=(torch,Mock(return_value=handler),params,Mock(),infer)),patch.object(music_cpu,'generation_progress',return_value=nullcontext()),patch('pipeline.duration',return_value=24):
    music_cpu.synthesize(request,root/'music.wav',root/'source',root/'weights')
   self.assertTrue(params.call_args.kwargs['instrumental']);self.assertEqual(params.call_args.kwargs['lyrics'],'[Instrumental]')
 def test_ambiguous_upload_stops_before_new_backup_or_upload(self):
  store=Mock();store.load.return_value=dict(youtube=dict(upload_started=True))
  with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true'}),patch.object(pub,'Store',return_value=store):
   with self.assertRaisesRegex(ValueError,'Ambiguous'):pub.run('youtube','123',Path(tmp))
  store.upload.assert_not_called()
 def test_invalid_identity_rejected(self):
  with self.assertRaises(ValueError):pub.base('../unsafe')
