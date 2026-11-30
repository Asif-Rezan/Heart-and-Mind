import io,json,os,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock,patch
from google.auth.exceptions import RefreshError
from relaxation import publication as pub

class PreflightTests(unittest.TestCase):
 def env(self):
  return dict(ENGLISH_SONG_PUBLISH_ENABLED='true',ENGLISH_SONG_FACEBOOK_ENABLED='true',DRIVE_TOKEN_JSON='PRIVATE_DRIVE_TOKEN',DRIVE_FOLDER_ID='private-folder',YOUTUBE_TOKEN_JSON='PRIVATE_YOUTUBE_TOKEN',EXPECTED_CHANNEL_ID='heart-channel')
 def client(self):
  client=Mock();client.channels().list().execute.return_value={'items':[{'status':{'longUploadsStatus':'allowed'}}]};return client
 def test_missing_facebook_does_not_block_youtube_and_is_reported(self):
  output=io.StringIO()
  with patch.dict(os.environ,self.env(),clear=True),patch('pipeline.youtube_client',return_value=self.client()),patch.object(pub,'Store'),redirect_stdout(output):report=pub.preflight()
  self.assertEqual(report['youtube'],'verified');self.assertEqual(report['drive'],'verified')
  self.assertTrue(report['facebook_required']);self.assertEqual(report['facebook'],'configuration_pending')
  self.assertEqual(set(report['missing']),set(pub.FACEBOOK_CONFIG))
  self.assertNotIn('PRIVATE_',output.getvalue())
 def test_all_destinations_are_verified_when_configured(self):
  env=self.env();env.update(FACEBOOK_PAGE_ACCESS_TOKEN='PRIVATE_PAGE_TOKEN',FACEBOOK_PAGE_ID='123')
  with patch.dict(os.environ,env,clear=True),patch('pipeline.youtube_client',return_value=self.client()),patch.object(pub,'Store'),patch('facebook_publish.PAGE_ID','123'),patch('facebook_publish.Facebook') as fb:
   report=pub.preflight();fb.return_value.verify_page.assert_called_once()
  self.assertEqual(report['facebook'],'verified')
 def test_facebook_stage_missing_configuration_fails_before_download_or_upload(self):
  with patch.dict(os.environ,self.env(),clear=True),patch.object(pub,'Store') as store:
   with self.assertRaises(pub.ConfigurationError) as caught:pub.run('facebook','123',Path('/unused'))
   report=pub.failure_record('facebook',caught.exception)
  store.assert_not_called();self.assertEqual(report['code'],'missing_configuration');self.assertEqual(set(report['fields']),set(pub.FACEBOOK_CONFIG))
 def test_missing_core_config_reports_every_field(self):
  with patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true'},clear=True):
   with self.assertRaises(pub.ConfigurationError) as caught:pub.preflight()
  self.assertEqual(set(caught.exception.fields),set(pub.CORE_CONFIG))
 def test_authentication_error_never_prints_credential_response(self):
  report=pub.failure_record('preflight',RefreshError('PRIVATE_TOKEN must not appear'))
  self.assertEqual(report['code'],'google_authorization_refresh_failed');self.assertNotIn('PRIVATE_TOKEN',json.dumps(report))
 def test_preflight_writes_live_check_report(self):
  with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,self.env(),clear=True),patch('pipeline.youtube_client',return_value=self.client()),patch.object(pub,'Store'):
   report=pub.run('preflight','123',Path(tmp));self.assertEqual(json.loads((Path(tmp)/'preflight-report.json').read_text()),report)

class FacebookPauseTests(unittest.TestCase):
 def test_paused_facebook_never_reads_credentials_or_drive(self):
  with patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true','ENGLISH_SONG_FACEBOOK_ENABLED':'false'},clear=True),patch.object(pub,'Store') as store,patch.object(pub,'require_config') as require:
   report=pub.run('facebook','123',Path('/unused'))
  self.assertTrue(report['disabled']);store.assert_not_called();require.assert_not_called()
 def test_new_backup_does_not_require_paused_facebook(self):
  from relaxation.publication import backup,ESSENTIALS
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'video.mp4').write_bytes(b'video'*1000);(root/'thumbnail.jpg').write_bytes(b'thumbnail')
   for name in ESSENTIALS:(root/name).write_text('{}')
   store=Mock();store.upload.side_effect=lambda path,key:{'id':path.name};state={}
   with patch.dict(os.environ,{'ENGLISH_SONG_PUBLISH_ENABLED':'true','ENGLISH_SONG_FACEBOOK_ENABLED':'false'},clear=True):backup(root,'123',{},store,state,lambda:None)
   self.assertFalse(state['facebook_required']);self.assertTrue(state['backup_complete'])
