import copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from relaxation import publication as pub

FULL='Free storage allowance nearly full; no paid upgrade will be requested'
ENV=dict(ENGLISH_SONG_PUBLISH_ENABLED='true',ENGLISH_SONG_CLEANUP_ENABLED='true',ENGLISH_SONG_FACEBOOK_ENABLED='false',RELAXATION_FACEBOOK_PAUSE_POLICY=pub.FACEBOOK_PAUSE_POLICY,EXPECTED_CHANNEL_ID='heart')
def published():return dict(backup_complete=True,cleanup_complete=False,youtube=dict(phase='published',video_id='own-yt',thumbnail_uploaded=True,upload_body={}),facebook_required=True,facebook={},media=[],deleted=[])

class QuotaRecoveryTests(unittest.TestCase):
 def test_explicit_owner_pause_migrates_old_policy_only_after_youtube_verified(self):
  state=published();client=Mock();client.videos().list().execute.return_value={'items':[{'id':'own-yt'}]};save=Mock()
  with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,ENV,clear=True),patch('pipeline.youtube_client',return_value=client),patch('upload_settings.verified_phase',return_value='published'):
   result=pub.cleanup(Path(directory),'123',Mock(),state,save)
  self.assertTrue(result['cleanup_complete']);self.assertFalse(state['facebook_required']);self.assertEqual(state['facebook_policy_change']['reason'],pub.FACEBOOK_PAUSE_POLICY);save.assert_called()
 def test_unverified_youtube_never_waives_facebook_or_deletes(self):
  state=published();store=Mock();client=Mock();client.videos().list().execute.return_value={'items':[]}
  with patch.dict(os.environ,ENV,clear=True),patch('pipeline.youtube_client',return_value=client),self.assertRaises(ValueError):pub.cleanup(Path('/unused'),'123',store,state,Mock())
  self.assertTrue(state['facebook_required']);self.assertNotIn('facebook_policy_change',state);store.client.files().delete.assert_not_called()
 def test_reconcile_visits_only_own_history_published_incomplete_cleanup(self):
  store=Mock();state=published();pending=published();pending['youtube']['phase']='processing';finished=published();finished['cleanup_complete']=True
  states={'relaxation/ideas.json':[{'run_id':'123'},{'run_id':'../../unsafe'},{'run_id':'456'},{'run_id':'789'},{'run_id':'999'},{'run_id':'123'}],pub.base('123')+'/state.json':state,pub.base('456')+'/state.json':pending,pub.base('789')+'/state.json':finished}
  store.load.side_effect=lambda key,default:states.get(key,default)
  with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,ENV,clear=True),patch.object(pub,'cleanup',return_value={'reclaimed_bytes':100}) as cleanup:
   report=pub.reconcile_published(Path(directory),store,current_episode='999')
  self.assertEqual(report['cleaned'],[dict(episode='123',reclaimed_bytes=100)]);cleanup.assert_called_once();self.assertNotIn('../',str(store.load.call_args_list))
 def test_capacity_is_rechecked_after_reconciliation_before_upload(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'video.mp4').write_bytes(b'video'*1000);(root/'thumbnail.jpg').write_bytes(b'jpg')
   for name in pub.ESSENTIALS:(root/name).write_text('{}')
   store=Mock();store.check_quota.side_effect=[RuntimeError(FULL),None];store.upload.side_effect=lambda path,key:{'id':path.name}
   with patch.dict(os.environ,ENV,clear=True),patch.object(pub,'reconcile_published') as reconcile:
    state={};pub.backup(root,'123',{},store,state,lambda:None)
   reconcile.assert_called_once_with(root,store,current_episode='123');self.assertEqual(store.check_quota.call_count,2);self.assertTrue(state['backup_complete'])
 def test_unresolved_quota_preserves_video_without_starting_upload(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'video.mp4').write_bytes(b'video'*1000);(root/'thumbnail.jpg').write_bytes(b'jpg')
   store=Mock();store.check_quota.side_effect=RuntimeError(FULL)
   with patch.dict(os.environ,ENV,clear=True),patch.object(pub,'reconcile_published'),self.assertRaisesRegex(RuntimeError,'allowance'):pub.backup(root,'123',{},store,{},lambda:None)
   store.upload.assert_not_called();self.assertEqual((root/'video.mp4').read_bytes(),b'video'*1000)
 def test_no_arbitrary_reclaim_for_quota_unknown_error(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'video.mp4').write_bytes(b'video'*1000);(root/'thumbnail.jpg').write_bytes(b'jpg');store=Mock();store.check_quota.side_effect=RuntimeError('unknown quota')
   with patch.object(pub,'reconcile_published') as reconcile,self.assertRaisesRegex(RuntimeError,'unknown quota'):pub.backup(root,'123',{},store,{},lambda:None)
   reconcile.assert_not_called();store.upload.assert_not_called()
