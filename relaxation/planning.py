"""Fresh Qwen relaxation concepts, coherent art direction and persisted diversity."""
import json,re,copy
from difflib import SequenceMatcher
from pathlib import Path
from jsonschema import validate as check,ValidationError
from .art_style import STYLE_ID,ART_DIRECTION

def obj(**fields):return dict(type='object',properties=fields,required=list(fields),additionalProperties=False)
def text(n):return dict(type='string',minLength=1,maxLength=n)
SCHEMA=obj(idea=text(300),concept_id=text(90),title=text(95),description=text(1600),
 tags=dict(type='array',minItems=8,maxItems=15,items=text(45)),environment=text(150),lighting=text(100),palette=text(100),
 music_prompt=text(500),rain_prompt=text(400),thumbnail=obj(headline=text(28),scene_index=dict(type='integer',minimum=0,maximum=5)),
 scenes=dict(type='array',minItems=6,maxItems=6,items=obj(chapter=text(50),view=text(250),
 camera=dict(type='string',enum=['pan_left','pan_right','zoom_in','zoom_out']),
 water_region=dict(type='string',enum=['none','lower_left','lower_center','lower_right']))))
INITIAL_HISTORY=[dict(title='Rain Garden — Gentle Piano & Soft Rain',idea='Tropical rainforest garden, lotus pond and bamboo with gentle piano and rain',concept_id='tropical-rain-garden',environment='tropical rainforest garden')]
def normalize(s):return ' '.join(re.findall(r'[a-z0-9]+',s.lower()))
def schema_for(seconds=60,image_count=6):
 schema=copy.deepcopy(SCHEMA)
 schema['properties']['scenes'].update(minItems=image_count,maxItems=image_count)
 schema['properties']['thumbnail']['properties']['scene_index']['maximum']=image_count-1
 if seconds>60:
  count=3 if seconds==1800 else (seconds+899)//900
  schema['properties']['chapter_titles']=dict(type='array',items=text(50),minItems=count,maxItems=count)
  schema['required'].append('chapter_titles')
 return schema

def subject_similarity(left,right):
 # Repeated niche keywords alone do not make a new location a duplicate.
 common=set('a an the and with of for in on by gentle soft relaxing relaxation calm peaceful soothing piano music rain sounds nature ambience ambient felt pads warm original recorded steady'.split())
 a=set(normalize(left).split())-common;b=set(normalize(right).split())-common
 return len(a&b)/len(a|b) if a|b else 1.0

def fresh_concept(request,history,seed,habitat):
 """Repair a repeated visual concept with a small, independently validated AI brief."""
 schema=obj(idea=text(260),concept_id=text(90),environment=text(150))
 rejected=[]
 for attempt in range(3):
  prompt=('Create ONLY a fresh nature relaxation visual concept. Stay in this wildlife habitat: '+habitat+'. '
   'Invent a physically distinct outdoor location and visible focal subject, rather than changing the name of an old place. '
   'Do not reuse any location/subject combination below. Do not describe generic piano or rain audio as the idea. '
   'History: '+json.dumps(history[-30:])+'. Rejected candidates: '+json.dumps(rejected)+
   f'. Independent creative variation {seed}:{attempt}. Return idea, unique meaningful concept_id, environment.')
  response=request('chat/completions',dict(messages=[dict(role='user',content=prompt)],
   response_format=dict(type='json_schema',json_schema=dict(schema=schema)),seed=(seed+attempt*7919)%(2**31-3),temperature=.95,max_completion_tokens=500,validation_attempts=2))
  value=json.loads(response['choices'][0]['message']['content']);check(value,schema)
  if any(normalize(value['concept_id'])==normalize(old['concept_id']) or subject_similarity(value['idea'],old['idea'])>.85 for old in history):
   rejected.append(value);continue
  return value
 raise ValueError('Concept-only retry repeated a prior episode after three distinct attempts')

def validate(data,history,seconds=60,image_count=6):
 check(data,schema_for(seconds,image_count))
 if not data['title'].strip():raise ValueError('A readable search-specific title is required')
 if len(','.join(data['tags']))>450:raise ValueError('SEO tags exceed 450 characters')
 if len({normalize(t) for t in data['tags']})!=len(data['tags']):raise ValueError('Repeated SEO tags')
 if len({normalize(s['view']) for s in data['scenes']})!=image_count:raise ValueError('Distinct camera views are required for the image pool')
 for old in history:
  if normalize(old['concept_id'])==normalize(data['concept_id']):raise ValueError('Repeated episode concept')
  same_environment=not old.get('environment') or SequenceMatcher(None,normalize(old['environment']),normalize(data['environment'])).ratio()>.85
  same_title=normalize(old['title'])==normalize(data['title'])
  same_idea=normalize(old['idea'])==normalize(data['idea'])
  if same_title or (same_environment and subject_similarity(old['title'],data['title'])>.85):raise ValueError('Title too close to a previous episode')
  if same_idea or (same_environment and subject_similarity(old['idea'],data['idea'])>.85):raise ValueError('Idea too close to a previous episode')
 return data

def generate(out,run,seed_fn,seconds=60,image_count=6):
 from .store import Store
 from lyrics_cpu import request_story,MODEL_ID,StoryGenerationError
 from .wildlife import region_for,apply_wildlife
 wildlife_region=region_for(seed_fn(run,552))
 store=Store();key='relaxation/ideas.json';history=store.load(key,INITIAL_HISTORY)
 checkpoint=f'relaxation/{"previews" if seconds==60 else "production-drafts"}/{run}/plan.json';saved=store.load(checkpoint,None)
 if saved and not saved.get('planning_in_progress'):
  if saved.get('run_id')!=run or saved.get('publish') is not False:raise ValueError('Saved plan identity mismatch')
  out.mkdir(parents=True,exist_ok=True);(out/'plan.json').write_text(json.dumps(saved,indent=2));(out/'metadata.json').write_text(json.dumps(saved['youtube'],indent=2));return saved
 if saved and saved.get('planning_in_progress'):
  if saved.get('run_id')!=run or saved.get('seconds')!=seconds or saved.get('image_count')!=image_count:raise ValueError('Planning checkpoint identity mismatch')
  data=saved['data']
 else:
  prompt=('Create ONE original one-minute relaxation music preview, adults/general audience. '
   'Niche stays calming piano music and nature rain ambience. Fresh idea, title, description, search-specific tags, setting, lighting, palette, six scene views and thumbnail headline. '
   'All six views MUST belong to ONE coherent physical environment, weather and lighting, like six views of the same peaceful place. '
   'Choose a NEW environment/concept unlike the history; choose beautiful tropical rainforest, lush jungle riverbanks, emerald fern valleys, ancient rainforest trees or a peaceful tropical forest stream. Vary the location and viewpoint within this nature niche. '
   'All scenes outdoors with gentle rain; no people, no indoor shelter/windows. No unrelated travel montage. '
   'Keep MUSIC STYLE gentle sparse felt piano and warm pads, slow tempo, no drums, no vocals, no speech, no sudden loud notes. This successful piano style is required, but compose a new melody. '
   'The rain prompt must describe only soft steady rain on leaves or water, no music, voices or thunder. '
   'For every view, water_region specifies a conservative LOWER image region containing calm pond/lake water suitable for tiny ripples; use none for dry ground, rocks, strong waterfalls or flowing creeks. '
   'Use varied slow camera movements. Six scenes of ten seconds each. Do not put the duration in the title. Use one compelling mood power word such as CALM, PEACEFUL or SOOTHING; no cure, treatment, guaranteed sleep, frequency claims or fabricated research. '
   'Description is original prose; timestamps will be added. Tags are 8-15 unique relevant search phrases under 450 total characters. '
   'Thumbnail headline is 2-4 concise words, coherent with title, not sensational medical claims. concept_id is a meaningful unique slug. '
   'Creative seed '+str(seed_fn(run,500))+'. Avoid recent episode concepts and similar titles: '+json.dumps(history[-30:]))
  if seconds>60:
   prompt=('Create a fresh THREE-HOUR relaxation piano and nature-rain video package, not a one-minute preview. '
    'Stay in the calming piano and nature ambience niche. Choose ONE coherent outdoor setting, lighting, gentle rainy weather and colour palette, different from recent history. Focus on beautiful jungle and habitat-appropriate rainforest nature: lush green trees, fern-lined streams, layered canopy and peaceful river views. '
    'Write an original concise search-specific title WITHOUT duration, original description, 8-15 unique relevant SEO tags under 450 combined characters, meaningful concept_id, environment, lighting, palette, '
    'gentle sparse felt piano/warm pads music_prompt, steady gentle rain_prompt, thumbnail brief, TWENTY distinct reusable scene views, and TWELVE chapter_titles. '
    'Chapters start every 15 minutes. They describe visual/mood progression within this same setting; do not claim ocean/waterfall/birds audio unless it is actually present. '
    '20 AI images are reused over 1080 ten-second slots, with varied slow pan/zoom. Use camera enum and conservative water_region (none for dry ground, rocks, or flowing creeks). '
    'Do not write 1080 image prompts. All twenty views are the SAME location, weather and lighting, no people, no indoor scenes. '
    'No medical claims, guaranteed sleep, miracle frequencies, voices, thunder, loud sounds or drums. Keep a new gentle piano melody front and quiet steady rain below. '
    'Use one uppercase mood word in the title, e.g. CALM. Chapters and all packaging must describe this actual piano/rain content, not an unrelated montage. '
    'Thumbnail scene_index is 0-19. Chapter timestamps are added automatically. Creative seed '+str(seed_fn(run,500))+
    '. Avoid these recent concepts and close titles: '+json.dumps(history[-30:]))
  if seconds==1800:
   prompt=prompt.replace('THREE-HOUR','THIRTY-MINUTE').replace('TWELVE chapter_titles','THREE chapter_titles').replace('every 15 minutes','every 10 minutes').replace('1080 ten-second slots','180 ten-second slots')
  if seconds>60 and image_count>20:
   prompt=prompt.replace('TWENTY distinct reusable scene views','the first TWENTY distinct anchor scene views of a 100-image pool').replace('20 AI images are reused','100 AI images will be reused')
  prompt+=' Rain sound is a licensed real field recording, not AI synthesis; do not claim AI-generated rain. A short rain-source credit will be appended to the description automatically; do not write your own credit or production disclaimer.'
  prompt+=' Thumbnail: choose the most beautiful wide jungle composition with a strong foreground tree/fern or clear river leading line, layered green canopy and luminous natural daylight. Keep clean space for 2-4 large bold headline words. Avoid muddy clutter, excessive mist and artificial colour casts.'
  prompt+=' Visual variety: do not write twenty almost identical river/fern pictures. Balance wide river bends, open forest glades, giant tree roots, layered canopy vistas, rain-leaf close-ups, moss-covered rocks, quiet reflecting pools, winding forest paths and small rock cascades (visual only). Within the same plausible rainforest region and weather, vary shot scale, dominant foreground subject, river geometry, focal point and camera elevation. Avoid repeating one centered stream composition.'
  prompt+=' Thumbnail/title pairing: the title supplies clear piano/rain search intent; the thumbnail invites discovery of a beautiful place or sensory moment without repeating the title. Think of three headline ideas, choose the strongest episode-specific 2-4 word invitation/curiosity gap. Avoid generic labels like PEACEFUL RAIN, CALM MUSIC or RELAXING PIANO, miracle claims, fear bait, fake secrets or promises the video cannot fulfil. Use scenic invitations such as BEYOND THE CANOPY or FOLLOW THE RAIN only when the actual imagery supports them; create new wording for this episode.'
  curiosity_angles=['invite a quiet journey beyond a visible natural frame','invite the viewer to follow a river leading line into the forest','focus on a beautiful small rain detail viewers could overlook','contrast the lush wild setting with a peaceful listening moment','invite discovery around a visible river bend','invite exploration of layers beneath a majestic canopy']
  prompt+=' This episode thumbnail creative angle: '+curiosity_angles[seed_fn(run,551)%len(curiosity_angles)]+'. Keep it truthful to the selected image and distinct from recent thumbnail wording: '+json.dumps([row.get('thumbnail','') for row in history[-20:]])
  prompt+=' Search packaging: use the main accurate piano/rain search intent within the first 60 title characters, then a distinctive scene or mood; avoid repetitive keyword strings. Description opening should clearly name gentle piano music, recorded rain sounds and this actual forest setting. Use complementary long-tail tags rather than variations of the same phrase.'
  prompt+=' Visual art direction: '+ART_DIRECTION+' Use natural photographic exposure and lifelike colours; keep consistent real-world weather and lighting across all views.'
  prompt+=' SEO: write for people searching for relaxing piano music with gentle rain and nature sounds. Lead the title with a clear relevant search phrase, then this episode-specific jungle setting or emotional benefit; do not include 3 Hours, 180 Minutes or other duration text; keep it readable and original, with one uppercase mood word. The first two description sentences must naturally explain the actual piano, recorded rain, beautiful forest setting. Add 3-5 relevant lowercase hashtags at the end; no sound credits, technical production disclaimers or medical disclaimers in the description. Include relevant relaxation, reading, study or unwinding use cases only when appropriate; no guaranteed outcomes, keyword stuffing, fabricated claims or invented audio. Tags should combine a few accurate broad terms with setting-specific long-tail searches. Chapter titles should each be distinct, readable search-friendly phrases describing this chapter’s actual nature views or calm piano/rain mood, not a repeated keyword list. Never label chapters ocean, waterfall, birds or other sound sources not present in the audio.'
  prompt+=' Wildlife visual direction: this episode is set in '+wildlife_region[1]+'. Keep all animals geographically appropriate. Include calm, photorealistic wildlife encounters with correct anatomy and natural scale: '+', '.join(brief for _,brief in wildlife_region[2])+'. Alternate animal-focused scenes and beautiful scenery-only views. Domestic cats appear only in the outdoor forest-edge sanctuary garden, not deep wild habitat. No attacking poses, predation, distress, gore, scary snake close-ups, human-like expressions or mixed-continent animal collections. Animals are visual subjects only: the soundtrack remains piano and recorded rain, with no promised animal calls. Choose a compelling, truthful animal/scenic curiosity phrase for the thumbnail if appropriate.'
  planning_count=min(image_count,20) if seconds>60 else image_count
  schema=schema_for(seconds,planning_count)
  prompt+=' Keep idea to ONE concise location/focal-subject phrase under 120 characters, not a paragraph. Keep every scene view under 180 characters.'
  errors=[];diagnostics=[]
  out.mkdir(parents=True,exist_ok=True)
  novelty_repair=False
  for attempt in range(3):
   try:
    if novelty_repair:
     concept=fresh_concept(request_story,history,seed_fn(run,1700+attempt),wildlife_region[1])
     for field,value in concept.items():schema['properties'][field]['enum']=[value]
     prompt+=' REQUIRED new visual brief for every scene: '+json.dumps(concept)
     (out/'concept-recovery.json').write_text(json.dumps(concept,indent=2))
     novelty_repair=False
    response=request_story('chat/completions',dict(messages=[dict(role='user',content=prompt+' Corrections from rejected attempts: '+'; '.join(errors))],response_format=dict(type='json_schema',json_schema=dict(schema=schema)),seed=seed_fn(run,500+attempt),max_completion_tokens=2500 if seconds==60 else 6000,validation_attempts=2))
    data=json.loads(response['choices'][0]['message']['content'])
    check(data,schema)
    # Normalize safe formatting defects, preserving AI-authored subject matter.
    data['tags']=list(dict.fromkeys(' '.join(t.lower().split()) for t in data['tags']))
    while len(','.join(data['tags']))>450 and len(data['tags'])>8:
     data['tags'].pop(max(range(len(data['tags'])),key=lambda i:len(data['tags'][i])))
    previous=set()
    viewpoints=['Low foreground viewpoint','Elevated wide viewpoint','Close rain-wet foreground','Wide left-side viewpoint','Right-side view through foliage','Ground-level distant panorama']
    layouts=[v+', '+focus for v in viewpoints for focus in ['focus on wet foliage','focus on landscape depth','focus on natural textures','focus on distant vegetation']]
    for index,scene in enumerate(data['scenes']):
     identity=normalize(scene['view'])
     if identity in previous:
      for layout in layouts:
       candidate=(layout+'. '+scene['view'])[:250]
       if normalize(candidate) not in previous:
        scene['view']=candidate;identity=normalize(candidate);break
     previous.add(identity)
    validate(data,history,seconds,planning_count)
    diagnostics.append(dict(attempt=attempt+1,accepted=True))
    (out/'planning-diagnostics.json').write_text(json.dumps(diagnostics,indent=2))
    break
   except (ValueError,ValidationError,KeyError,TypeError,StoryGenerationError) as error:
    if isinstance(error,StoryGenerationError):
     details=getattr(error,'details',{}) or {}
     reason='AI JSON validation failed: '+json.dumps({k:details.get(k) for k in ('constraint','field','bound','actual_length')})+'. Rewrite the failing prose concisely; idea must be one short location phrase under 120 characters.'
    elif isinstance(error,ValidationError):
     reason='Schema '+str(error.validator)+' at '+'.'.join(map(str,error.absolute_path))+': '+error.message[:200]
    elif isinstance(error,json.JSONDecodeError):reason='AI response was not valid JSON'
    elif isinstance(error,(KeyError,TypeError)):reason='AI package structure was incomplete'
    else:reason=str(error)[:300]
    novelty_repair=novelty_repair or any(word in reason.lower() for word in ['previous episode','repeated episode','repeated a prior episode'])
    errors.append(reason)
    diagnostics.append(dict(attempt=attempt+1,accepted=False,reason=reason))
    (out/'planning-diagnostics.json').write_text(json.dumps(diagnostics,indent=2))
    print(json.dumps(dict(stage='package_validation_retry',attempt=attempt+1,reason=reason)),flush=True)
  else:raise ValueError('AI relaxation package failed validation: '+'; '.join(errors))
 def save_progress():
  store.save(checkpoint,dict(planning_in_progress=True,run_id=run,seconds=seconds,image_count=image_count,data=data))
 save_progress()
 if image_count>len(data['scenes']):
  # Retain unique results instead of discarding an entire imperfect AI batch.
  stalled=0;calls=0
  while len(data['scenes'])<image_count and calls<8 and stalled<3:
   needed=min(20,image_count-len(data['scenes']))
   batch_schema=obj(scenes=copy.deepcopy(SCHEMA['properties']['scenes']))
   batch_schema['properties']['scenes'].update(minItems=needed,maxItems=needed)
   extra_prompt=('Create '+str(needed)+' NEW distinct scene views for this same location: '+data['environment']+
    '. Vary the dominant subject and shot scale: tree roots, canopy vistas, open glades, wet-leaf detail, river bends, mossy boulders and forest paths; do not repeat centered streams. Same lighting: '+data['lighting']+'. Palette: '+data['palette']+'. Style: '+ART_DIRECTION+
    '. Gentle rain, outdoors, no people. Change foreground subject, viewpoint and framing. '
    'Each view needs chapter, view, camera and water_region (none unless still water visible). '
    'Do not repeat these existing views: '+json.dumps([x['view'] for x in data['scenes']])+
    '. Previous duplicate views were rejected; generate genuinely new compositions, not this list again.')
   calls+=1;added=0
   try:
    response=request_story('chat/completions',dict(messages=[dict(role='user',content=extra_prompt)],response_format=dict(type='json_schema',json_schema=dict(schema=batch_schema)),seed=seed_fn(run,1500+len(data['scenes'])*10+calls),max_completion_tokens=3000,validation_attempts=2))
    extra=json.loads(response['choices'][0]['message']['content']);check(extra,batch_schema)
    previous={normalize(x['view']) for x in data['scenes']}
    for scene in extra['scenes']:
     identity=normalize(scene['view'])
     if identity not in previous:
      data['scenes'].append(scene);previous.add(identity);added+=1
   except (ValueError,ValidationError,StoryGenerationError):
    print(json.dumps(dict(stage='view_batch_retry',attempt=calls,reason='invalid_scene_batch')),flush=True)
   stalled=0 if added else stalled+1
   save_progress()
   print(json.dumps(dict(stage='view_batch_checkpoint',attempt=calls,accepted=added,total=len(data['scenes']),target=image_count)),flush=True)
  if len(data['scenes'])<image_count:
   # Bounded recovery uses AI-authored locations with explicit new camera layouts.
   # Images are still generated independently; no duplicate bitmap is inserted.
   anchors=copy.deepcopy(data['scenes']);previous={normalize(x['view']) for x in anchors}
   layouts=['Low viewpoint with foreground foliage framing the distant landscape',
            'Elevated wide view across the landscape with layered distant vegetation',
            'Close view of rain-wet foreground textures with softly distant scenery',
            'Ground-level view from the left with a broad open middle distance',
            'Wide view from the right with foreground branches framing the horizon',
            'Medium view through leaves with deeper scenery visible beyond']
   for layout in layouts:
    for anchor in anchors:
     scene=copy.deepcopy(anchor);scene['view']=layout+'. '+anchor['view']
     identity=normalize(scene['view'])
     if identity in previous:continue
     previous.add(identity);scene['chapter']=anchor['chapter'];scene['water_region']='none'
     data['scenes'].append(scene)
     if len(data['scenes'])==image_count:break
    if len(data['scenes'])==image_count:break
   print(json.dumps(dict(stage='view_layout_recovery',total=len(data['scenes']),target=image_count)),flush=True)
   save_progress()
  if len(data['scenes'])!=image_count:raise ValueError('Image budget incomplete; saved planning checkpoint retained')
  # The package thumbnail may still select any of the first twenty anchor views.
 data.update(run_id=run,seconds=seconds,fps=24,resolution=[1280,720],publish=False,
  models=dict(planning=MODEL_ID,images='segmind/SSD-1B',music='ACE-Step/Ace-Step1.5',nature='Licensed rain ambience recording by alex36917, edited by Porrumentzio',depth='depth-anything/Depth-Anything-V2-Small-hf'),
  nature_license='CC-BY-4.0; attribution required',nature_backend='field_recording',rain_seconds=60,
  audio_design='Original AI piano plus verified licensed real rain, quiet-window selection and long overlaps',image_source_size=[1024,576],art_style=STYLE_ID,editing_profile='nature-polish-v1',version=3)
 from .visual_briefs import apply_briefs
 apply_briefs(data['scenes'],seed_fn(run,777))
 apply_wildlife(data['scenes'],wildlife_region)
 data['wildlife_region']=wildlife_region[0]
 for i,s in enumerate(data['scenes']):
  s['art_style']=STYLE_ID
  s.update(index=i,start=i*10,duration=10,seed=seed_fn(run,i),prompt=f"Ultra-realistic nature photograph. {s.get('animal_brief','')}. {s['composition_brief']}. {s['view']}. {data['environment']}. {data['lighting']}. Professional full-frame nature photography, believable natural colour and exposure, crisp focal subject with gentle depth falloff, rich varied greens, restrained warm highlights, clear foreground middle distance and background. Gentle rain, detailed realistic textures, no people or text, no CGI, no illustration, no excessive fog or repeated centered river layout.")
 data['music_prompt']='Gentle sparse felt piano, warm ambient pads, slow peaceful tempo, no drums, no vocals or speech. '+data['music_prompt']
 if seconds==60:
  data['chapters']='\n'.join(f'0:{i*10:02d} {s["chapter"]}' for i,s in enumerate(data['scenes']))
 else:
  from .production import build_timeline,chapter_text
  data['timeline']=build_timeline(image_count,seconds,seed_fn(run,900))
  data['chapters']=chapter_text(data['chapter_titles'],seconds)
  for scene in data['scenes']:
   scene.pop('start',None);scene.pop('duration',None)
 # Keep consumer copy concise; use one short rain credit in the description.
 data['title']=re.sub(r'(?i)\b(?:3\s*[- ]?hours?|three\s*[- ]?hours?|180\s*[- ]?minutes?|1\s*[- ]?minute|60\s*[- ]?seconds?)\b(?:\s+of\b)?','',data['title']).strip(' |–—-:')
 data['title']=' '.join(data['title'].split())
 mood_words=('SOOTHING','SERENE','PEACEFUL','CALM','TRANQUIL','DREAMY')
 for mood in mood_words:
  if re.search(r'\b'+mood+r'\b',data['title'],re.I):
   data['title']=re.sub(r'\b'+mood+r'\b',mood,data['title'],count=1,flags=re.I);break
 else:data['title']=mood_words[seed_fn(run,550)%len(mood_words)]+' '+data['title']
 if len(data['title'])>95:data['title']=data['title'][:96].rsplit(' ',1)[0]
 data['packaging_version']=2
 description=re.sub(r'#[A-Za-z0-9_]+','',data['description']).strip()
 data['description']=description+'\n\nChapters\n'+data['chapters']+'\n\n#relaxingpianomusic #rainsounds #junglerain #natureambience #relaxation'
 from .field_rain import ASSETS
 credits=json.loads((ASSETS/'rain-source.json').read_text())
 data['attribution_mode']='description'
 data['sound_credit']=('Rain sound: “'+credits['name']+'” by '+credits['author']+'; edited by '+credits['editor']+'/Blanket, adapted for this video. '+credits['source']+' · CC BY 4.0: '+credits['license_url'])
 data['description']+='\n\n'+data['sound_credit']
 data['youtube']=dict(snippet=dict(title=data['title'],description=data['description'],tags=data['tags'],categoryId='10',defaultLanguage='en',defaultAudioLanguage='en'),status=dict(privacyStatus='private',selfDeclaredMadeForKids=False,containsSyntheticMedia=True,license='youtube',embeddable=True,publicStatsViewable=True),paidProductPlacementDetails=dict(hasPaidProductPlacement=False))
 data['publishing_blocked']='Review approval required before publication'
 out.mkdir(parents=True,exist_ok=True);(out/'plan.json').write_text(json.dumps(data,indent=2));(out/'metadata.json').write_text(json.dumps(data['youtube'],indent=2))
 store.save(key,(history+[dict(run_id=run,title=data['title'],idea=data['idea'],concept_id=data['concept_id'],environment=data['environment'],thumbnail=data['thumbnail']['headline'])])[-200:])
 store.save(checkpoint,data)
 print(json.dumps(dict(title=data['title'],concept=data['concept_id'],model=MODEL_ID,publish=False)),flush=True);return data
