import io,unittest
from contextlib import redirect_stdout
from unittest.mock import Mock,patch
from relaxation import publication as pub

class UploadDiagnosticTests(unittest.TestCase):
 def test_quota_error_gets_actionable_code_without_secret_text(self):
  report=pub.failure_record('youtube',RuntimeError('Free storage allowance nearly full; no paid upgrade will be requested'))
  self.assertEqual(report['code'],'drive_storage_full')
  self.assertNotIn('PRIVATE_TOKEN',str(pub.failure_record('youtube',RuntimeError('PRIVATE_TOKEN'))))
 def test_readonly_diagnostic_never_uploads_or_deletes(self):
  store=Mock();store.client.about().get().execute.return_value={'storageQuota':{'limit':str(15*1024**3),'usage':str(14*1024**3)}}
  store.load.return_value=dict(backup_complete=False,media=[],youtube={},facebook_required=True)
  with patch.object(pub,'Store',return_value=store),redirect_stdout(io.StringIO()):report=pub.diagnose('123')
  self.assertEqual(report['drive_available_bytes'],1024**3)
  self.assertFalse(report['youtube_upload_started']);self.assertFalse(report['backup_complete'])
  store.upload.assert_not_called();store.save.assert_not_called();store.client.files().delete.assert_not_called()

class MissingInputDiagnosticTests(unittest.TestCase):
 def test_known_input_name_is_actionable(self):
  error=FileNotFoundError(2,'missing','/runner/output/metadata.json')
  report=pub.failure_record('youtube',error)
  self.assertEqual(report['file'],'metadata.json');self.assertEqual(report['code'],'publication_input_missing')
 def test_arbitrary_private_path_is_not_logged(self):
  error=FileNotFoundError(2,'private details','/private/secret-token.json')
  report=pub.failure_record('youtube',error)
  self.assertEqual(report['file'],'unrecognized_input');self.assertNotIn('secret-token',str(report))
