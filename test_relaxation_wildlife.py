import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from relaxation.wildlife import REGIONS,apply_wildlife
from relaxation.visual_briefs import apply_briefs
from relaxation.planning import generate,INITIAL_HISTORY
from relaxation.preview import seed
from test_relaxation_preview import package

class WildlifeTests(unittest.TestCase):
 def test_animals_are_varied_and_scenery_only_images_remain(self):
  for region in REGIONS:
   scenes=[dict(view='AI scene',water_region='lower_center') for _ in range(100)]
   apply_briefs(scenes);apply_wildlife(scenes,region)
   animals={s['animal'] for s in scenes}
   self.assertIn('snake',animals);self.assertIn('cat',animals);self.assertIn('none',animals)
   self.assertGreaterEqual(len(animals),10)
   self.assertEqual(sum(s['animal']!='none' for s in scenes),67)
   if region[0]=='amazon':self.assertNotIn('elephant',animals)
   else:self.assertIn('elephant',animals)
   for scene in scenes:
    if scene['animal']=='cat':self.assertIn('sanctuary garden',scene['composition_brief'])
 def test_ai_prompt_and_saved_images_receive_animal_direction(self):
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story') as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None];ai.return_value={'choices':[{'message':{'content':json.dumps(package())}}]}
   result=generate(Path(tmp),'wildlife',seed)
   self.assertIn('Wildlife visual direction',ai.call_args.args[1]['messages'][0]['content'])
   self.assertTrue(any(s['animal']!='none' and s['animal_brief'] in s['prompt'] for s in result['scenes']))
   self.assertTrue(all(s['prompt'].startswith('Ultra-realistic nature photograph') for s in result['scenes']))
   self.assertIn(result['wildlife_region'],{r[0] for r in REGIONS})

class NatureBackgroundVarietyTests(unittest.TestCase):
 def test_wildlife_preserves_distinct_nature_backgrounds(self):
  scenes=[dict(view='AI scene',water_region='none') for _ in range(100)]
  apply_briefs(scenes);original=[s['composition_brief'] for s in scenes]
  apply_wildlife(scenes,REGIONS[0])
  for before,scene in zip(original,scenes):
   if scene['animal']!='cat':self.assertTrue(scene['composition_brief'].startswith(before))
  self.assertEqual(len({s['shot_family'] for s in scenes}),20)
  self.assertGreater(len({s['composition_brief'] for s in scenes}),50)
