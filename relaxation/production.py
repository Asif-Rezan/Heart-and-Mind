"""Three-hour relaxation media generation using reusable CPU-rendered clips."""
import argparse,json,random,subprocess,math,os
from pathlib import Path
from .preview import seed,image_at,atmospheric,thumbnail,extend
from .editing import FEATURES
from PIL import Image
import numpy as np

def build_timeline(image_count=100,seconds=10800,seed_value=0):
 if type(seconds)is not int or seconds<10 or seconds%10:raise ValueError('Duration must contain complete ten-second slots')
 if not 2<=image_count<=100:raise ValueError('At least two images are needed to avoid adjacent repeats')
 rng=random.Random(seed_value);order=list(range(image_count));rng.shuffle(order);rows=[]
 # Stable episode-specific order makes transitions reusable as well as images.
 # A new run gets a different order, while four camera takes rotate each cycle.
 for slot,start in enumerate(range(0,seconds,10)):
  image=order[slot%image_count];variant=(slot//image_count)%4
  rows.append(dict(start=start,duration=10,image=image,variant=variant,chapter=start//(600 if seconds==1800 else 900)))

 return rows

def shard_images(shard,image_count=100,workers=20):
 if type(shard)is not int or not 0<=shard<workers:raise ValueError('Invalid image shard')
 if image_count%workers:raise ValueError('Image count must divide evenly across workers')
 count=image_count//workers
 return list(range(shard*count,(shard+1)*count))

def image_shard(out,shard):
 import gc
 from .preview import image_pipeline,image,depth_mask
 data=json.loads((out/'plan.json').read_text());indices=shard_images(shard,len(data['scenes']))
 pipeline=image_pipeline()
 for index in indices:image(out,index,pipeline=pipeline,make_depth=False)
 if shard==0 and data.get('affirmation_mode')=='gentle-evening-affirmations-v2':
  from .preview import affirmation_thumbnail_image
  affirmation_thumbnail_image(out,pipeline,data)
 del pipeline;gc.collect()
 for index in indices:depth_mask(out,index,out/f'scene-{index:02d}.png')
 print('FIVE_IMAGES_AND_DEPTH_READY',shard,indices,flush=True)

def clip_shard(out,shard):
 data=json.loads((out/'plan.json').read_text())
 for index in shard_images(shard,len(data['scenes'])):clip_worker(out,index)

def timestamp(seconds):
 h,rest=divmod(seconds,3600);m,s=divmod(rest,60)
 return f'{h:02d}:{m:02d}:{s:02d}' if h else f'{m:02d}:{s:02d}'
def chapter_text(titles,seconds=10800):
 interval=600 if seconds==1800 else 900
 count=math.ceil(seconds/interval)
 if len(titles)!=count or any(not isinstance(t,str) or not t.strip() for t in titles):raise ValueError('One nonempty AI chapter title per fifteen-minute block is required')
 return '\n'.join(f'{timestamp(i*interval)} {t.strip()}' for i,t in enumerate(titles))

def clip_worker(out,index):
 data=json.loads((out/'plan.json').read_text());scene=data['scenes'][index]
 with Image.open(out/f'scene-{index:02d}.png') as im:source=im.convert('RGB')
 with Image.open(out/f'depth-{index:02d}.png') as d:depth=d.convert('L')
 advanced=data.get('editing_profile')=='nature-polish-v1'
 if advanced:
  from .editing import SceneRenderer,ContinuousRain,transition_frame
  weather=ContinuousRain(seed(data['run_id'],9000))
  renderer=SceneRenderer(source,depth,scene,seed(data['run_id'],index+1200))
 rng=np.random.default_rng(seed(data['run_id'],index+1100));points=[(float(rng.uniform(0,1280)),float(rng.uniform(0,720)),float(rng.uniform(100,240))) for _ in range(70)]
 count=len(data['scenes']);order=[r['image'] for r in data['timeline'][:count]];position=order.index(index);next_index=order[(position+1)%count]
 with Image.open(out/f'scene-{next_index:02d}.png') as im:next_source=im.convert('RGB')
 with Image.open(out/f'depth-{next_index:02d}.png') as d:next_depth=d.convert('L')
 if advanced:next_renderer=SceneRenderer(next_source,next_depth,data['scenes'][next_index],seed(data['run_id'],next_index+1200))
 cameras=['pan_left','pan_right','zoom_in','zoom_out']
 variants=sorted({r['variant'] for r in data['timeline'] if r['image']==index}) if data.get('affirmation_mode') else range(4)
 for variant in variants:
  camera=cameras[variant]
  row=dict(scene,camera=camera);target=out/f'clip-{index:02d}-{variant}.mp4'
  cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-video_track_timescale','24000',str(target)]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  next_variant=(variant+1)%4 if position==count-1 else variant
  next_row=dict(data['scenes'][next_index],camera=cameras[next_variant])
  if not advanced:
   next_frame=image_at([next_source]*6,0,[next_row]*6)
   next_frame=atmospheric(next_frame,image_at([next_depth]*6,0,[next_row]*6),0,next_row,points)
  try:
   for f in range(240):
    t=f/24
    if advanced:im=transition_frame(renderer,next_renderer,t,camera,cameras[next_variant],weather)
    else:
     im=image_at([source]*6,t,[row]*6);d=image_at([depth]*6,t,[row]*6)
     im=atmospheric(im,d,t,row,points)
    if not advanced and t>8:
     fraction=(t-8)/2;fraction=fraction*fraction*(3-2*fraction)
     im=Image.blend(im,next_frame,fraction)
    proc.stdin.write(im.tobytes())
  finally:proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError('Clip encoding failed')
  print('REUSABLE_CLIP_READY',index,variant,flush=True)

def audio_worker(out):
 import soundfile as sf
 from .preview import mixed_audio
 from .affirmations import narration_count,MIX_FILTER,MODE
 data=json.loads((out/'plan.json').read_text());mixed_audio(out)
 # Build a short continuous bed from already crossfaded originals, before the
 # compositor's global end fades. No need for a 3-hour NumPy/WAV allocation.
 from scipy.signal import resample_poly
 tracks=[]
 for filename,db in [('music-original.wav',-25),('rain-original.wav',-31 if data.get('nature_backend')=='field_recording' else -33)]:
  pcm,sr=sf.read(out/filename,dtype='float32',always_2d=True);pcm=extend(pcm,sr,seconds=70,fade_seconds=4)
  g=math.gcd(sr,48000);pcm=resample_poly(pcm,48000//g,sr//g,axis=0)
  rms=max(float(np.sqrt(np.mean(pcm.astype(float)**2))),1e-6);tracks.append(pcm*min(8,10**(db/20)/rms))
 bed=sum(tracks)
 if data.get('affirmation_mode'):bed*=min(1,.16/max(float(np.max(np.abs(bed))),1e-6))
 sf.write(out/'production-bed.wav',bed,48000,subtype='PCM_16')
 # Ten seconds overlap makes the loop seam smooth; keep the central 60 seconds.
 # Blend the previous tail into its beginning rather than looping a faded bed.
 n=48000*5;r=np.linspace(0,1,n)[:,None]
 join=bed[60*48000:65*48000]*(1-r)+bed[:n]*r
 a=np.concatenate([join,bed[n:60*48000]])
 bed_rms=float(np.sqrt(np.mean(a.astype(float)**2)))
 sf.write(out/'production-loop.wav',a,48000,subtype='PCM_16')
 seconds=data['seconds']
 target=out/'production-audio.m4a';pending=out/'production-audio.partial.m4a'
 print(json.dumps(dict(stage='audio_encoding',seconds=seconds)),flush=True)
 subprocess.run(['ffmpeg','-v','error','-y','-stream_loop','-1','-i',str(out/'production-loop.wav'),'-t',str(seconds),'-af',f'afade=t=in:d=4,afade=t=out:st={seconds-5}:d=5,alimiter=limit=0.89:level=false','-c:a','aac','-b:a','192k',str(pending)],check=True,timeout=1800)
 report=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(pending)]))
 stream=next(x for x in report['streams'] if x['codec_type']=='audio')
 if abs(float(report['format']['duration'])-seconds)>.1 or stream['channels']!=2 or int(stream['sample_rate'])!=48000:
  raise ValueError('Encoded production audio failed duration/stereo validation')
 pending.replace(target)
 if data.get('affirmation_mode'):
  voice=out/'affirmation-voice.wav'
  if not voice.is_file():raise ValueError('Female affirmation voice is required; refusing instrumental-only fallback')
  import hashlib
  receipt=json.loads((out/'affirmation-voice-report.json').read_text())
  with voice.open('rb') as handle:actual_voice=hashlib.file_digest(handle,'sha256').hexdigest()
  if data.get('hook') and [r.get('start') for r in receipt.get('utterances',[])]!=[0]+[r['start'] for r in data['affirmations']]:raise ValueError('Narration timings differ from the generated hook and ten-second affirmation plan')
  if receipt.get('sha256')!=actual_voice or len(receipt.get('utterances',[]))!=narration_count(data):raise ValueError('Narration checksum/count differs from generated voice receipt')
  voice_levels=[r.get('rms',0) for r in receipt['utterances']]
  if data['affirmation_mode']==MODE and (not voice_levels or min(voice_levels)<bed_rms*2):raise ValueError('Voice must be at least 6 dB above the constant background bed')
  mix_filter=MIX_FILTER
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(voice),'-i',str(target),'-filter_complex',mix_filter,'-map','[mix]','-t',str(seconds),'-ar','48000','-ac','2','-c:a','aac','-b:a','192k',str(pending)],check=True,timeout=1800)
  pending.replace(target)
  final=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(target)]))
  audio=next(s for s in final['streams'] if s['codec_type']=='audio')
  if abs(float(final['format']['duration'])-seconds)>.1 or audio['channels']!=2 or int(audio['sample_rate'])!=48000:raise ValueError('Spoken master duration/stereo verification failed')
 if data.get('affirmation_mode'):
  from asmr.plan import atomic
  with target.open('rb') as handle:master_hash=__import__('hashlib').file_digest(handle,'sha256').hexdigest()
  atomic(out/'affirmation-mix-report.json',dict(voice_sha256=actual_voice,audio_sha256=master_hash,seconds=seconds,utterances=narration_count(data),ducked=False,voice_rms_target=.18,background_gain_automated=False,bed_rms=bed_rms,minimum_voice_rms=min(voice_levels)))
 print(json.dumps(dict(stage='audio_verified',seconds=seconds,channels=2,sample_rate=48000)),flush=True)

def label_clip(base,target,text,*,intro=False,credits=False):
 from .editing import title_overlay,credit_overlay
 reader=subprocess.Popen(['ffmpeg','-v','error','-i',str(base),'-an','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=subprocess.PIPE)
 writer=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-video_track_timescale','24000',str(target)],stdin=subprocess.PIPE)
 try:
  for frame in range(240):
   raw=reader.stdout.read(1280*720*3)
   if len(raw)!=1280*720*3:raise ValueError('Incomplete reusable clip for chapter label')
   im=Image.frombytes('RGB',(1280,720),raw)
   if credits:im=credit_overlay(im,text)
   elif frame<144:im=title_overlay(im,text,frame/24,duration=6)
   if intro and frame<48:im=Image.blend(Image.new('RGB',im.size),im,frame/48)
   raw=im.tobytes()
   writer.stdin.write(raw)
 finally:reader.stdout.close();writer.stdin.close()
 if reader.wait()!=0 or writer.wait()!=0:raise RuntimeError('Chapter label encoding failed')

def assemble(out):
 data=json.loads((out/'plan.json').read_text());rows=data['timeline']
 if data.get('affirmation_mode'):
  from .affirmations import validate as validate_affirmations
  validate_affirmations(data)
  mix=json.loads((out/'affirmation-mix-report.json').read_text())
  with (out/'production-audio.m4a').open('rb') as handle:audio_hash=__import__('hashlib').file_digest(handle,'sha256').hexdigest()
  from .affirmations import narration_count,MODE
  if mix.get('audio_sha256')!=audio_hash or mix.get('utterances')!=narration_count(data) or (data['affirmation_mode']==MODE and mix.get('ducked') is not False):raise ValueError('Verified spoken mix receipt required before assembly')
 seconds=data['seconds'];chapter_seconds=600 if seconds==1800 else 900;chapters=math.ceil(seconds/chapter_seconds)
 if seconds not in (1800,10800) or len(rows)!=seconds//10:raise ValueError('Unexpected production duration/timeline')
 for a,b in zip(rows,rows[1:]):
  if a['image']==b['image']:raise ValueError('Adjacent duplicate image in production timeline')
 labeled={}
 if data.get('editing_profile')=='nature-polish-v1':
  from .editing import font
  for chapter in range(chapters):
   slot=chapter*(chapter_seconds//10);row=rows[slot];base=out/f"clip-{row['image']:02d}-{row['variant']}.mp4"
   label=data['title'] if chapter==0 else data['chapter_titles'][chapter]
   labeled[slot]=out/f'chapter-labeled-{chapter:02d}.mp4'
   label_clip(base,labeled[slot],label,intro=chapter==0)
 if data.get('attribution_mode')=='video_outro':
  row=rows[-1];base=out/f"clip-{row['image']:02d}-{row['variant']}.mp4"
  labeled[len(rows)-1]=out/'sound-credit-outro.mp4'
  label_clip(base,labeled[len(rows)-1],data['sound_credit'],credits=True)
 with (out/'concat.txt').open('w') as f:
  for slot,row in enumerate(rows):
   path=labeled.get(slot) or out/f"clip-{row['image']:02d}-{row['variant']}.mp4"
   if not path.exists():raise ValueError('Missing reusable clip '+str(path))
   f.write("file '"+path.name+"'\n")
 target=out/('relaxation-episode.mp4' if seconds==1800 else 'relaxation-3-hours.mp4')
 def escaped(text):
  text=' '.join(text.split())
  for char in ['\\','=',';','#']:text=text.replace(char,'\\'+char)
  return text
 metadata=[';FFMETADATA1','title='+escaped(data['title'])]
 for i,title in enumerate(data['chapter_titles']):
  metadata.extend(['[CHAPTER]','TIMEBASE=1/1000',f'START={i*chapter_seconds*1000}',f'END={(i+1)*chapter_seconds*1000}','title='+escaped(title)])
 (out/'chapters.ffmeta').write_text('\n'.join(metadata)+'\n')
 subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','1','-i',str(out/'concat.txt'),'-i',str(out/'production-audio.m4a'),'-f','ffmetadata','-i',str(out/'chapters.ffmeta'),'-map_metadata','2','-map_chapters','2','-map','0:v:0','-map','1:a:0','-c','copy','-t',str(seconds),'-movflags','+faststart',str(target)],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',str(target)]))
 if abs(float(probe['format']['duration'])-seconds)>.1:raise ValueError('Wrong production draft duration')
 video=next(s for s in probe['streams'] if s['codec_type']=='video')
 if int(video['nb_frames'])!=seconds*24:raise ValueError('Wrong production video frame count')
 if len(probe.get('chapters',[]))!=chapters:raise ValueError('Embedded chapters are missing')
 images=[Image.open(out/f'scene-{i:02d}.png').convert('RGB') for i in range(len(data['scenes']))];thumbnail(out,images,data)
 (out/'chapters.txt').write_text(data['chapters']+'\n')
 with target.open('rb') as handle:video_hash=__import__('hashlib').file_digest(handle,'sha256').hexdigest()
 (out/'production-report.json').write_text(json.dumps(dict(seconds=seconds,frames=seconds*24,unique_images=len(data['scenes']),affirmation_mode=data.get('affirmation_mode'),narration_utterances=narration_count(data) if data.get('affirmation_mode') else 0,reusable_clips=len({(r['image'],r['variant']) for r in rows}),slots=len(rows),adjacent_duplicate_images=False,chapters=chapters,publication=False,attribution_mode=data.get('attribution_mode','description'),sound_credit=data.get('sound_credit',''),video_sha256=video_hash,editing_features=FEATURES if data.get('editing_profile')=='nature-polish-v1' else [],transitions='Two-second smooth dissolves baked into reusable clips'),indent=2))
def main(argv=None):
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['plan','images','clips','audio','assemble']);p.add_argument('--out',type=Path,default=Path('output/relaxation-production'));p.add_argument('--run-id',default='local');p.add_argument('--seconds',type=int,choices=[1800,10800],default=1800);p.add_argument('--index',type=int,choices=range(20),default=0);a=p.parse_args(argv);a.out.mkdir(parents=True,exist_ok=True)
 if a.stage=='plan':
  from .planning import generate
  result=generate(a.out,a.run_id,seed,seconds=a.seconds,image_count=100)
  if os.getenv('RELAXATION_AFFIRMATIONS_ENABLED')=='true':
   from .affirmations import add_plan
   result=add_plan(a.out,result)
  return result
 if a.stage=='images':return image_shard(a.out,a.index)
 if a.stage=='clips':return clip_shard(a.out,a.index)
 if a.stage=='audio':return audio_worker(a.out)
 if a.stage=='assemble':return assemble(a.out)
 raise ValueError('Unsupported production stage')

if __name__=='__main__':main()
