import copy,json,shutil,subprocess,tempfile,unittest
from collections import Counter
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
from PIL import Image
from relaxation.editing import ContinuousRain,transition_frame
from relaxation.visual_briefs import apply_briefs
from relaxation.planning import generate,INITIAL_HISTORY
from relaxation.preview import seed,thumbnail
from relaxation.publication import validate
from test_relaxation_preview import package

class ContinuityTests(unittest.TestCase):
 def test_rain_is_periodic_and_moving_through_clip_boundary(self):
  rain=ContinuousRain(421)
  self.assertEqual(rain.layer(0).tobytes(),rain.layer(10).tobytes())
  frames=[np.asarray(rain.layer(t)) for t in (8,8.5,9,9.5,9.958333,10,10.041667)]
  strength=[a[:,:,3].sum() for a in frames]
  self.assertGreater(min(strength)/max(strength),.85)
  self.assertTrue(all(np.any(a!=b) for a,b in zip(frames,frames[1:])))
 def test_dissolve_uses_live_incoming_motion_and_one_unfaded_weather_layer(self):
  current=Mock();incoming=Mock();weather=Mock()
  current.frame.return_value=Image.new('RGB',(16,16),'green');incoming.frame.return_value=Image.new('RGB',(16,16),'blue')
  weather.apply.side_effect=lambda im,t:im
  for t in (8.5,9,9.5):transition_frame(current,incoming,t,'pan_left','zoom_in',weather)
  self.assertEqual([c.args[0] for c in incoming.frame.call_args_list],[-1.5,-1,-.5])
  self.assertTrue(all(c.kwargs['include_rain'] is False for c in incoming.frame.call_args_list+current.frame.call_args_list))
  self.assertEqual(weather.apply.call_count,3)
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg needed')
 def test_encoded_weather_keeps_moving_on_both_sides_of_boundary(self):
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp)/'boundary.mp4';rain=ContinuousRain(421);background=Image.new('RGB',(1280,720),(25,40,35))
   proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p',str(target)],stdin=subprocess.PIPE)
   for f in range(48):proc.stdin.write(rain.apply(background,9+f/24).tobytes())
   proc.stdin.close();self.assertEqual(proc.wait(),0)
   report=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(target)]))
   self.assertEqual(int(report['streams'][0]['nb_frames']),48)
   raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(target),'-vf','scale=320:180','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
   frames=np.frombuffer(raw,dtype=np.uint8).reshape(48,180,320,3).astype(float)
   self.assertTrue(all(np.abs(frames[i]-frames[i-1]).mean()>.02 for i in range(1,48)))

class PackagingTests(unittest.TestCase):
 def test_one_hundred_prompts_cover_twenty_distinct_composition_families(self):
  scenes=[dict(view='AI-authored local detail',water_region='lower_center') for _ in range(100)];apply_briefs(scenes)
  self.assertEqual(set(Counter(s['shot_family'] for s in scenes).values()),{5})
  self.assertEqual(len({s['composition_brief'] for s in scenes}),100)
  self.assertTrue(all(s['water_region']=='none' for s in scenes if s['shot_family']=='rain_leaf_detail'))
 def test_power_word_is_enforced_and_prompt_pairs_title_with_curiosity(self):
  data=package();data['title']='Piano and Rain in a Highland Forest'
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story') as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None];ai.return_value={'choices':[{'message':{'content':json.dumps(data)}}]}
   result=generate(Path(tmp),'curiosity',seed)
   self.assertRegex(result['title'],r'\b(SOOTHING|SERENE|PEACEFUL|CALM|TRANQUIL|DREAMY)\b')
   prompt=ai.call_args.args[1]['messages'][0]['content'];self.assertIn('curiosity gap',prompt);self.assertIn('first 60 title characters',prompt)
   self.assertEqual(result['packaging_version'],2)
 def test_thumbnail_is_bounded_and_records_complementary_accent(self):
  with tempfile.TemporaryDirectory() as tmp:
   out=Path(tmp);thumbnail(out,[Image.new('RGB',(1024,576),(40,90,50))],dict(thumbnail=dict(scene_index=0,headline='BEYOND THE CANOPY')))
   audit=json.loads((out/'thumbnail-design.json').read_text());self.assertGreaterEqual(audit['font_size'],90)
   self.assertLessEqual(audit['placement'][1]+len(audit['lines'])*(audit['font_size']+25),1080)
   self.assertNotEqual(audit['accent'],[255,255,255]);self.assertLess((out/'thumbnail.jpg').stat().st_size,2000000)
 def test_incorrect_upload_disclosures_are_blocked_before_publication(self):
  meta=dict(snippet=dict(title='SOOTHING Piano and Rain',description='alex36917\n00:00 Forest',tags=['tag '+str(i) for i in range(8)],categoryId='10',defaultLanguage='en',defaultAudioLanguage='en'),status=dict(selfDeclaredMadeForKids=False,containsSyntheticMedia=True),paidProductPlacementDetails=dict(hasPaidProductPlacement=False))
  plan=dict(seconds=10800,scenes=[{}]*100,nature_backend='field_recording',chapters='00:00 Forest',packaging_version=2,youtube=meta);validate(plan,meta)
  for section,field,value in [('status','containsSyntheticMedia',False),('status','selfDeclaredMadeForKids',True),('paidProductPlacementDetails','hasPaidProductPlacement',True),('snippet','categoryId','22'),('snippet','defaultLanguage','hi')]:
   changed=copy.deepcopy(meta);changed[section][field]=value;bad=dict(plan,youtube=changed)
   with self.assertRaises(ValueError):validate(bad,changed)
