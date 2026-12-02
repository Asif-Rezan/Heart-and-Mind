import copy,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
from relaxation import affirmations as a
from relaxation.production import build_timeline,chapter_text

WORDS='patience kindness calm rest progress effort gentleness hope space comfort care steadiness balance warmth quiet courage ease acceptance gratitude trust softness strength clarity peace attention openness learning renewal flexibility presence tenderness honesty focus breathing stillness growth understanding dignity light perspective'.split()
def lines():return ['I can welcome a little more '+word+' today.' for word in WORDS]
def plan():
 return dict(title='Gentle Evening Affirmations with SOOTHING Piano & Rain',run_id='123',seconds=1800,scenes=[{} for _ in range(100)],environment='Rainy tropical garden',idea='Evening piano and rain',affirmation_mode=a.MODE,affirmations=[dict(start=4+i*45,text=line) for i,line in enumerate(lines())],thumbnail=dict(scene_index=0,headline='LET TODAY GO',audio_label=a.LABEL),chapters='00:00 Gentle Evening\n10:00 Quiet Confidence\n20:00 Kindness for Tomorrow',chapter_titles=['Gentle Evening','Quiet Confidence','Kindness for Tomorrow'],sound_credit='Rain by alex36917 CC BY 4.0',nature_backend='field_recording',youtube=dict(snippet=dict(title='Gentle Evening Affirmations with SOOTHING Piano & Rain',description='Warm female spoken voice, gentle piano and recorded rain.\n00:00 Gentle Evening\n10:00 Quiet Confidence\n20:00 Kindness for Tomorrow\nalex36917',tags=['evening affirmations','positive affirmations','gentle piano','recorded rain','spoken affirmations','female voice','evening unwinding','nature relaxation'],categoryId='10',defaultLanguage='en',defaultAudioLanguage='en'),status=dict(selfDeclaredMadeForKids=False,containsSyntheticMedia=True),paidProductPlacementDetails=dict(hasPaidProductPlacement=False)))

class AffirmationTests(unittest.TestCase):
 def test_forty_unique_believable_lines_span_thirty_minutes(self):
  p=plan();a.validate(p);self.assertEqual(len(lines()),40)
  rows=build_timeline(100,1800,7);self.assertEqual(len(rows),180);self.assertTrue(all(x['image']!=y['image'] for x,y in zip(rows,rows[1:])))
  self.assertEqual(chapter_text(p['chapter_titles'],1800),'00:00 Gentle Evening\n10:00 Quiet Confidence\n20:00 Kindness for Tomorrow')
 def test_duplicates_absolute_promises_and_missing_disclosure_rejected(self):
  for bad in [lines()+[lines()[0]],['Everything in my life is perfect today.'],['Take a deep breath and close your eyes.']]:
   with self.assertRaises(ValueError):a.validate_lines(bad)
  p=plan();p['youtube']['snippet']['description']='Piano only'
  with self.assertRaises(ValueError):a.validate(p)
 def test_ai_scripts_metadata_and_durable_batches(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  store=Mock();saved={};store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default));store.save.side_effect=lambda key,value:saved.update({key:copy.deepcopy(value)})
  def reply(values):return {'choices':[{'message':{'content':json.dumps(dict(title=plan()['youtube']['snippet']['title'],description='Warm female spoken voice with gentle piano and recorded rain for evening unwinding.',headline='LET TODAY GO',tags=plan()['youtube']['snippet']['tags'],chapter_titles=plan()['chapter_titles'],lines=values))}}]}
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=[reply(lines()[:20]),{'choices':[{'message':{'content':json.dumps(dict(lines=lines()[20:]))}}]}]) as ai:
   result=a.add_plan(Path(directory),original)
   self.assertEqual(ai.call_count,2);self.assertEqual(result['idea'],'Evening piano and rain');self.assertEqual(len(result['affirmations']),40)
   self.assertIn('10:00',result['youtube']['snippet']['description']);self.assertEqual(result['thumbnail']['audio_label'],a.LABEL)
   self.assertEqual(saved['relaxation/affirmation-drafts/123/script.json']['lines'],lines())
 def test_invalid_sentence_is_repaired_without_discarding_valid_batch(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  store=Mock();saved={};store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default));store.save.side_effect=lambda key,value:saved.update({key:copy.deepcopy(value)})
  def reply(values):
   p=plan();return {'choices':[{'message':{'content':json.dumps(dict(title=p['title'],description='Warm female spoken voice with piano and recorded rain.',headline='LET TODAY GO',tags=p['youtube']['snippet']['tags'],chapter_titles=p['chapter_titles'],lines=values))}}]}
  responses=[reply(lines()[:19]+['Everything in my life is perfect today.'])]+[{'choices':[{'message':{'content':json.dumps(dict(lines=values))}}]} for values in [lines()[19:39],lines()[39:]]]
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=responses) as ai:
   result=a.add_plan(Path(directory),original)
   self.assertEqual([r['text'] for r in result['affirmations']],lines());self.assertEqual(ai.call_count,3)
   schema=ai.call_args.kwargs if ai.call_args.kwargs else ai.call_args.args[1]
   diagnostic=json.loads((Path(directory)/'affirmation-planning-diagnostics.json').read_text())
   self.assertIn('miracle promises',diagnostic['rejected'][0]['reason'])
 def test_publication_requires_valid_spoken_plan_for_thirty_minutes(self):
  from relaxation.publication import validate
  p=plan();validate(p,p['youtube']);p['affirmations']=p['affirmations'][:2]
  with self.assertRaises(ValueError):validate(p,p['youtube'])
 def test_voice_is_sparse_full_duration_and_resumable(self):
  import soundfile as sf
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'plan.json').write_text(json.dumps(plan()));speak=Mock(side_effect=lambda text:np.sin(np.arange(a.RATE)*.1).astype('float32')*.1)
   a.render_voice(root,speak);self.assertEqual(speak.call_count,40)
   with sf.SoundFile(root/'affirmation-voice.wav') as audio:
    self.assertEqual(audio.frames,a.RATE*1800);self.assertEqual(audio.channels,1)
    audio.seek(a.RATE*4);self.assertGreater(np.max(np.abs(audio.read(a.RATE))),.01)
    audio.seek(a.RATE*20);self.assertEqual(np.max(np.abs(audio.read(a.RATE))),0)
   a.render_voice(root,Mock(side_effect=AssertionError('must reuse unchanged clips')))
 def test_silent_voice_never_falls_back_to_instrumental(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'plan.json').write_text(json.dumps(plan()))
   with self.assertRaises(ValueError):a.render_voice(root,lambda text:np.zeros(a.RATE))
   self.assertFalse((root/'affirmation-voice.wav').exists())
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
 def test_actual_ducking_filter_encodes_finite_stereo_audio(self):
  import soundfile as sf
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);sr=24000;t=np.arange(sr*4)/sr
   voice=np.zeros(sr*4,dtype='float32');voice[sr:2*sr]=.1*np.sin(2*np.pi*250*t[:sr]);sf.write(root/'voice.wav',voice,sr)
   sf.write(root/'bed.wav',np.column_stack([.04*np.sin(2*np.pi*110*t)]*2),sr)
   duck='[0:a]asplit=2[vkey][voice];[vkey]apad[key];[1:a][key]sidechaincompress=threshold=0.015:ratio=4:attack=80:release=900[bed];[bed][voice]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.89:level=false[mix]'
   subprocess.run(['ffmpeg','-v','error','-y','-i',str(root/'voice.wav'),'-i',str(root/'bed.wav'),'-filter_complex',duck,'-map','[mix]','-t','4','-ar','48000','-ac','2',str(root/'mixed.wav')],check=True,timeout=20)
   mixed,rate=sf.read(root/'mixed.wav');self.assertEqual(rate,48000);self.assertEqual(mixed.shape,(192000,2));self.assertTrue(np.isfinite(mixed).all())
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
 def test_actual_audio_worker_finishes_narration_receipt(self):
  import hashlib,soundfile as sf
  from relaxation.production import audio_worker
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);sr=24000;t=np.arange(sr*4)/sr
   stereo=np.column_stack([.04*np.sin(2*np.pi*110*t)]*2)
   for name in ['music-original.wav','rain-original.wav']:sf.write(root/name,stereo,sr)
   voice=root/'affirmation-voice.wav';sf.write(voice,.1*np.sin(2*np.pi*250*t),sr)
   (root/'plan.json').write_text(json.dumps(dict(seconds=6,affirmation_mode=a.MODE,nature_backend='field_recording')))
   (root/'affirmation-voice-report.json').write_text(json.dumps(dict(sha256=hashlib.sha256(voice.read_bytes()).hexdigest(),utterances=[{}]*40)))
   with patch('relaxation.preview.mixed_audio'):audio_worker(root)
   receipt=json.loads((root/'affirmation-mix-report.json').read_text())
   self.assertEqual(receipt['audio_sha256'],hashlib.sha256((root/'production-audio.m4a').read_bytes()).hexdigest())
   self.assertTrue(receipt['ducked']);self.assertEqual(receipt['utterances'],40)
 def test_workflow_wires_voice_to_audio_and_uses_thirty_minutes(self):
  import yaml
  workflow=yaml.safe_load(Path('.github/workflows/relaxation-production.yml').read_text())
  for name in ['audio','assemble']:
   self.assertTrue(any('pip install -r requirements-relaxation-render.txt' in step.get('run','') for step in workflow['jobs'][name]['steps']))
  self.assertIn('jsonschema',Path('requirements-relaxation-render.txt').read_text())
  self.assertIn('voice',workflow['jobs']['audio']['needs']);self.assertTrue(any('--seconds 1800' in s.get('run','') for s in workflow['jobs']['plan']['steps']))
  self.assertTrue(any(s.get('with',{}).get('name')=='long-voice' for s in workflow['jobs']['audio']['steps']))
 def test_thirty_minute_assembly_uses_correct_duration_frames_and_chapters(self):
  import hashlib
  from PIL import Image
  from relaxation.production import assemble
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);p=plan();p['timeline']=build_timeline(100,1800,7);(root/'plan.json').write_text(json.dumps(p));(root/'production-audio.m4a').write_bytes(b'audio')
   (root/'affirmation-mix-report.json').write_text(json.dumps(dict(audio_sha256=hashlib.sha256(b'audio').hexdigest(),utterances=40,ducked=True)))
   for i in range(100):Image.new('RGB',(1,1)).save(root/f'scene-{i:02d}.png')
   for row in p['timeline']:(root/f"clip-{row['image']:02d}-{row['variant']}.mp4").write_bytes(b'clip')
   probe=json.dumps(dict(format=dict(duration='1800'),streams=[dict(codec_type='video',nb_frames='43200')],chapters=[{},{},{}])).encode()
   def encode(cmd,**kwargs):Path(cmd[-1]).write_bytes(b'final-video')
   with patch('relaxation.production.subprocess.run',side_effect=encode) as run,patch('relaxation.production.subprocess.check_output',return_value=probe),patch('relaxation.production.thumbnail'):
    assemble(root)
   command=run.call_args.args[0];self.assertEqual(command[command.index('-t')+1],'1800')
   report=json.loads((root/'production-report.json').read_text());self.assertEqual(report['frames'],43200);self.assertEqual(report['chapters'],3);self.assertEqual(report['narration_utterances'],40);self.assertEqual(report['reusable_clips'],180)
 def test_thumbnail_discloses_spoken_format_and_keeps_ai_headline(self):
  from PIL import Image
  from relaxation.preview import thumbnail
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);p=plan();thumbnail(root,[Image.new('RGB',(1024,576),(30,80,55))]*100,p)
   receipt=json.loads((root/'thumbnail-design.json').read_text());self.assertEqual(receipt['audio_label'],'SPOKEN AFFIRMATIONS');self.assertEqual(receipt['headline'],'LET TODAY GO')
   self.assertLess(receipt['placement'][1]+len(receipt['lines'])*(receipt['font_size']+25),970)
 def test_new_cli_defaults_to_thirty_minutes(self):
  from relaxation.production import main
  with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'RELAXATION_AFFIRMATIONS_ENABLED':'true'}),patch('relaxation.planning.generate',return_value=plan()) as generate,patch.object(a,'add_plan',return_value=plan()) as spoken:
   main(['plan','--out',directory,'--run-id','123'])
   self.assertEqual(generate.call_args.kwargs['seconds'],1800);spoken.assert_called_once()

 def test_accepted_packaging_is_not_regenerated_for_final_sentence_repair(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  package=dict(title=plan()['title'],description='Warm female spoken voice with piano and recorded rain.',headline='A QUIETER EVENING',tags=plan()['youtube']['snippet']['tags'],chapter_titles=plan()['chapter_titles'])
  saved={'relaxation/affirmation-drafts/123/script.json':dict(lines=lines()[:36],package=package),'relaxation/ideas.json':[dict(run_id='old',title='Old title',thumbnail='LET TODAY GO')]}
  store=Mock();store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default))
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',return_value={'choices':[{'message':{'content':json.dumps(dict(lines=lines()[36:]))}}]}) as ai:
   result=a.add_plan(Path(directory),original)
  self.assertEqual(result['thumbnail']['headline'],'A QUIETER EVENING')
  self.assertEqual(len(result['affirmations']),40)
  self.assertEqual(set(ai.call_args.args[1]['response_format']['json_schema']['schema']['properties']),{'lines'})
