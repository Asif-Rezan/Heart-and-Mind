"""CPU neural nature images, instrumental music, rain audio and a one-minute film."""
import argparse,hashlib,json,math,os,subprocess,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageChops
from .art_style import negative_prompt
from .model_download import load_model
SECONDS=60;FPS=24;SIZE=(1280,720)
RAIN_MODEL='cvssp/audioldm-s-full-v2';RAIN_REV='feeb3d14203495a4b6ac0893cbdedb2159b4819c'
def seed(run,index):return int(hashlib.sha256(f'{run}:{index}'.encode()).hexdigest()[:8],16)%(2**31-1)
def plan(out,run):
 from .planning import generate
 return generate(out,run,seed)

def image_pipeline():
 from image_cpu import MODEL,REVISION
 import torch
 from diffusers import DiffusionPipeline,DPMSolverMultistepScheduler
 torch.set_num_threads(min(4,os.cpu_count() or 2))
 p=load_model(lambda: DiffusionPipeline.from_pretrained(MODEL,revision=REVISION,torch_dtype=torch.float32,use_safetensors=True,trust_remote_code=False,token=False))
 p.scheduler=DPMSolverMultistepScheduler.from_config(p.scheduler.config,algorithm_type='dpmsolver++',use_karras_sigmas=True)
 p.to('cpu');p.enable_attention_slicing();p.enable_vae_slicing()
 return p

def image(out,index,pipeline=None,make_depth=True):
 import torch
 data=json.loads((out/'plan.json').read_text());scene=data['scenes'][index]
 p=pipeline if pipeline is not None else image_pipeline()
 for attempt in range(3):
  with torch.inference_mode():r=p(scene['prompt'],negative_prompt=negative_prompt(data.get('art_style')),width=1024,height=576,num_inference_steps=20,guidance_scale=7,generator=torch.Generator(device='cpu').manual_seed(scene['seed']+attempt))
  if any(getattr(r,'nsfw_content_detected',None) or []):continue
  im=r.images[0];target=out/f'scene-{index:02d}.png';tmp=target.with_suffix('.partial.png');im.save(tmp)
  with Image.open(tmp) as check:
   check.load()
   if check.size!=(1024,576) or np.asarray(check).std()<3:raise ValueError('Invalid/blank AI image')
  tmp.replace(target)
  if pipeline is None:del p
  if make_depth:depth_mask(out,index,target)
  print('AI_IMAGE_READY',index,flush=True);return
 raise RuntimeError('Image safety checker rejected all three attempts; no fallback artwork')

def music(out):
 from music_cpu import generate_segment
 data=json.loads((out/'plan.json').read_text());state={}
 def save():(out/'music-state.json').write_text(json.dumps(state,indent=2))
 generate_segment(dict(_segment=True,prompt=data['music_prompt'],lyrics='[Instrumental]',duration=24,bpm=60,instrumental=True,language='en'),out/'music-original.wav',state,save)

def depth_mask(out,index,target):
 import torch
 from transformers import AutoImageProcessor,AutoModelForDepthEstimation
 model='depth-anything/Depth-Anything-V2-Small-hf';rev='5426e4f0f36572d16453bbda7a8389317b1bef99'
 proc=load_model(lambda: AutoImageProcessor.from_pretrained(model,revision=rev,token=False))
 net=load_model(lambda: AutoModelForDepthEstimation.from_pretrained(model,revision=rev,use_safetensors=True,token=False)).eval()
 with Image.open(target) as im:
  inputs=proc(images=im.convert('RGB'),return_tensors='pt')
 with torch.inference_mode():d=net(**inputs).predicted_depth[0].numpy()
 d=(d-d.min())/max(float(d.max()-d.min()),1e-6)
 Image.fromarray((d*255).astype('uint8')).resize((1024,576),Image.Resampling.BICUBIC).save(out/f'depth-{index:02d}.png')

def nature(out):
 data=json.loads((out/'plan.json').read_text())
 if data.get('nature_backend')=='field_recording':
  from .field_rain import prepare
  return prepare(out,data['run_id'])
 import torch,soundfile as sf
 from scipy.signal import butter,sosfiltfilt
 from diffusers import AudioLDMPipeline
 torch.set_num_threads(min(4,os.cpu_count() or 2))
 data=json.loads((out/'plan.json').read_text())
 p=AudioLDMPipeline.from_pretrained(RAIN_MODEL,revision=RAIN_REV,torch_dtype=torch.float32,use_safetensors=True,trust_remote_code=False,token=False).to('cpu');p.enable_attention_slicing()
 selected=[];reviews=[]
 for take in range(4):
  with torch.inference_mode():
   audio=p(data['rain_prompt'],negative_prompt='speech, voices, singing, melody, music, thunder, loud bangs, distortion, crackling, clicks',num_inference_steps=40,audio_length_in_s=15.,guidance_scale=2.5,generator=torch.Generator(device='cpu').manual_seed(seed(data['run_id'],99+take))).audios[0]
  audio=np.asarray(audio,dtype=np.float32)
  try:validate_audio(audio,16000,15)
  except ValueError as error:
   reviews.append(dict(take=take,accepted=False,error=str(error)))
   (out/'rain-review.json').write_text(json.dumps(dict(candidates=reviews),indent=2));continue
  sf.write(out/f'rain-take-{take:02d}.wav',audio,16000,subtype='PCM_16')
  # Select a steady 10-second window: reject silence, extreme peaks and unstable energy.
  best=None
  for offset in range(0,5):
   clip=audio[offset*16000:(offset+10)*16000];score,valid=rain_score(clip,16000)
   if valid and (best is None or score<best[0]):best=(score,offset,clip)
  reviews.append(dict(take=take,accepted=best is not None,score=best[0] if best else None,offset=best[1] if best else None))
  if best is not None:
   clip=sosfiltfilt(butter(2,[90,5800],btype='bandpass',fs=16000,output='sos'),best[2]).astype('float32')
   # Soft peak control rather than hard clipping; final gain stays below the piano.
   rms=max(float(np.sqrt(np.mean(clip**2))),1e-6);clip=np.tanh(clip/(rms*8))*(rms*8)
   selected.append((best[0],clip))
  (out/'rain-review.json').write_text(json.dumps(dict(candidates=reviews),indent=2))
  if len(selected)>=3:break
 if len(selected)<3:raise RuntimeError('Insufficient steady AI rain takes; preserve candidates for review')
 selected.sort(key=lambda item:item[0]);clips=[c for _,c in selected[:3]]
 sf.write(out/'rain-original.wav',overlap(clips,16000,4),16000,subtype='PCM_16')
 (out/'rain-review.json').write_text(json.dumps(dict(candidates=reviews,selected=3,overlap_seconds=4,checks='signal-level screening only; naturalness and absence of voices still require listening'),indent=2))
 (out/'nature-license.txt').write_text(data['nature_license']+'\nSource: https://huggingface.co/'+RAIN_MODEL+'\n')
 print('THREE_AI_RAIN_TAKES_READY',flush=True)

def rain_score(clip,rate):
 windows=np.asarray([np.sqrt(np.mean(c.astype(float)**2)) for c in np.array_split(clip,20)])
 mean=float(windows.mean());rms=float(np.sqrt(np.mean(clip.astype(float)**2)))
 crest=float(np.max(np.abs(clip)))/max(rms,1e-8)
 variation=float(windows.std())/max(mean,1e-8)
 valid=mean>1e-5 and np.isfinite(clip).all() and crest<18 and variation<.8 and float(windows.min())>mean*.08
 return variation+crest*.03,valid

def overlap(clips,rate,fade_seconds):
 result=np.asarray(clips[0]);fade=round(rate*fade_seconds)
 for clip in clips[1:]:
  if min(len(result),len(clip))<=fade:raise ValueError('Clip shorter than crossfade')
  ramp=np.linspace(0,1,fade)
  if result.ndim==2:ramp=ramp[:,None]
  result=np.concatenate([result[:-fade],result[-fade:]*(1-ramp)+clip[:fade]*ramp,clip[fade:]])
 return result

def validate_audio(pcm,rate,expected):
 if rate<=0 or abs(len(pcm)/rate-expected)>1:raise ValueError('Unexpected generated audio duration')
 if not np.isfinite(pcm).all() or np.sqrt(np.mean(pcm.astype(float)**2))<1e-5:raise ValueError('Invalid or silent AI audio')

def extend(pcm,rate,seconds=60,fade_seconds=1.5):
 if pcm.ndim==1:pcm=np.column_stack([pcm,pcm])
 elif pcm.ndim==2 and pcm.shape[1]==1:pcm=np.repeat(pcm,2,axis=1)
 if pcm.shape[1]!=2:raise ValueError('Expected mono/stereo source')
 n=round(rate*seconds);fade=min(round(rate*fade_seconds),len(pcm)//4)
 if fade<2:raise ValueError('Clip too short for a smooth loop')
 ramp=np.linspace(0,1,fade)[:,None];result=pcm.copy()
 while len(result)<n:
  join=result[-fade:]*(1-ramp)+pcm[:fade]*ramp
  result=np.concatenate([result[:-fade],join,pcm[fade:]],axis=0)
 return result[:n]

def mixed_audio(out):
 import soundfile as sf
 from scipy.signal import resample_poly
 rate=48000;tracks=[]
 audio_plan=json.loads((out/'plan.json').read_text());version=audio_plan.get('version',1)
 for filename,expected,target_db in [('music-original.wav',24,-25),('rain-original.wav',audio_plan.get('rain_seconds',22 if version>=2 else 10),-31 if audio_plan.get('nature_backend')=='field_recording' else -33)]:
  pcm,sr=sf.read(out/filename,dtype='float32',always_2d=True);validate_audio(pcm,sr,expected)
  pcm=extend(pcm,sr,fade_seconds=4 if filename.startswith('rain') else 3);g=math.gcd(sr,rate);pcm=resample_poly(pcm,rate//g,sr//g,axis=0)
  rms=np.sqrt(np.mean(pcm.astype(float)**2));pcm*=min(8,10**(target_db/20)/rms);tracks.append(pcm)
 mix=sum(tracks);fade=rate*3;r=np.linspace(0,1,fade)[:,None];mix[:fade]*=r;mix[-fade:]*=r[::-1]
 peak=float(np.max(np.abs(mix)))
 if peak>.89:mix*=.89/peak
 sf.write(out/'relaxation-mix.wav',mix,rate,subtype='PCM_16')
 return dict(raw_mix_peak=peak,mixed_seconds=len(mix)/rate,sample_rate=rate)

def image_at(images,t,scenes=None):
 i=min(5,int(t//10));u=(t%10)/10
 def view(source,phase,kind):
  w,h=source.size;z=1.035+.02*(1-phase if kind=='zoom_out' else phase)
  cw,ch=w/z,h/z
  x=(w-cw)*({'pan_left':1-phase,'pan_right':phase}.get(kind,.5));y=(h-ch)*.5
  return source.transform(SIZE,Image.Transform.AFFINE,(cw/SIZE[0],0,x,0,ch/SIZE[1],y),resample=Image.Resampling.BICUBIC)
 kind=scenes[i].get('camera','zoom_in') if scenes else 'zoom_in';current=view(images[i],u,kind)
 if t%10>8 and i<5:
  fraction=((t%10)-8)/2;fraction=fraction*fraction*(3-2*fraction)
  current=Image.blend(current,view(images[i+1],0,scenes[i+1].get('camera','zoom_in') if scenes else 'zoom_in'),fraction)
 return current

def atmospheric(im,depth,t,scene,rng_points):
 # Nearer drops move faster and are more visible; distant layers get light mist.
 from PIL import ImageFilter
 d=depth.resize(SIZE,Image.Resampling.BILINEAR)
 far=ImageChops.invert(d).point(lambda x:round(x*.055))
 mist=Image.new('RGBA',SIZE,(210,226,222,0));mist.putalpha(far)
 im=im.convert('RGBA');im.alpha_composite(mist)
 layer=Image.new('RGBA',SIZE);draw=ImageDraw.Draw(layer)
 for x,y,speed in rng_points:
  xx=int((x+t*18)%SIZE[0]);yy=int((y+t*speed)%SIZE[1]);near=d.getpixel((xx,yy))/255
  draw.line((xx,yy,xx-2,yy+3+int(near*7)),fill=(209,226,229,round(8+near*24)),width=1)
 region=scene.get('water_region','none')
 if region!='none':
  # AI art direction bounds candidate water; image colour/texture rejects solid ground.
  small=im.convert('RGB').resize((320,180),Image.Resampling.BILINEAR)
  a=np.asarray(small,dtype=float);luma=a.mean(2)
  edges=np.asarray(small.convert('L').filter(ImageFilter.FIND_EDGES),dtype=float)
  xcenter={'lower_left':.25,'lower_center':.5,'lower_right':.75}[region]*SIZE[0]
  yy,xx=np.mgrid[:180,:320]
  region_mask=((xx-xcenter/4)/(320*.19))**2+((yy-180*.79)/(180*.14))**2<1
  water=region_mask & (edges<18) & (a[:,:,2]>a[:,:,0]*.75) & (luma>25)
  rings=Image.new('RGBA',SIZE);rd=ImageDraw.Draw(rings)
  for k in range(6):
   age=(t*.38+k*.157)%1;cx=xcenter+math.sin(k*21)*110;cy=SIZE[1]*(.73+(k%3)*.05);r=4+age*17
   rd.ellipse((cx-r,cy-r*.23,cx+r,cy+r*.23),outline=(205,225,222,int(25*(1-age))),width=1)
  mask=Image.fromarray((water*255).astype('uint8')).resize(SIZE,Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(4))
  rings.putalpha(ImageChops.multiply(rings.getchannel('A'),mask));layer.alpha_composite(rings)
 im.alpha_composite(layer);return im.convert('RGB')

def affirmation_thumbnail_image(out,pipeline,data):
 import torch
 prompt='Professional ultra-realistic nature photography, no people or faces, one striking natural focal point on the right, clean darker left third for text, luminous natural highlights, detailed foliage, realistic water reflections. Episode setting: '+data['environment']+'. '+data['thumbnail']['visual_prompt']
 for attempt in range(3):
  with torch.inference_mode():result=pipeline(prompt,negative_prompt='text, letters, watermark, cartoon, illustration, disfigured, nude, lingerie, seductive pose, person, face, portrait, human, animal, snake, violence, oversaturated, plastic, flat lighting, heavy fog',width=1024,height=576,num_inference_steps=24,guidance_scale=7,generator=torch.Generator(device='cpu').manual_seed(seed(data['run_id'],9800+attempt)))
  if any(getattr(result,'nsfw_content_detected',None) or []):continue
  im=result.images[0].convert('RGB')
  if im.size!=(1024,576) or np.asarray(im).std()<3:continue
  target=out/'thumbnail-source.png';tmp=out/'thumbnail-source.partial.png';im.save(tmp);tmp.replace(target);return
 raise ValueError('Affirmation thumbnail image failed validation; refusing unrelated scenery fallback')

def thumbnail(out,images,data):
 from PIL import ImageFilter,ImageStat,ImageEnhance
 import colorsys
 i=data['thumbnail']['scene_index']
 if data.get('affirmation_mode')=='gentle-evening-affirmations-v2':
  with Image.open(out/'thumbnail-source.png') as source:im=source.convert('RGB').resize((1920,1080),Image.Resampling.LANCZOS)
 else:im=images[i].resize((1920,1080),Image.Resampling.LANCZOS)
 # Thumbnail-only punch: video images retain natural photographic colours.
 im=ImageEnhance.Color(im).enhance(1.18)
 im=ImageEnhance.Contrast(im).enhance(1.12)
 im=ImageEnhance.Brightness(im).enhance(1.06)
 headline=data['thumbnail']['headline'].upper();fontpath=next(p for p in [Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')] if p.exists())
 draw=ImageDraw.Draw(im)
 for size in range(205,89,-2):
  f=ImageFont.truetype(str(fontpath),size);lines=['']
  for word in headline.split():
   candidate=(lines[-1]+' '+word).strip()
   if draw.textlength(candidate,font=f)>1000 and lines[-1]:lines.append(word)
   else:lines[-1]=candidate
  if len(lines)<=3 and max(draw.textlength(line,font=f) for line in lines)<=1000:break
 height=len(lines)*(f.size+25)
 candidates=[(90,65),(90,1080-height-(190 if data.get('affirmation_mode') else 85))]
 chosen=(90,250) if data['thumbnail'].get('visual_style')=='nature-benefit-v3' else min(candidates,key=lambda p:ImageStat.Stat(im.crop((p[0],p[1],p[0]+1700,p[1]+height)).convert('L').filter(ImageFilter.FIND_EDGES)).mean[0])
 # Soft local shade improves mobile readability without an opaque text card.
 shade=Image.new('RGBA',im.size);sd=ImageDraw.Draw(shade)
 for y in range(max(0,chosen[1]-30),min(1080,chosen[1]+height+35)):
  distance=abs(y-(chosen[1]+height/2))/max(1,height/2+35)
  sd.line((0,y,1919,y),fill=(0,0,0,round(65*max(0,1-distance))),width=1)
 im=Image.alpha_composite(im.convert('RGBA'),shade).convert('RGB');draw=ImageDraw.Draw(im)
 colour=ImageStat.Stat(im.crop((chosen[0],chosen[1],chosen[0]+1700,chosen[1]+height))).mean[:3]
 hue=colorsys.rgb_to_hsv(*(v/255 for v in colour))[0]
 accent=tuple(round(v*255) for v in colorsys.hsv_to_rgb((hue+.5)%1,.38,1))
 for n,line in enumerate(lines):
  point=(chosen[0],chosen[1]+n*(f.size+25))
  draw.text(point,line,font=f,fill='white',stroke_width=13,stroke_fill='black')
  if n==0:
   draw.text(point,line.split()[0],font=f,fill=accent,stroke_width=13,stroke_fill='black')
 if data.get('affirmation_mode'):
  from .affirmations import LABEL
  label_font=ImageFont.truetype(str(fontpath),68)
  draw.text((90,970),LABEL,font=label_font,fill='white',stroke_width=5,stroke_fill='black')
 im.save(out/'thumbnail.jpg',quality=95)
 (out/'thumbnail-design.json').write_text(json.dumps(dict(headline=headline,audio_label=data['thumbnail'].get('audio_label'),scene_index=i,source=data['thumbnail'].get('source','video-scene'),visual_prompt=data['thumbnail'].get('visual_prompt'),placement=list(chosen),font_size=f.size,lines=lines,accent=list(accent),style='photographic scene, large invitation text, complementary keyword, no opaque card'),indent=2))

def compose(out):
 audio_report=mixed_audio(out)
 data=json.loads((out/'plan.json').read_text());images=[];depths=[]
 for i in range(6):
  with Image.open(out/f'scene-{i:02d}.png') as im:im.load();images.append(im.convert('RGB'))
  depth_path=out/f'depth-{i:02d}.png'
  if depth_path.exists():
   with Image.open(depth_path) as d:d.load();depths.append(d.convert('L'))
  elif data.get('version',1)>=2:raise ValueError('Missing generated depth mask')
  else:depths.append(Image.new('L',(1024,576),128))
 if 'thumbnail' in data:thumbnail(out,images,data)
 advanced=data.get('editing_profile')=='nature-polish-v1';renderers=[]
 if advanced:
  from .editing import SceneRenderer,ContinuousRain,render_sequence,title_overlay,FEATURES
  weather=ContinuousRain(seed(data['run_id'],9000))
  renderers=[SceneRenderer(im,d,scene,seed(data['run_id'],1200+i)) for i,(im,d,scene) in enumerate(zip(images,depths,data['scenes']))]
 rng=np.random.default_rng(seed(data['run_id'],801));points=[(float(rng.uniform(0,1280)),float(rng.uniform(0,720)),float(rng.uniform(100,240))) for _ in range(95)]
 started=time.monotonic()
 target=out/'rain-garden-60s.mp4';tmp=out/'rain-garden-60s.partial.mp4'
 cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','pipe:0','-i',str(out/'relaxation-mix.wav'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-af','alimiter=limit=0.89:level=false','-t','60','-movflags','+faststart',str(tmp)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 try:
  for f in range(SECONDS*FPS):
   t=f/FPS
   if advanced:
    im=render_sequence(renderers,data['scenes'],t,weather)
    if t<4:im=title_overlay(im,data['title'],t)
    elif int(t//10)>0 and t%10<2.5:im=title_overlay(im,data['scenes'][int(t//10)]['chapter'],t%10,duration=2.5)
   else:
    im=image_at(images,t,data['scenes']);depth=image_at(depths,t,data['scenes'])
    if data.get('version',1)>=2:im=atmospheric(im,depth,t,data['scenes'][min(5,int(t//10))],points)
   if data.get('attribution_mode')=='video_outro' and t>=50:
    from .editing import credit_overlay
    im=credit_overlay(im,data['sound_credit'])
   if t<2:im=Image.blend(Image.new('RGB',im.size),im,t/2)
   # No narration or persistent text; short titles fade away.
   proc.stdin.write(im.tobytes())
   if f%(FPS*10)==0:print('COMPOSE_SECONDS',f//FPS,flush=True)
 finally:proc.stdin.close()
 if proc.wait()!=0:raise RuntimeError('FFmpeg encoding failed')
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(tmp)]))
 video=next(s for s in probe['streams'] if s['codec_type']=='video')
 if (video['width'],video['height'])!=SIZE or int(video['nb_frames'])!=1440 or abs(float(probe['format']['duration'])-60)>.05:raise ValueError('Final preview dimensions/duration mismatch')
 subprocess.run(['ffmpeg','-v','error','-i',str(tmp),'-f','null','-'],check=True)
 tmp.replace(target)
 report=dict(seconds=60,frames=1440,resolution=SIZE,scene_change_seconds=10,ai_images=6,source_image_resolution=[1024,576],dissolve_seconds=2,depth_aware_effects=data.get('version',1)>=2,publish=False,compose_seconds=round(time.monotonic()-started,2),editing_features=FEATURES if advanced else [],**audio_report)
 (out/'quality-report.json').write_text(json.dumps(report,indent=2))
 # One honest preview contact sheet for browsing the result.
 sheet=Image.new('RGB',(1280,1080))
 for i,im in enumerate(images):sheet.paste(im.resize((640,360)),((i%2)*640,(i//2)*360))
 sheet.save(out/'scene-preview.jpg',quality=92);print(json.dumps(report),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['plan','image','music','nature','compose']);p.add_argument('--out',type=Path,default=Path('output/relaxation-preview'));p.add_argument('--run-id',default='local');p.add_argument('--index',type=int,choices=range(100),default=0)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 if a.stage=='plan':plan(a.out,a.run_id)
 elif a.stage=='image':image(a.out,a.index)
 else:globals()[a.stage](a.out)
