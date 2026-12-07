import unittest
from relaxation.visual_briefs import apply_briefs
class NatureVisualTests(unittest.TestCase):
 def test_episode_seed_varies_sequence_without_losing_family_diversity(self):
  a=[dict(water_region='none') for _ in range(100)];b=[dict(water_region='none') for _ in range(100)]
  apply_briefs(a,13);apply_briefs(b,26)
  self.assertEqual(len({x['shot_family'] for x in a}),20)
  self.assertNotEqual([x['composition_brief'] for x in a],[x['composition_brief'] for x in b])
 def test_new_prompt_has_no_mandatory_portrait(self):
  from pathlib import Path
  text=Path('relaxation/affirmations.py').read_text()
  self.assertIn('No person, face or character',text)
  self.assertIn("visual_style='nature-benefit-v3'",text)
