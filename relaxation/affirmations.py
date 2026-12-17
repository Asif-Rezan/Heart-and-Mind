"""Fresh, checkpointed gentle affirmations and CPU female narration."""
import hashlib,json,re
from pathlib import Path
from jsonschema import ValidationError
import numpy as np
from asmr.plan import atomic

LEGACY_MODE='gentle-evening-affirmations-v1'
MODE='gentle-evening-affirmations-v2'
HOOK_SECONDS=30
INTERVAL=10
COUNT=(1800-HOOK_SECONDS)//INTERVAL
SPEED=.90
PITCH=-1.0
MIX_FILTER='[0:a]apad[voice];[1:a][voice]amix=inputs=2:duration=first:normalize=0[mix]'

def narration_count(plan):return len(plan.get('affirmations',[]))+(1 if plan.get('hook') else 0)
def expected_starts():return list(range(HOOK_SECONDS,1800,INTERVAL))
def validate_hook(value):
 if not isinstance(value,str) or not 50<=len(value.split())<=75:raise ValueError('Opening hook must be 50-75 words for around thirty seconds')
 if re.search(r'\b(guaranteed|cure|subliminal|millionaire|manifest|perfect life)\b',value,re.I):raise ValueError('Hook must be credible without miracle promises')
 return value

def repair_hook(value,request,run,environment):
 # Three independently word-bounded sentences avoid regenerating metadata and lines.
 from lyrics_cpu import CARTOON_WORD_PATTERN
 from .planning import obj
 schema=obj(**{name:dict(type='string',pattern=CARTOON_WORD_PATTERN,maxLength=250) for name in ['recognition','reason_to_stay','invitation']})
 errors=[]
 for attempt in range(3):
  prompt=('Repair ONLY the spoken opening hook for an adult evening affirmation session with piano and rain. '
          'Return three sentences: recognition of an everyday feeling, a believable reason to stay, and a gentle invitation. '
          'Each sentence must have 18-24 words, for 54-72 words TOTAL. Use natural complete sentences, calm warm language, no pressure, cures, perfection or guaranteed results. '
          'Environment: '+environment+'. Previous short hook to expand: '+str(value)+'. Corrections: '+'; '.join(errors))
  seed=int(hashlib.sha256(f'{run}:hook:{attempt}'.encode()).hexdigest()[:8],16)%(2**31-3)
  response=request('chat/completions',dict(messages=[dict(role='user',content=prompt)],response_format=dict(type='json_schema',json_schema=dict(schema=schema)),seed=seed,max_completion_tokens=700,validation_attempts=2))
  try:
   data=json.loads(response['choices'][0]['message']['content'])
   from jsonschema import validate as check
   check(data,schema)
   hook=' '.join(data[name].strip() for name in schema['properties'])
   validate_hook(hook)
   return hook
  except (ValueError,KeyError,TypeError,ValidationError) as error:
   errors.append(str(error)[:150])
 raise ValueError('Opening hook repair exhausted: '+'; '.join(errors))

def repair_packaging(data,recent,request,run,focus):
 from .planning import obj,text
 from jsonschema import validate as check
 schema=obj(title=text(95),headline=text(28))
 for attempt in range(3):
  prompt=('Rewrite ONLY title and thumbnail headline for this evening affirmation session. '
   'Put the relevant primary search phrase (Evening Affirmations or Positive Affirmations) near the START of the title. '
   'Follow it with this episode\'s specific believable emotional benefit, then piano and rain; include 30 minutes if it fits naturally within 95 characters. '
   'Include one uppercase mood word: SOOTHING, CALM, PEACEFUL, SERENE, TRANQUIL or DREAMY, without starting every title with the same adjective. '
   'Keep the same primary affirmation phrase used in the existing description: '+data.get('description','')[:240]+'. '
   'Use natural readable wording, not a list of keywords. Never claim guaranteed sleep, cures, subliminal effects or outcomes absent from the actual script. '
   'Headline must be 2-4 words, no question mark, a specific believable emotional benefit. '
   'Explore '+focus+'. Invent different wording from ALL previous titles and headlines: '+json.dumps(recent)+
   '. Current rejected title/headline: '+json.dumps({k:data[k] for k in ('title','headline')}))
  seed=int(hashlib.sha256(f'{run}:packaging:{attempt}'.encode()).hexdigest()[:8],16)%(2**31-3)
  response=request('chat/completions',dict(messages=[dict(role='user',content=prompt)],response_format=dict(type='json_schema',json_schema=dict(schema=schema)),seed=seed,temperature=.95,max_completion_tokens=350,validation_attempts=2))
  value=json.loads(response['choices'][0]['message']['content']);check(value,schema)
  if any(clean(value['title'])==clean(old.get('title','')) or clean(value['headline'])==clean(old.get('thumbnail','')) for old in recent):continue
  if not all(re.search(r'\b'+w+r'\b',value['title'],re.I) for w in ('affirmations','piano','rain')):continue
  if not re.search(r'\b(SOOTHING|CALM|PEACEFUL|SERENE|TRANQUIL|DREAMY)\b',value['title']):continue
  if not 2<=len(value['headline'].split())<=4 or '?' in value['headline']:continue
  return dict(data,**value)
 raise ValueError('Unique affirmation packaging repair exhausted')

LABEL='SPOKEN AFFIRMATIONS'
REPO='hexgrad/Kokoro-82M'
REVISION='f3ff3571791e39611d31c381e3a41a3af07b4987'
VOICE='af_bella'
RATE=24000

def clean(text):return ' '.join(re.findall(r'[a-z]+',text.lower()))
def validate_lines(lines,previous=(),max_words=12):
 seen={clean(x) for x in previous}
 for line in lines:
  if not isinstance(line,str) or not 5<=len(line.split())<=max_words or len(line)>150:raise ValueError('Affirmations must be brief 5-12 word sentences')
  if clean(line) in seen:raise ValueError('Duplicate affirmation sentence')
  if re.search(r'\b(perfect|guaranteed|cure|cures|wealth|millionaire|manifest|subliminal|always happy|never fail)\b',line,re.I):raise ValueError('Use believable gentle wording without absolute or miracle promises')
  if not re.search(r'\b(I|my|me)\b',line,re.I):raise ValueError('Use first-person affirmations, not instructions')
  seen.add(clean(line))
 return lines

def validate(plan):
 if plan.get('affirmation_mode') not in (MODE,LEGACY_MODE) or plan.get('seconds')!=1800:raise ValueError('Expected thirty-minute spoken affirmation episode')
 rows=plan['affirmations']
 starts=expected_starts() if plan['affirmation_mode']==MODE else [4+i*45 for i in range(40)]
 if [r['start'] for r in rows]!=starts:raise ValueError('Affirmations must follow the complete episode timing without gaps or overlap')
 if plan['affirmation_mode']==MODE:validate_hook(plan.get('hook',{}).get('text'))
 validate_lines([r['text'] for r in rows],max_words=12 if plan['affirmation_mode']==MODE else 16)
 meta=plan['youtube']['snippet']
 if not re.search(r'\baffirmations?\b',meta['title'],re.I) or not re.search(r'\bpiano\b',meta['title'],re.I) or not re.search(r'\brain\b',meta['title'],re.I):raise ValueError('Title must accurately disclose affirmations, piano and rain')
 if not re.search(r'\b(voice|spoken|female|narration)\b',meta['description'][:350],re.I):raise ValueError('Description opening must disclose spoken voice')
 if not 2<=len(plan['thumbnail']['headline'].split())<=4:raise ValueError('Short affirmation thumbnail headline required')
 if '?' in plan['thumbnail']['headline']:raise ValueError('Avoid mystery thumbnail wording')
 if plan['chapters'] not in meta['description']:raise ValueError('Actual chapters required in description')
 return plan

def add_plan(out,plan):
 from .store import Store
 from lyrics_cpu import request_story
 from .planning import obj,text
 if plan.get('affirmation_mode')==MODE:return validate(plan)
 if plan.get('seconds')!=1800:raise ValueError('Affirmations require thirty-minute generation')
 out=Path(out);store=Store();run=plan['run_id'];key=f'relaxation/affirmation-drafts/{run}/script-v2.json'
 saved=store.load(key,{})
 lines=saved.get('lines',[]);validate_lines(lines)
 schema=obj(hook=text(600),thumbnail_visual=text(420),title=text(95),description=text(1400),headline=text(28),tags=dict(type='array',minItems=8,maxItems=15,items=text(45)),chapter_titles=dict(type='array',minItems=3,maxItems=3,items=text(50)),lines=dict(type='array',minItems=20,maxItems=20,items=text(150)))
 package=saved.get('package')
 history=store.load('relaxation/ideas.json',[])
 recent=[row for row in history[-20:] if row.get('run_id')!=run]
 rounds=0;stalls=0
 facets=['setting aside one unfinished task','noticing a small useful effort','allowing rest without earning it','handling an awkward conversation kindly','making room for mixed feelings','separating one mistake from personal worth','taking a manageable next step','choosing a reasonable boundary','asking for support without shame','accepting uncertainty about tomorrow','appreciating ordinary comforts','letting comparison loosen','valuing quiet personal progress','allowing plans to change','practicing patient self talk','trusting a considered choice','recovering after distraction','letting a busy mind settle','respecting personal energy limits','starting again without self blame']
 while len(lines)<COUNT:
  rounds+=1
  if rounds>48:raise ValueError(f'Affirmation repair exhausted; {len(lines)}/{COUNT} valid sentences retained')
  count=min(20,COUNT-len(lines))
  schema['properties']['lines'].update(minItems=count,maxItems=count)
  errors=[]
  # Once packaging is accepted, later batches only need new sentences.
  line_only=package is not None
  request_schema=obj(lines=schema['properties']['lines']) if line_only else schema
  for attempt in range(3):
   if line_only and attempt:
    count=min(5,COUNT-len(lines));request_schema['properties']['lines'].update(minItems=count,maxItems=count)
   focus=facets[(rounds-1+attempt*7)%len(facets)]
   creative_seed=int(hashlib.sha256(f'{run}:{len(lines)}:{rounds}:{attempt}'.encode()).hexdigest()[:8],16)%(2**31-3)
   prompt=('Write an original gentle EVENING AFFIRMATIONS package for a 30-minute video with deep warm intimate adult female spoken voice, soft piano and real recorded rain. '
    'Same nature relaxation niche and this environment: '+plan['environment']+'. Theme: believable self-kindness, letting the day settle, small progress and patience. '
    f'Return exactly {count} NEW unique first-person sentences, each 5-12 words, gentle and credible. No commands to breathe/close eyes, no guarantees, medical cures, perfection, wealth or manifestation. '
    'An affirmation starts every TEN seconds after a thirty-second opening hook; keep sentences brief enough for a natural pause and never repeat one. '
    'Write a searchable, appealing title: place the relevant primary phrase Evening Affirmations or Positive Affirmations near the START, '
    'then this episode\'s specific emotional benefit, and disclose piano and rain. Include 30 minutes when it fits naturally within 95 characters. '
    'Use one uppercase mood word (SOOTHING, CALM, PEACEFUL, SERENE, TRANQUIL or DREAMY) naturally; vary the wording across episodes. '
    'Write a unique listener-focused description of about 120-170 words, in 2-3 short paragraphs, within the schema character limit. '
    'The first sentence must naturally include the SAME primary affirmation phrase as the title, the 30-minute duration, and this episode\'s specific theme or reason to listen. '
    'Within the first two sentences explicitly disclose a warm female spoken voice with soft piano and recorded rain. '
    'Lead with the viewer\'s evening need and believable emotional benefit, not production details or a scenic inventory. '
    'Describe the actual script themes (self-kindness, small progress, patience) in natural language, with one or two relevant secondary phrases such as positive affirmations or evening relaxation. '
    'Explain briefly how to listen: a short welcome, then a new affirmation every ten seconds with pauses to reflect. '
    'Finish with one gentle theme-specific comment question and a brief invitation to subscribe to Heart and Mind for more evening affirmations. '
    'Do not stuff keywords, repeat the title verbatim, repeat the same audio-format sentence, or list unrelated use cases. '
    'No claims of curing anxiety, guaranteed sleep, healing frequencies, subliminal effects or instant transformation. '
    'Keep the title and description truthful to the accepted script and this evening unwinding format. '
    '8-15 relevant unique SEO tags, 3 different chapter titles at 00:00, 10:00 and 20:00, and an original CTR-minded 2-4 word thumbnail headline. '
    'Headline must express the specific emotional benefit of this episode and match its title and affirmation theme, not scenery/travel. Renderer adds SPOKEN AFFIRMATIONS. '
    'Write hook: 50-75 words, about thirty seconds, empathetic recognition of an everyday feeling, one believable reason to stay, and a gentle invitation into this particular session. No pressure, promises of transformation, or subscribe request. '
    'Write thumbnail_visual: an original photorealistic nature photograph from this episode environment that conveys its emotional benefit through light and place. No person, face or character. One clear focal point on the right, such as a luminous garden opening or rain-wet flower beside reflective water, and uncluttered darker left for headline text. Use rich natural greens with a warm highlight, depth and realistic detail. Avoid generic centered rivers, heavy fog and visual clutter. Choose fresh composition every episode. No text in generated art. '
    'Do not write timestamps, hashtags, sound credits or guaranteed outcomes. Avoid copying these previous episode titles: '+json.dumps([dict(title=x.get('title',''),headline=x.get('thumbnail','')) for x in recent])+
    '. Already accepted sentences (do not repeat): '+json.dumps(lines)+'. Corrections: '+'; '.join(errors))
   if line_only:
    prompt=('Write exactly '+str(count)+' new gentle first-person evening affirmations, 5-12 words each. '
     'No commands, perfection, guarantees, cures or wealth claims. Same theme: '+plan['environment']+
     '. This batch must explore '+focus+'. Use a different concrete personal observation in every sentence; vary openings rather than repeating I can let or I am allowed. '
     'Avoid these recent accepted sentences: '+json.dumps(lines[-12:])+'. Corrections: '+'; '.join(errors))
   try:
    response=request_story('chat/completions',dict(messages=[dict(role='user',content=prompt)],response_format=dict(type='json_schema',json_schema=dict(schema=request_schema)),max_completion_tokens=1200 if line_only else 3000,validation_attempts=2,seed=creative_seed,temperature=.85))
    data=json.loads(response['choices'][0]['message']['content'])
    from jsonschema import validate as check
    check(data,request_schema)
    accepted=[];rejected=[]
    for candidate in data['lines']:
     try:validate_lines([candidate],lines+accepted);accepted.append(candidate)
     except ValueError as error:rejected.append(dict(text=candidate,reason=str(error)))
    if not line_only:
     try:validate_hook(data['hook'])
     except ValueError:
      data['hook']=repair_hook(data.get('hook'),request_story,run,plan['environment'])
      atomic(out/'affirmation-hook-repair.json',dict(words=len(data['hook'].split()),repaired=True))
     if len(data['thumbnail_visual'].split())<15:raise ValueError('Relevant emotional thumbnail scene required')
     if not all(re.search(r'\b'+w+r'\b',data['title'],re.I) for w in ['affirmations','piano','rain']):raise ValueError('Title needs affirmations, piano and rain')
     if not re.search(r'\b(voice|spoken|female|narration)\b',data['description'][:350],re.I):raise ValueError('Description needs spoken voice disclosure')
     if not 2<=len(data['headline'].split())<=4 or '?' in data['headline']:raise ValueError('Use 2-4 word truthful headline')
     if any(clean(data['title'])==clean(old.get('title','')) or clean(data['headline'])==clean(old.get('thumbnail','')) for old in recent):
      data=repair_packaging(data,recent,request_story,run,focus)
     if len({clean(t) for t in data['chapter_titles']})!=3:raise ValueError('Distinct chapter titles required')
     if len(set(t.lower() for t in data['tags']))!=len(data['tags']) or len(','.join(data['tags']))>450:raise ValueError('Invalid tag budget')
     if not re.search(r'\b(SOOTHING|CALM|PEACEFUL|SERENE|TRANQUIL|DREAMY)\b',data['title']):raise ValueError('Title needs one uppercase mood word')
    if not accepted:raise ValueError('No valid new sentences: '+'; '.join(x['reason'] for x in rejected))
    if rejected:
     atomic(out/'affirmation-planning-diagnostics.json',dict(accepted=len(lines)+len(accepted),rejected=rejected,round=rounds))
     print(json.dumps(dict(stage='affirmation_repair',accepted=len(accepted),rejected=len(rejected),reasons=sorted(set(x['reason'] for x in rejected)))),flush=True)
    break
   except (ValueError,KeyError,TypeError,ValidationError) as error:
    errors.append(str(error)[:180]);atomic(out/'affirmation-planning-diagnostics.json',dict(accepted=len(lines),attempt=attempt+1,reasons=errors))
  else:
   stalls+=1
   if not line_only or stalls>=4:raise ValueError('Affirmation generation failed: '+'; '.join(errors)+'; accepted sentences retained')
   print(json.dumps(dict(stage='affirmation_topic_retry',accepted=len(lines),next_focus=facets[rounds%len(facets)],stalled_batches=stalls)),flush=True)
   continue
  stalls=0
  package=package or data;lines.extend(accepted);store.save(key,dict(lines=lines,package=package));print(json.dumps(dict(stage='affirmation_script',accepted=len(lines))),flush=True)
 plan.update(affirmation_mode=MODE,hook=dict(start=0,seconds=HOOK_SECONDS,text=package['hook']),affirmations=[dict(start=HOOK_SECONDS+i*INTERVAL,text=line) for i,line in enumerate(lines)],voice=dict(model=REPO,revision=REVISION,voice=VOICE,speed=SPEED,pitch_semitones=PITCH,gender='female',style='deep warm intimate reassuring'))
 title=package['title']
 if not re.search(r'\b(SOOTHING|CALM|PEACEFUL|SERENE|TRANQUIL|DREAMY)\b',title):title='SOOTHING '+title
 if len(title)>95:raise ValueError('Affirmation title exceeds budget')
 plan['title']=title;plan['thumbnail'].update(headline=package['headline'].upper(),audio_label=LABEL,visual_prompt=package['thumbnail_visual'],visual_style='nature-benefit-v3',source='thumbnail-source.png')
 plan['chapter_titles']=package['chapter_titles']
 from .production import chapter_text
 plan['chapters']=chapter_text(plan['chapter_titles'],1800)
 plan['description']=package['description'].strip()+'\n\nChapters\n'+plan['chapters']+'\n\n#positiveaffirmations #eveningaffirmations #pianomusic #rainsounds\n\n'+plan['sound_credit']
 plan['tags']=package['tags'];plan['youtube']['snippet'].update(title=title,description=plan['description'],tags=plan['tags'])
 validate(plan);atomic(out/'plan.json',plan);atomic(out/'metadata.json',plan['youtube'])
 store.save(f'relaxation/production-drafts/{run}/plan.json',plan)
 history=store.load('relaxation/ideas.json',[])
 for entry in history:
  if entry.get('run_id')==run:entry.update(title=title,thumbnail=plan['thumbnail']['headline'])
 store.save('relaxation/ideas.json',history)
 return plan

def voice_engine():
 from huggingface_hub import snapshot_download
 from kokoro import KModel,KPipeline
 import torch
 torch.set_num_threads(3)
 for attempt in range(3):
  try:
   folder=Path(snapshot_download(REPO,revision=REVISION,allow_patterns=['config.json','kokoro-v1_0.pth',f'voices/{VOICE}.pt'],token=False,max_workers=2));break
  except (OSError,RuntimeError):
   if attempt==2:raise
   import time
   time.sleep(5*(attempt+1))
 model=KModel(repo_id=REPO,config=str(folder/'config.json'),model=str(folder/'kokoro-v1_0.pth')).to('cpu').eval()
 pipeline=KPipeline(lang_code='a',repo_id=REPO,model=model,device='cpu')
 def speak(text):
  with torch.inference_mode():chunks=[r.audio.detach().cpu().numpy() for r in pipeline(text,voice=str(folder/f'voices/{VOICE}.pt'),speed=SPEED)]
  if not chunks:raise ValueError('Voice model returned empty speech')
  audio=np.concatenate(chunks).astype('float32')
  # Gentle pitch shift with tempo compensation; avoid a noticeably slowed voice.
  import subprocess
  factor=2**(PITCH/12)
  result=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(RATE),'-ac','1','-i','pipe:0','-af',f'asetrate={RATE*factor:.4f},aresample={RATE},atempo={1/factor:.6f}','-f','f32le','pipe:1'],input=audio.tobytes(),capture_output=True,check=True,timeout=90)
  return np.frombuffer(result.stdout,dtype='float32').copy()
 return speak

def fit_speech(audio,kind):
 import subprocess
 duration=len(audio)/RATE
 target=27 if kind=='hook' else 8.0
 # Short hooks keep their natural pacing; the remaining opening slot stays quiet.
 if (kind=='hook' and duration>29) or (kind!='hook' and duration>8.5):
  tempo=duration/target
  if not .70<=tempo<=1.30:raise ValueError('Speech cannot fit its slot naturally; shorten or regenerate script')
  result=subprocess.run(['ffmpeg','-v','error','-f','f32le','-ar',str(RATE),'-ac','1','-i','pipe:0','-af',f'atempo={tempo:.6f}','-f','f32le','pipe:1'],input=audio.tobytes(),capture_output=True,check=True,timeout=90)
  audio=np.frombuffer(result.stdout,dtype='float32').copy()
 return audio

def render_voice(out,speak=None):
 import soundfile as sf
 out=Path(out);plan=json.loads((out/'plan.json').read_text());validate(plan);speak=speak or voice_engine()
 target=out/'affirmation-voice.wav';partial=out/'affirmation-voice.partial.wav';receipts=[]
 # Stream sparse narration to disk; never allocate a whole long video in RAM.
 with sf.SoundFile(partial,'w',samplerate=RATE,channels=1,subtype='PCM_16') as writer:
  rows=([dict(start=0,text=plan['hook']['text'],kind='hook')]+[dict(row,kind='affirmation') for row in plan['affirmations']]) if plan.get('hook') else plan['affirmations']
  for i,row in enumerate(rows):
   max_seconds=29 if row.get('kind')=='hook' else (8.5 if plan['affirmation_mode']==MODE else 15)
   cache=out/f'affirmation-{i:03d}.wav';identity=hashlib.sha256((row['text']+REVISION+VOICE+str(SPEED)+str(PITCH)+'mix-v3-natural-hook').encode()).hexdigest();receipt=cache.with_suffix('.json')
   if cache.exists() and receipt.exists() and json.loads(receipt.read_text()).get('identity')==identity:
    audio,sr=sf.read(cache,dtype='float32')
    if sr!=RATE or audio.ndim!=1:raise ValueError('Cached speech format mismatch')
   else:
    audio=np.asarray(speak(row['text']),dtype='float32').reshape(-1)
    if len(audio)<RATE*.5 or not np.isfinite(audio).all():raise ValueError('Invalid voice output')
    if plan['affirmation_mode']==MODE:audio=fit_speech(audio,row.get('kind','affirmation'))
    if not RATE*.5<=len(audio)<=RATE*max_seconds or not np.isfinite(audio).all() or np.sqrt(np.mean(audio**2))<1e-5:raise ValueError('Invalid/silent or excessively long affirmation voice')
    gain=min(8,.18/max(float(np.sqrt(np.mean(audio**2))),1e-6));audio=audio*gain
    peak=float(np.max(np.abs(audio)))
    if peak>.8:audio*=.8/peak
    n=min(240,len(audio)//4);audio[:n]*=np.linspace(0,1,n);audio[-n:]*=np.linspace(1,0,n)
    sf.write(cache,audio,RATE,subtype='PCM_16');atomic(receipt,dict(identity=identity))
   if not RATE*.5<=len(audio)<=RATE*max_seconds or not np.isfinite(audio).all() or np.sqrt(np.mean(audio**2))<1e-5:raise ValueError('Invalid cached affirmation speech')
   start=round(row['start']*RATE)
   if writer.tell()>start:raise ValueError('Overlapping spoken affirmations')
   writer.write(np.zeros(start-writer.tell(),dtype='float32'));writer.write(audio)
   receipts.append(dict(start=row['start'],duration=len(audio)/RATE,text=row['text'],kind=row.get('kind','affirmation'),rms=float(np.sqrt(np.mean(audio**2)))))
  writer.write(np.zeros(plan['seconds']*RATE-writer.tell(),dtype='float32'))
 partial.replace(target)
 with target.open('rb') as handle:voice_hash=hashlib.file_digest(handle,'sha256').hexdigest()
 atomic(out/'affirmation-voice-report.json',dict(sha256=voice_hash,mode=plan['affirmation_mode'],voice=VOICE,model_revision=REVISION,seconds=plan['seconds'],utterances=receipts))
 print(json.dumps(dict(stage='female_affirmation_voice_ready',sentences=len(receipts))),flush=True)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['voice']);p.add_argument('--out',type=Path,default=Path('output/relaxation-production'));a=p.parse_args();render_voice(a.out)
