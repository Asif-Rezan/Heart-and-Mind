"""Fresh, checkpointed gentle affirmations and CPU female narration."""
import hashlib,json,re
from pathlib import Path
from jsonschema import ValidationError
import numpy as np
from asmr.plan import atomic

MODE='gentle-evening-affirmations-v1'
LABEL='SPOKEN AFFIRMATIONS'
REPO='hexgrad/Kokoro-82M'
REVISION='f3ff3571791e39611d31c381e3a41a3af07b4987'
VOICE='af_heart'
RATE=24000

def clean(text):return ' '.join(re.findall(r'[a-z]+',text.lower()))
def validate_lines(lines,previous=()):
 seen={clean(x) for x in previous}
 for line in lines:
  if not isinstance(line,str) or not 5<=len(line.split())<=16 or len(line)>150:raise ValueError('Affirmations must be brief 5-16 word sentences')
  if clean(line) in seen:raise ValueError('Duplicate affirmation sentence')
  if re.search(r'\b(perfect|guaranteed|cure|cures|wealth|millionaire|manifest|subliminal|always happy|never fail)\b',line,re.I):raise ValueError('Use believable gentle wording without absolute or miracle promises')
  if not re.search(r'\b(I|my|me)\b',line,re.I):raise ValueError('Use first-person affirmations, not instructions')
  seen.add(clean(line))
 return lines

def validate(plan):
 if plan.get('affirmation_mode')!=MODE or plan.get('seconds')!=1800:raise ValueError('Expected thirty-minute spoken affirmation episode')
 rows=plan['affirmations']
 if len(rows)!=40 or [r['start'] for r in rows]!=[4+i*45 for i in range(40)]:raise ValueError('Affirmations must span the full thirty-minute timeline')
 validate_lines([r['text'] for r in rows])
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
 out=Path(out);store=Store();run=plan['run_id'];key=f'relaxation/affirmation-drafts/{run}/script.json'
 saved=store.load(key,{})
 lines=saved.get('lines',[]);validate_lines(lines)
 schema=obj(title=text(95),description=text(1400),headline=text(28),tags=dict(type='array',minItems=8,maxItems=15,items=text(45)),chapter_titles=dict(type='array',minItems=3,maxItems=3,items=text(50)),lines=dict(type='array',minItems=20,maxItems=20,items=text(150)))
 package=saved.get('package')
 history=store.load('relaxation/ideas.json',[])
 recent=[row for row in history[-20:] if row.get('run_id')!=run]
 rounds=0
 while len(lines)<40:
  rounds+=1
  if rounds>8:raise ValueError(f'Affirmation repair exhausted; {len(lines)}/40 valid sentences retained')
  count=min(20,40-len(lines))
  schema['properties']['lines'].update(minItems=count,maxItems=count)
  errors=[]
  # Once packaging is accepted, later batches only need new sentences.
  line_only=package is not None
  request_schema=obj(lines=schema['properties']['lines']) if line_only else schema
  for attempt in range(3):
   prompt=('Write an original gentle EVENING AFFIRMATIONS package for a 30-minute video with warm natural female spoken voice, soft piano and real recorded rain. '
    'Same nature relaxation niche and this environment: '+plan['environment']+'. Theme: believable self-kindness, letting the day settle, small progress and patience. '
    f'Return exactly {count} NEW unique first-person sentences, each 5-16 words, gentle and credible. No commands to breathe/close eyes, no guarantees, medical cures, perfection, wealth or manifestation. '
    'A short sentence is followed by 30+ seconds of music/rain; never repeat a sentence. '
    'Also write SEO title clearly naming affirmations, piano and rain, with one uppercase mood word (SOOTHING, CALM, PEACEFUL, SERENE, TRANQUIL or DREAMY); '
    'description opening explicitly says warm female spoken voice, piano and recorded rain; title/description fit evening unwinding, not all possible use cases. '
    '8-15 relevant unique SEO tags, 3 different chapter titles at 00:00, 10:00 and 20:00, and an original CTR-minded 2-4 word thumbnail headline. '
    'Headline can invite letting the day go but must be truthful and not a mystery question; renderer adds SPOKEN AFFIRMATIONS. '
    'Do not write timestamps, hashtags, sound credits or guaranteed outcomes. Avoid copying these previous episode titles: '+json.dumps([dict(title=x.get('title',''),headline=x.get('thumbnail','')) for x in recent])+
    '. Already accepted sentences (do not repeat): '+json.dumps(lines)+'. Corrections: '+'; '.join(errors))
   if line_only:
    prompt=('Write exactly '+str(count)+' new gentle first-person evening affirmations, 5-16 words each. '
     'No commands, perfection, guarantees, cures or wealth claims. Same theme: '+plan['environment']+
     '. Do not repeat these accepted sentences: '+json.dumps(lines)+'. Corrections: '+'; '.join(errors))
   try:
    response=request_story('chat/completions',dict(messages=[dict(role='user',content=prompt)],response_format=dict(type='json_schema',json_schema=dict(schema=request_schema)),max_completion_tokens=1200 if line_only else 3000,validation_attempts=2))
    data=json.loads(response['choices'][0]['message']['content'])
    from jsonschema import validate as check
    check(data,request_schema)
    accepted=[];rejected=[]
    for candidate in data['lines']:
     try:validate_lines([candidate],lines+accepted);accepted.append(candidate)
     except ValueError as error:rejected.append(dict(text=candidate,reason=str(error)))
    if not line_only:
     if not all(re.search(r'\b'+w+r'\b',data['title'],re.I) for w in ['affirmations','piano','rain']):raise ValueError('Title needs affirmations, piano and rain')
     if not re.search(r'\b(voice|spoken|female|narration)\b',data['description'][:350],re.I):raise ValueError('Description needs spoken voice disclosure')
     if not 2<=len(data['headline'].split())<=4 or '?' in data['headline']:raise ValueError('Use 2-4 word truthful headline')
     if any(clean(data['title'])==clean(old.get('title','')) or clean(data['headline'])==clean(old.get('thumbnail','')) for old in recent):raise ValueError('Title/headline repeats a previous episode; create new wording')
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
  else:raise ValueError('Affirmation generation failed: '+'; '.join(errors)+'; accepted sentences retained')
  package=package or data;lines.extend(accepted);store.save(key,dict(lines=lines,package=package));print(json.dumps(dict(stage='affirmation_script',accepted=len(lines))),flush=True)
 plan.update(affirmation_mode=MODE,affirmations=[dict(start=4+i*45,text=line) for i,line in enumerate(lines)],voice=dict(model=REPO,revision=REVISION,voice=VOICE,speed=.9,gender='female'))
 title=package['title']
 if not re.search(r'\b(SOOTHING|CALM|PEACEFUL|SERENE|TRANQUIL|DREAMY)\b',title):title='SOOTHING '+title
 if len(title)>95:raise ValueError('Affirmation title exceeds budget')
 plan['title']=title;plan['thumbnail'].update(headline=package['headline'].upper(),audio_label=LABEL)
 plan['chapter_titles']=package['chapter_titles']
 from .production import chapter_text
 plan['chapters']=chapter_text(plan['chapter_titles'],1800)
 plan['description']=package['description']+'\n\nChapters\n'+plan['chapters']+'\n\n#positiveaffirmations #eveningaffirmations #pianomusic #rainsounds\n\n'+plan['sound_credit']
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
  with torch.inference_mode():chunks=[r.audio.detach().cpu().numpy() for r in pipeline(text,voice=str(folder/f'voices/{VOICE}.pt'),speed=.9)]
  if not chunks:raise ValueError('Voice model returned empty speech')
  return np.concatenate(chunks).astype('float32')
 return speak

def render_voice(out,speak=None):
 import soundfile as sf
 out=Path(out);plan=json.loads((out/'plan.json').read_text());validate(plan);speak=speak or voice_engine()
 target=out/'affirmation-voice.wav';partial=out/'affirmation-voice.partial.wav';receipts=[]
 # Stream sparse narration to disk; never allocate a whole long video in RAM.
 with sf.SoundFile(partial,'w',samplerate=RATE,channels=1,subtype='PCM_16') as writer:
  for i,row in enumerate(plan['affirmations']):
   cache=out/f'affirmation-{i:03d}.wav';identity=hashlib.sha256((row['text']+REVISION+VOICE+'0.9').encode()).hexdigest();receipt=cache.with_suffix('.json')
   if cache.exists() and receipt.exists() and json.loads(receipt.read_text()).get('identity')==identity:
    audio,sr=sf.read(cache,dtype='float32')
    if sr!=RATE or audio.ndim!=1:raise ValueError('Cached speech format mismatch')
   else:
    audio=np.asarray(speak(row['text']),dtype='float32').reshape(-1)
    if not RATE*.5<=len(audio)<=RATE*15 or not np.isfinite(audio).all() or np.sqrt(np.mean(audio**2))<1e-5:raise ValueError('Invalid/silent or excessively long affirmation voice')
    gain=min(4,.1/max(float(np.sqrt(np.mean(audio**2))),1e-6));audio=audio*gain
    peak=float(np.max(np.abs(audio)))
    if peak>.85:audio*=.85/peak
    n=min(240,len(audio)//4);audio[:n]*=np.linspace(0,1,n);audio[-n:]*=np.linspace(1,0,n)
    sf.write(cache,audio,RATE,subtype='PCM_16');atomic(receipt,dict(identity=identity))
   if not RATE*.5<=len(audio)<=RATE*15 or not np.isfinite(audio).all() or np.sqrt(np.mean(audio**2))<1e-5:raise ValueError('Invalid cached affirmation speech')
   start=round(row['start']*RATE)
   if writer.tell()>start:raise ValueError('Overlapping spoken affirmations')
   writer.write(np.zeros(start-writer.tell(),dtype='float32'));writer.write(audio)
   receipts.append(dict(start=row['start'],duration=len(audio)/RATE,text=row['text']))
  writer.write(np.zeros(plan['seconds']*RATE-writer.tell(),dtype='float32'))
 partial.replace(target)
 with target.open('rb') as handle:voice_hash=hashlib.file_digest(handle,'sha256').hexdigest()
 atomic(out/'affirmation-voice-report.json',dict(sha256=voice_hash,mode=MODE,voice=VOICE,model_revision=REVISION,seconds=plan['seconds'],utterances=receipts))
 print(json.dumps(dict(stage='female_affirmation_voice_ready',sentences=len(receipts))),flush=True)

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['voice']);p.add_argument('--out',type=Path,default=Path('output/relaxation-production'));a=p.parse_args();render_voice(a.out)
