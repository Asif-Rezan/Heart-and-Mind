import json,tempfile,unittest
from pathlib import Path
import yaml
from PIL import Image
from relaxation.inputs import ARTIFACT_FILES,MissingInputs,check,rebuild_thumbnail
from relaxation.publication import failure_record

class PublicationInputTests(unittest.TestCase):
 def test_actual_yaml_transports_each_required_file_on_its_own_line(self):
  workflow=yaml.safe_load(Path('.github/workflows/relaxation-production.yml').read_text())
  steps=workflow['jobs']['assemble']['steps'];upload=next(s for s in steps if s.get('uses','').startswith('actions/upload-artifact'))
  self.assertEqual(upload['with']['path'].splitlines(),['output/relaxation-production/'+name for name in ARTIFACT_FILES[:3]]+['output/relaxation-production/affirmation-voice-report.json']+['output/relaxation-production/'+name for name in ARTIFACT_FILES[3:]])
  self.assertEqual(upload['with']['if-no-files-found'],'error')
  self.assertTrue(any('relaxation.inputs check' in s.get('run','') for s in steps))
 def test_missing_and_empty_file_stop_artifact_handoff(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory)
   for name in ARTIFACT_FILES:(root/name).write_bytes(b'content')
   self.assertEqual(check(root)['publication_inputs'],'verified')
   (root/'thumbnail.jpg').unlink();(root/'metadata.json').write_bytes(b'')
   with self.assertRaises(MissingInputs) as caught:check(root)
   self.assertEqual(set(caught.exception.names),{'thumbnail.jpg','metadata.json'})
   self.assertEqual(failure_record('youtube',caught.exception)['code'],'publication_inputs_incomplete')
 def test_rebuild_uses_original_selected_scene_and_headline(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);plan=dict(scenes=[{},{}],thumbnail=dict(scene_index=1,headline='PEACEFUL RAIN'))
   (root/'plan.json').write_text(json.dumps(plan));Image.new('RGB',(1024,576),(40,120,75)).save(root/'scene-01.png')
   rebuild_thumbnail(root)
   with Image.open(root/'thumbnail.jpg') as image:self.assertEqual(image.size,(1920,1080))
   design=json.loads((root/'thumbnail-design.json').read_text());self.assertEqual(design['scene_index'],1);self.assertEqual(design['headline'],'PEACEFUL RAIN')
 def test_missing_original_scene_cannot_fabricate_thumbnail(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'plan.json').write_text(json.dumps(dict(scenes=[{}],thumbnail=dict(scene_index=0,headline='RAIN'))))
   with self.assertRaises(MissingInputs):rebuild_thumbnail(root)
   self.assertFalse((root/'thumbnail.jpg').exists())
