import copy,json,os,shutil,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import numpy as np
from relaxation import affirmations as a
from relaxation.production import build_timeline,chapter_text

WORDS='patience kindness calm rest progress effort gentleness hope space comfort care steadiness balance warmth quiet courage ease acceptance gratitude trust softness strength clarity peace attention openness learning renewal flexibility presence tenderness honesty focus breathing stillness growth understanding dignity light perspective'.split()
HOOK='Some days leave a little more on your mind than you expected. This evening can be a place to set one small worry down. Over the next few minutes, gentle words, soft piano, and steady rain offer room for a kinder conversation with yourself. Stay for whatever feels useful, and let this first quiet moment be enough.'
VISUAL='A photorealistic calm adult woman in a modest sweater on the right, warm side lighting and rainy forest bokeh, relaxed expression, dark empty left for text.'
def lines():return [('I can welcome '+a+' and a little '+b+' today.') for a in WORDS for b in WORDS][:a.COUNT]
def plan():
 return dict(title='Gentle Evening Affirmations with SOOTHING Piano & Rain',run_id='123',seconds=1800,scenes=[{} for _ in range(100)],environment='Rainy tropical garden',idea='Evening piano and rain',affirmation_mode=a.MODE,hook=dict(start=0,seconds=30,text=HOOK),affirmations=[dict(start=30+i*10,text=line) for i,line in enumerate(lines())],thumbnail=dict(scene_index=0,headline='LET TODAY GO',audio_label=a.LABEL),chapters='00:00 Gentle Evening\n10:00 Quiet Confidence\n20:00 Kindness for Tomorrow',chapter_titles=['Gentle Evening','Quiet Confidence','Kindness for Tomorrow'],sound_credit='Rain by alex36917 CC BY 4.0',nature_backend='field_recording',youtube=dict(snippet=dict(title='Gentle Evening Affirmations with SOOTHING Piano & Rain',description='Warm female spoken voice, gentle piano and recorded rain.\n00:00 Gentle Evening\n10:00 Quiet Confidence\n20:00 Kindness for Tomorrow\nalex36917',tags=['evening affirmations','positive affirmations','gentle piano','recorded rain','spoken affirmations','female voice','evening unwinding','nature relaxation'],categoryId='10',defaultLanguage='en',defaultAudioLanguage='en'),status=dict(selfDeclaredMadeForKids=False,containsSyntheticMedia=True),paidProductPlacementDetails=dict(hasPaidProductPlacement=False)))

class AffirmationTests(unittest.TestCase):
 def test_ten_second_affirmations_follow_thirty_second_hook(self):
  p=plan();a.validate(p);self.assertEqual(len(lines()),177)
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
  def reply(values):return {'choices':[{'message':{'content':json.dumps(dict(hook=HOOK,thumbnail_visual=VISUAL,title=plan()['youtube']['snippet']['title'],description='Warm female spoken voice with gentle piano and recorded rain for evening unwinding.',headline='LET TODAY GO',tags=plan()['youtube']['snippet']['tags'],chapter_titles=plan()['chapter_titles'],lines=values))}}]}
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=[reply(lines()[:20])]+[{'choices':[{'message':{'content':json.dumps(dict(lines=lines()[i:i+20]))}}]} for i in range(20,a.COUNT,20)]) as ai:
   result=a.add_plan(Path(directory),original)
   self.assertEqual(ai.call_count,9);self.assertEqual(result['idea'],'Evening piano and rain');self.assertEqual(len(result['affirmations']),a.COUNT)
   self.assertIn('10:00',result['youtube']['snippet']['description']);self.assertEqual(result['thumbnail']['audio_label'],a.LABEL)
   self.assertEqual(saved['relaxation/affirmation-drafts/123/script-v2.json']['lines'],lines())
 def test_invalid_sentence_is_repaired_without_discarding_valid_batch(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  store=Mock();saved={};store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default));store.save.side_effect=lambda key,value:saved.update({key:copy.deepcopy(value)})
  def reply(values):
   p=plan();return {'choices':[{'message':{'content':json.dumps(dict(hook=HOOK,thumbnail_visual=VISUAL,title=p['title'],description='Warm female spoken voice with piano and recorded rain.',headline='LET TODAY GO',tags=p['youtube']['snippet']['tags'],chapter_titles=p['chapter_titles'],lines=values))}}]}
  responses=[reply(lines()[:19]+['Everything in my life is perfect today.'])]+[{'choices':[{'message':{'content':json.dumps(dict(lines=values))}}]} for values in [lines()[i:i+20] for i in range(19,a.COUNT,20)]]
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=responses) as ai:
   result=a.add_plan(Path(directory),original)
   self.assertEqual([r['text'] for r in result['affirmations']],lines());self.assertEqual(ai.call_count,9)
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
   root=Path(directory);(root/'plan.json').write_text(json.dumps(plan()));speak=Mock(side_effect=lambda text:np.sin(np.arange(a.RATE*(27 if text==HOOK else 1))*.1).astype('float32')*.1)
   a.render_voice(root,speak);self.assertEqual(speak.call_count,178)
   with sf.SoundFile(root/'affirmation-voice.wav') as audio:
    self.assertEqual(audio.frames,a.RATE*1800);self.assertEqual(audio.channels,1)
    audio.seek(a.RATE*30);self.assertGreater(np.max(np.abs(audio.read(a.RATE))),.01)
    audio.seek(a.RATE*29);self.assertEqual(np.max(np.abs(audio.read(a.RATE))),0)
   a.render_voice(root,Mock(side_effect=AssertionError('must reuse unchanged clips')))
 def test_silent_voice_never_falls_back_to_instrumental(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'plan.json').write_text(json.dumps(plan()))
   with self.assertRaises(ValueError):a.render_voice(root,lambda text:np.zeros(a.RATE))
   self.assertFalse((root/'affirmation-voice.wav').exists())
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
 def test_constant_bed_mix_preserves_background_during_speech(self):
  import soundfile as sf
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);sr=24000;t=np.arange(sr*4)/sr
   voice=np.zeros(sr*4,dtype='float32');voice[sr:2*sr]=.1*np.sin(2*np.pi*250*t[:sr]);sf.write(root/'voice.wav',voice,sr)
   sf.write(root/'bed.wav',np.column_stack([.04*np.sin(2*np.pi*110*t)]*2),sr)
   from relaxation.affirmations import MIX_FILTER
   duck=MIX_FILTER
   subprocess.run(['ffmpeg','-v','error','-y','-i',str(root/'voice.wav'),'-i',str(root/'bed.wav'),'-filter_complex',duck,'-map','[mix]','-t','4','-ar','48000','-ac','2',str(root/'mixed.wav')],check=True,timeout=20)
   mixed,rate=sf.read(root/'mixed.wav');self.assertEqual(rate,48000);self.assertEqual(mixed.shape,(192000,2));self.assertTrue(np.isfinite(mixed).all())
   def bed_level(start):
    chunk=mixed[int(start*rate):int((start+.5)*rate),0];time=np.arange(len(chunk))/rate
    return 2*abs(np.mean(chunk*np.exp(-2j*np.pi*110*time)))
   self.assertAlmostEqual(bed_level(.25),bed_level(1.25),delta=.001)
   self.assertGreater(np.sqrt(np.mean(mixed[rate:2*rate]**2)),np.sqrt(np.mean(mixed[:rate]**2))*2)
 @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
 def test_actual_audio_worker_finishes_narration_receipt(self):
  import hashlib,soundfile as sf
  from relaxation.production import audio_worker
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);sr=24000;t=np.arange(sr*4)/sr
   stereo=np.column_stack([.04*np.sin(2*np.pi*110*t)]*2)
   for name in ['music-original.wav','rain-original.wav']:sf.write(root/name,stereo,sr)
   voice=root/'affirmation-voice.wav';sf.write(voice,.1*np.sin(2*np.pi*250*t),sr)
   (root/'plan.json').write_text(json.dumps(dict(seconds=6,affirmation_mode=a.MODE,affirmations=[{}],nature_backend='field_recording')))
   (root/'affirmation-voice-report.json').write_text(json.dumps(dict(sha256=hashlib.sha256(voice.read_bytes()).hexdigest(),utterances=[dict(rms=.18)])))
   with patch('relaxation.preview.mixed_audio'):audio_worker(root)
   receipt=json.loads((root/'affirmation-mix-report.json').read_text())
   self.assertEqual(receipt['audio_sha256'],hashlib.sha256((root/'production-audio.m4a').read_bytes()).hexdigest())
   self.assertFalse(receipt['ducked']);self.assertEqual(receipt['utterances'],1)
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
   (root/'affirmation-mix-report.json').write_text(json.dumps(dict(audio_sha256=hashlib.sha256(b'audio').hexdigest(),utterances=178,ducked=False)))
   for i in range(100):Image.new('RGB',(1,1)).save(root/f'scene-{i:02d}.png')
   for row in p['timeline']:(root/f"clip-{row['image']:02d}-{row['variant']}.mp4").write_bytes(b'clip')
   probe=json.dumps(dict(format=dict(duration='1800'),streams=[dict(codec_type='video',nb_frames='43200')],chapters=[{},{},{}])).encode()
   def encode(cmd,**kwargs):Path(cmd[-1]).write_bytes(b'final-video')
   with patch('relaxation.production.subprocess.run',side_effect=encode) as run,patch('relaxation.production.subprocess.check_output',return_value=probe),patch('relaxation.production.thumbnail'):
    assemble(root)
   command=run.call_args.args[0];self.assertEqual(command[command.index('-t')+1],'1800')
   report=json.loads((root/'production-report.json').read_text());self.assertEqual(report['frames'],43200);self.assertEqual(report['chapters'],3);self.assertEqual(report['narration_utterances'],178);self.assertEqual(report['reusable_clips'],180)
 def test_thumbnail_discloses_spoken_format_and_keeps_ai_headline(self):
  from PIL import Image
  from relaxation.preview import thumbnail
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);p=plan();Image.new('RGB',(1024,576),(30,80,55)).save(root/'thumbnail-source.png');thumbnail(root,[Image.new('RGB',(1024,576),(30,80,55))]*100,p)
   receipt=json.loads((root/'thumbnail-design.json').read_text());self.assertEqual(receipt['audio_label'],'SPOKEN AFFIRMATIONS');self.assertEqual(receipt['headline'],'LET TODAY GO')
   self.assertLess(receipt['placement'][1]+len(receipt['lines'])*(receipt['font_size']+25),970)
 def test_new_cli_defaults_to_thirty_minutes(self):
  from relaxation.production import main
  with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'RELAXATION_AFFIRMATIONS_ENABLED':'true'}),patch('relaxation.planning.generate',return_value=plan()) as generate,patch.object(a,'add_plan',return_value=plan()) as spoken:
   main(['plan','--out',directory,'--run-id','123'])
   self.assertEqual(generate.call_args.kwargs['seconds'],1800);spoken.assert_called_once()

 def test_accepted_packaging_is_not_regenerated_for_final_sentence_repair(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  package=dict(hook=HOOK,thumbnail_visual=VISUAL,title=plan()['title'],description='Warm female spoken voice with piano and recorded rain.',headline='A QUIETER EVENING',tags=plan()['youtube']['snippet']['tags'],chapter_titles=plan()['chapter_titles'])
  saved={'relaxation/affirmation-drafts/123/script-v2.json':dict(lines=lines()[:-4],package=package),'relaxation/ideas.json':[dict(run_id='old',title='Old title',thumbnail='LET TODAY GO')]}
  store=Mock();store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default))
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',return_value={'choices':[{'message':{'content':json.dumps(dict(lines=lines()[-4:]))}}]}) as ai:
   result=a.add_plan(Path(directory),original)
  self.assertEqual(result['thumbnail']['headline'],'A QUIETER EVENING')
  self.assertEqual(len(result['affirmations']),a.COUNT)
  self.assertEqual(set(ai.call_args.args[1]['response_format']['json_schema']['schema']['properties']),{'lines'})

class HookTimingTests(unittest.TestCase):
 def test_missing_hook_and_old_interval_are_rejected(self):
  p=plan();p.pop('hook')
  with self.assertRaises(ValueError):a.validate(p)
  p=plan();p['affirmations'][1]['start']=75
  with self.assertRaises(ValueError):a.validate(p)
 def test_overlong_speech_never_forces_an_unnatural_speed(self):
  with self.assertRaisesRegex(ValueError,'naturally'):a.fit_speech(np.ones(a.RATE*15,dtype='float32'),'affirmation')
 def test_hook_script_is_fresh_and_believable(self):
  a.validate_hook(HOOK)
  with self.assertRaises(ValueError):a.validate_hook('Very short hook.')

class RepeatedBatchRecoveryTests(unittest.TestCase):
 def saved_context(self):
  p=plan();package=dict(title=p['title'],description='Warm female spoken voice with piano and recorded rain.',headline='A QUIETER EVENING',tags=p['youtube']['snippet']['tags'],chapter_titles=p['chapter_titles'],hook=HOOK,thumbnail_visual=VISUAL)
  saved={'relaxation/affirmation-drafts/123/script-v2.json':dict(lines=lines()[:130],package=package)}
  store=Mock();store.load.side_effect=lambda key,default:copy.deepcopy(saved.get(key,default));store.save.side_effect=lambda key,value:saved.update({key:copy.deepcopy(value)})
  p.pop('affirmation_mode');p.pop('affirmations')
  return p,store,saved
 def test_duplicate_batch_gets_smaller_fresh_seed_request_and_keeps_130_lines(self):
  original,store,saved=self.saved_context();requests=[];cursor=130
  def request(endpoint,payload):
   nonlocal cursor
   requests.append(copy.deepcopy(payload));count=payload['response_format']['json_schema']['schema']['properties']['lines']['minItems']
   values=lines()[:count] if len(requests)==1 else lines()[cursor:cursor+count]
   if len(requests)>1:cursor+=count
   return {'choices':[{'message':{'content':json.dumps(dict(lines=values))}}]}
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=request):
   result=a.add_plan(Path(directory),original)
  self.assertEqual([r['text'] for r in result['affirmations']],lines())
  self.assertEqual(requests[1]['response_format']['json_schema']['schema']['properties']['lines']['minItems'],5)
  self.assertEqual(len({r['seed'] for r in requests}),len(requests))
  self.assertNotEqual(requests[0]['messages'][0]['content'],requests[1]['messages'][0]['content'])
 def test_persistent_repetition_is_bounded_and_never_publishes_duplicates(self):
  original,store,saved=self.saved_context()
  def request(endpoint,payload):
   count=payload['response_format']['json_schema']['schema']['properties']['lines']['minItems']
   return {'choices':[{'message':{'content':json.dumps(dict(lines=lines()[:count]))}}]}
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=request) as model:
   with self.assertRaisesRegex(ValueError,'accepted sentences retained'):a.add_plan(Path(directory),original)
  self.assertEqual(model.call_count,12)
  self.assertEqual(len(saved['relaxation/affirmation-drafts/123/script-v2.json']['lines']),130)

class HookRepairTests(unittest.TestCase):
 def response(self):
  return {'choices':[{'message':{'content':json.dumps(dict(
   recognition='Some evenings leave your thoughts wandering through unfinished tasks, while a small part of you simply wants a quieter moment.',
   reason_to_stay='This session offers gentle words with piano and rain, giving you room to notice a kinder perspective on your day.',
   invitation='You can stay for the phrases that feel useful, allowing the pauses between them to become a little space for yourself.'))}}]}
 def test_short_hook_is_expanded_with_word_bounded_parts(self):
  model=Mock(return_value=self.response())
  hook=a.repair_hook('Let today settle.',model,'123','rainy garden')
  a.validate_hook(hook);self.assertEqual(model.call_count,1)
  schema=model.call_args.args[1]['response_format']['json_schema']['schema']
  from lyrics_cpu import CARTOON_WORD_PATTERN
  self.assertTrue(all(p['pattern']==CARTOON_WORD_PATTERN for p in schema['properties'].values()))
 def test_repair_is_bounded_when_model_keeps_returning_short_parts(self):
  model=Mock(return_value={'choices':[{'message':{'content':json.dumps(dict(recognition='Too short.',reason_to_stay='Too short.',invitation='Too short.'))}}]})
  with self.assertRaisesRegex(ValueError,'repair exhausted'):a.repair_hook('Short.',model,'123','garden')
  self.assertEqual(model.call_count,3)
 def test_only_hook_is_repaired_without_regenerating_valid_lines_or_metadata(self):
  original=plan();original.pop('affirmation_mode');original.pop('affirmations')
  p=plan();package=dict(hook='Let today settle.',thumbnail_visual=VISUAL,title=p['title'],description='Warm female spoken voice with piano and recorded rain.',headline='LET TODAY GO',tags=p['youtube']['snippet']['tags'],chapter_titles=p['chapter_titles'],lines=lines()[:20])
  store=Mock();store.load.side_effect=lambda key,default:copy.deepcopy(default)
  replies=[{'choices':[{'message':{'content':json.dumps(package)}}]},self.response()]+[{'choices':[{'message':{'content':json.dumps(dict(lines=lines()[i:i+20]))}}]} for i in range(20,a.COUNT,20)]
  with tempfile.TemporaryDirectory() as directory,patch('relaxation.store.Store',return_value=store),patch('lyrics_cpu.request_story',side_effect=replies) as model:
   result=a.add_plan(Path(directory),original)
   self.assertTrue((Path(directory)/'affirmation-hook-repair.json').exists())
  self.assertEqual([r['text'] for r in result['affirmations']],lines())
  self.assertEqual(result['title'],package['title']);self.assertEqual(model.call_count,10)

class NaturalHookTimingTests(unittest.TestCase):
 def test_short_hook_does_not_require_artificial_slowdown(self):
  speech=np.ones(a.RATE*15,dtype='float32')*.1
  with patch('subprocess.run',side_effect=AssertionError('No stretch needed')):
   fitted=a.fit_speech(speech,'hook')
  np.testing.assert_array_equal(fitted,speech)
 def test_excessively_long_hook_is_rejected(self):
  with self.assertRaisesRegex(ValueError,'naturally'):
   a.fit_speech(np.ones(a.RATE*45,dtype='float32'),'hook')
