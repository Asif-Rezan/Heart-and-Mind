"""Relaxation content on Heart and Mind's existing guarded publication services."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
from asmr.plan import atomic,digest
from english_song.publication import enabled,backup_enabled,settings as song_settings
from storage import required,drive_retry
from .store import Store

MEDIA=('video.mp4','video.mp4.zst','thumbnail.jpg')
ESSENTIALS=('plan.json','metadata.json','production-report.json')
FACEBOOK_PAUSE_POLICY='owner-paused-2026-11-30'

CORE_CONFIG=('DRIVE_TOKEN_JSON','DRIVE_FOLDER_ID','YOUTUBE_TOKEN_JSON','EXPECTED_CHANNEL_ID')
FACEBOOK_CONFIG=('FACEBOOK_PAGE_ACCESS_TOKEN','FACEBOOK_PAGE_ID')

class ConfigurationError(RuntimeError):
 def __init__(self,fields):
  self.fields=list(fields)
  super().__init__('Required publication configuration is missing')

def missing_config(fields):return [name for name in fields if not os.getenv(name,'').strip()]
def require_config(fields):
 missing=missing_config(fields)
 if missing:raise ConfigurationError(missing)

def failure_record(stage,error):
 record=dict(stage=stage,error_type=type(error).__name__)
 from .inputs import MissingInputs
 if isinstance(error,MissingInputs):
  record.update(code='publication_inputs_incomplete',files=error.names);return record
 if isinstance(error,FileNotFoundError):
  known={'plan.json','metadata.json','production-report.json','video.mp4','relaxation-3-hours.mp4','relaxation-episode.mp4','thumbnail.jpg','ffprobe','ffmpeg'}
  name=Path(str(error.filename or '')).name
  record.update(code='publication_input_missing',file=name if name in known else 'unrecognized_input');return record
 from .archive import ArchiveError
 if isinstance(error,ArchiveError):
  record.update(code='lossless_archive_failed',operation=error.operation);return record
 safe_runtime={'Free storage allowance nearly full; no paid upgrade will be requested':'drive_storage_full','Cannot verify free storage allowance; stop before upload':'drive_quota_unknown','Wrong Drive account':'drive_account_mismatch','Workflow storage must be private to its owner':'drive_privacy_guard','Drive upload checksum or size verification failed':'drive_checksum_failed','Duplicate checkpoint files require reconciliation':'duplicate_drive_checkpoint','Drive file ID differs from reserved upload identity':'drive_upload_identity_mismatch'}
 if type(error) is RuntimeError and str(error) in safe_runtime:
  record.update(code=safe_runtime[str(error)]);return record
 if isinstance(error,ConfigurationError):record.update(code='missing_configuration',fields=error.fields)
 else:
  from google.auth.exceptions import RefreshError
  if isinstance(error,RefreshError):record.update(code='google_authorization_refresh_failed',action='Renew this repository Google OAuth credentials')
  else:
   status=getattr(getattr(error,'resp',None),'status',None)
   if isinstance(status,int):record.update(code='platform_api_failed',http_status=status)
 return record

def settings():
 result=song_settings();result.update(paid_product_placement=False)
 return result

def base(episode):
 if not re.fullmatch(r'[0-9]+',str(episode)):raise ValueError('Original numeric Actions episode ID required')
 return 'relaxation/runs/'+str(episode)

def validate(plan, metadata):
    if plan.get('seconds') not in (1800,10800) or len(plan.get('scenes', [])) != 100:
        raise ValueError('Expected a complete supported production episode')
    if metadata != plan['youtube'] or plan.get('nature_backend') != 'field_recording':
        raise ValueError('Metadata or licensed rain source mismatch')
    if metadata['snippet'].get('categoryId')!='10' or metadata.get('status',{}).get('containsSyntheticMedia') is not True or metadata.get('status',{}).get('selfDeclaredMadeForKids') is not False or metadata.get('paidProductPlacementDetails',{}).get('hasPaidProductPlacement') is not False:
        raise ValueError('Incorrect Music category, AI, audience or paid promotion disclosure')
    if plan.get('packaging_version',1)>=2:
        snippet,status=metadata['snippet'],metadata['status']
        if (snippet.get('categoryId')!='10' or snippet.get('defaultLanguage')!='en' or snippet.get('defaultAudioLanguage')!='en'
                or status.get('selfDeclaredMadeForKids') is not False or status.get('containsSyntheticMedia') is not True
                or metadata.get('paidProductPlacementDetails',{}).get('hasPaidProductPlacement') is not False):
            raise ValueError('Incorrect relaxation upload language/category/disclosure settings')
        if not re.search(r'\b(SOOTHING|SERENE|PEACEFUL|CALM|TRANQUIL|DREAMY)\b',snippet['title']):
            raise ValueError('Relaxation title needs a relevant uppercase mood power word')
        tags=snippet.get('tags',[])
        if not 8<=len(tags)<=15 or len(','.join(tags))>450 or len(set(t.lower() for t in tags))!=len(tags) or len(snippet['description'])>5000:
            raise ValueError('Invalid relaxation search metadata budget')
    if plan.get('seconds')==1800:
        from .affirmations import validate as validate_affirmations
        validate_affirmations(plan)
    credit=plan.get('sound_credit','') if plan.get('attribution_mode')=='video_outro' else metadata['snippet']['description']
    if 'alex36917' not in credit or plan['chapters'] not in metadata['snippet']['description']:
        raise ValueError('Rain attribution and chapters are required')


def verify_media(root,plan):
 from PIL import Image
 source=root/'video.mp4'
 report=json.loads((root/'production-report.json').read_text())
 with source.open('rb') as f:actual_hash=hashlib.file_digest(f,'sha256').hexdigest()
 from .affirmations import narration_count
 if plan.get('affirmation_mode') and (report.get('affirmation_mode')!=plan['affirmation_mode'] or report.get('narration_utterances')!=narration_count(plan)):raise ValueError('Spoken affirmation assembly receipt missing')
 if report.get('video_sha256')!=actual_hash:raise ValueError('Rendered relaxation video checksum differs from assembly receipt')
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',str(source)]))
 video=next(s for s in probe['streams'] if s['codec_type']=='video')
 if abs(float(probe['format']['duration'])-plan['seconds'])>.1 or (video['width'],video['height'])!=(1280,720) or len(probe.get('chapters',[]))!=(3 if plan['seconds']==1800 else ((plan['seconds']+899)//900)):raise ValueError('Full relaxation video duration/resolution/chapters invalid')
 with Image.open(root/'thumbnail.jpg') as image:
  if image.size!=(1920,1080) or (root/'thumbnail.jpg').stat().st_size>=2000000:raise ValueError('Invalid relaxation thumbnail')

def preflight():
 if not enabled('PUBLISH_ENABLED'):return {'publishing':False}
 require_config(CORE_CONFIG)
 print(json.dumps(dict(stage='preflight',check='youtube_channel')),flush=True)
 from pipeline import youtube_client
 client=youtube_client()
 channels=client.channels().list(part='status',mine=True).execute(num_retries=3).get('items',[])
 if len(channels)!=1 or channels[0].get('status',{}).get('longUploadsStatus') in ('disallowed','eligible'):raise ValueError('Enable long YouTube uploads before production')
 store=Store()
 reconcile_published(Path('output/relaxation-production'),store)
 report=dict(publishing=True,youtube='verified',drive='verified',facebook_required=enabled('FACEBOOK_ENABLED'),facebook='not_requested')
 if enabled('FACEBOOK_ENABLED'):
  missing=missing_config(FACEBOOK_CONFIG)
  if missing:
   report.update(facebook='configuration_pending',missing=missing)
   print('::warning::Facebook publication is pending missing configuration: '+', '.join(missing)+'. YouTube generation/publication can continue; Drive cleanup remains blocked until required Facebook publication is verified.',flush=True)
  else:
   import facebook_publish as fb
   fb.PAGE_ID=required('FACEBOOK_PAGE_ID');fb.Facebook(required('FACEBOOK_PAGE_ACCESS_TOKEN')).verify_page()
   report['facebook']='verified'
 return report

def backup(root,episode,plan,store,state,save):
 identity=digest(plan)
 if state and state.get('identity')!=identity:raise ValueError('Saved relaxation source identity differs')
 if not state:state.update(identity=identity,media=[],deleted=[],youtube={},facebook={},facebook_required=enabled('FACEBOOK_ENABLED'))
 save()
 # Existing raw manifests remain recoverable. New backups preserve exact MP4 bytes
 # with long-range compression instead of reducing video quality or bypassing quota.
 archive_info={}
 video_name='video.mp4' if any(x['name']=='video.mp4' for x in state['media']) else 'video.mp4.zst'
 if video_name.endswith('.zst'):
  from .archive import pack
  print(json.dumps(dict(stage='lossless_backup_compression')),flush=True)
  archive_info=pack(root/'video.mp4',root/video_name)
  atomic(root/'backup-report.json',dict(original_bytes=archive_info['source_size'],compressed_bytes=archive_info['size'],lossless_verified=True))
  print(json.dumps(dict(stage='lossless_backup_verified',**archive_info)),flush=True)
 pending_bytes=0
 for name in (video_name,'thumbnail.jpg'):
  path=root/name;item=next((x for x in state['media'] if x['name']==name),None)
  if not item or not store.verified(item['id'],base(episode)+'/'+name,item['size'],item['md5']):pending_bytes+=path.stat().st_size
 if pending_bytes:
  try:store.check_quota(pending_bytes)
  except RuntimeError as error:
   if str(error)!='Free storage allowance nearly full; no paid upgrade will be requested':raise
   reconcile_published(root,store,current_episode=episode)
   store.check_quota(pending_bytes)
 for name in (video_name,'thumbnail.jpg'):
  path=root/name;key=base(episode)+'/'+name
  with path.open('rb') as f:md5=hashlib.file_digest(f,'md5').hexdigest()
  item=next((x for x in state['media'] if x['name']==name),None)
  if item:
   if item['md5']!=md5 or item['size']!=path.stat().st_size:raise ValueError('Relaxation backup source changed')
   if store.verified(item['id'],key,item['size'],md5):continue
  remote=store.upload(path,key)
  state['media']=[x for x in state['media'] if x['name']!=name]
  state['media'].append(dict(name=name,key=key,id=remote['id'],size=path.stat().st_size,md5=md5,**({k:v for k,v in archive_info.items() if k!='size'} if name.endswith('.zst') else {})));save()
 for name in ESSENTIALS:store.save(base(episode)+'/'+name,json.loads((root/name).read_text()))
 state['backup_complete']=True;save()
 return state

def restore_video(root,episode,store,state):
 item=next(x for x in state['media'] if x['name'] in ('video.mp4','video.mp4.zst'))
 if item['key']!=base(episode)+'/'+item['name']:raise ValueError('Unsafe video restore path')
 path=root/item['name'];store.download(item['id'],path)
 with path.open('rb') as f:actual=hashlib.file_digest(f,'md5').hexdigest()
 if actual!=item['md5']:raise ValueError('Restored relaxation media checksum mismatch')
 if item['name'].endswith('.zst'):
  from .archive import unpack
  unpack(path,root/'video.mp4',item['source_sha256'],item['source_size'])
 return root/'video.mp4'

def cleanup(root,episode,store,state,save):
 if not enabled('PUBLISH_ENABLED') or not enabled('CLEANUP_ENABLED'):return {'disabled':True}
 from pipeline import youtube_client
 from upload_settings import verified_phase
 part=state.get('youtube',{})
 if not state.get('backup_complete') or part.get('phase')!='published' or not part.get('thumbnail_uploaded'):raise ValueError('Verified public video/thumbnail and backup required before cleanup')
 remote=youtube_client().videos().list(part='snippet,status,processingDetails,contentDetails,paidProductPlacementDetails',id=part['video_id']).execute(num_retries=3).get('items',[])
 if len(remote)!=1 or remote[0].get('id')!=part['video_id'] or verified_phase(remote[0],part['upload_body'],required('EXPECTED_CHANNEL_ID'),part.get('synthetic_disclosure_receipt'),tag_receipt=part.get('tag_verification_receipt'))!='published':raise ValueError('Fresh public-HD YouTube verification failed; retain Drive media')
 # Explicit owner pause applies to old checkpoints only after fresh YouTube
 # verification. A false/missing Facebook flag alone never waives old policy.
 if state['facebook_required'] and not enabled('FACEBOOK_ENABLED') and os.getenv('RELAXATION_FACEBOOK_PAUSE_POLICY')==FACEBOOK_PAUSE_POLICY:
  state['facebook_policy_change']=dict(previous_required=True,required=False,reason=FACEBOOK_PAUSE_POLICY)
  state['facebook_required']=False;save()
 if state['facebook_required']:
  import facebook_publish as fb
  fb.PAGE_ID=required('FACEBOOK_PAGE_ID');api=fb.Facebook(required('FACEBOOK_PAGE_ACCESS_TOKEN'));api.verify_page()
  if not state['facebook'].get('video_id') or not fb.verify_remote(api.status(state['facebook']['video_id']),state['facebook']):raise ValueError('Fresh Facebook verification failed; retain Drive media')
 seen=set()
 for item in state['media']:
  if item['name'] not in MEDIA or item['key']!=base(episode)+'/'+item['name'] or item['id'] in seen:raise ValueError('Unsafe relaxation cleanup manifest')
  seen.add(item['id'])
 for item in state['media']:
  if item['id'] in state['deleted']:continue
  try:
   r=drive_retry(lambda:store.client.files().get(fileId=item['id'],fields='id,name,parents,mimeType,appProperties,size,md5Checksum').execute())
   if (r.get('id')!=item['id'] or r.get('name')!=item['key'].replace('/','__') or store.folder not in r.get('parents',[]) or r.get('appProperties',{}).get('workflow_key')!=hashlib.sha256(item['key'].encode()).hexdigest() or r.get('mimeType')=='application/vnd.google-apps.folder' or str(r.get('size'))!=str(item['size']) or r.get('md5Checksum')!=item['md5']):raise ValueError('Changed or unsafe relaxation cleanup target')
   store.check_private(item['id']);drive_retry(lambda:store.client.files().delete(fileId=item['id']).execute())
  except Exception as error:
   if getattr(getattr(error,'resp',None),'status',None)!=404:raise
  state['deleted'].append(item['id']);save()
 state['cleanup_complete']=True;save()
 report=dict(episode=episode,cleanup_complete=True,deleted_files=len(state['deleted']),reclaimed_bytes=sum(x['size'] for x in state['media'] if x['id'] in state['deleted']),retained=list(ESSENTIALS)+['state.json','relaxation/ideas.json'])
 atomic(root/'cleanup-report.json',report)
 if os.getenv('GITHUB_STEP_SUMMARY'):
  with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:f.write('## Verified Heart and Mind Drive cleanup\n'+json.dumps(report)+'\n')
 return report

def reconcile_published(root,store,current_episode=None):
 """Reclaim only history-indexed, freshly verified published relaxation media."""
 if not enabled('PUBLISH_ENABLED') or not enabled('CLEANUP_ENABLED'):return {'disabled':True}
 report=dict(cleaned=[],blocked=[])
 history=store.load('relaxation/ideas.json',[])
 if not isinstance(history,list):raise ValueError('Invalid relaxation history index')
 seen=set()
 for entry in history[-200:]:
  episode=str(entry.get('run_id','')) if isinstance(entry,dict) else ''
  if not re.fullmatch(r'[0-9]+',episode) or episode==str(current_episode) or episode in seen:continue
  seen.add(episode);key=base(episode)+'/state.json';state=store.load(key,{})
  if not state.get('backup_complete') or state.get('cleanup_complete') or state.get('youtube',{}).get('phase')!='published':continue
  def save():store.save(key,state)
  try:
   result=cleanup(Path(root)/'prior-publications'/episode,episode,store,state,save)
   report['cleaned'].append(dict(episode=episode,reclaimed_bytes=result['reclaimed_bytes']))
  except (ValueError,ConfigurationError) as error:
   report['blocked'].append(dict(episode=episode,error_type=type(error).__name__))
 atomic(Path(root)/'prior-cleanup-report.json',report)
 print(json.dumps(dict(stage='prior_publication_cleanup',**report)),flush=True)
 return report

def diagnose(episode):
 store=Store()
 quota=drive_retry(lambda:store.client.about().get(fields='storageQuota').execute())['storageQuota']
 limit=min(int(quota.get('limit',0)),15*1024**3);usage=int(quota.get('usage',0))
 state=store.load(base(episode)+'/state.json',{})
 report=dict(episode=episode,drive_usage_bytes=usage,drive_effective_limit_bytes=limit,drive_available_bytes=max(0,limit-usage),backup_state_exists=bool(state),backup_complete=state.get('backup_complete',False),backup_media_count=len(state.get('media',[])),backup_media_bytes=sum(x.get('size',0) for x in state.get('media',[])),youtube_upload_started=bool(state.get('youtube',{}).get('upload_started')),youtube_id_saved=bool(state.get('youtube',{}).get('video_id')),youtube_phase=state.get('youtube',{}).get('phase','not_started'),facebook_required=state.get('facebook_required'),facebook_id_saved=bool(state.get('facebook',{}).get('video_id')))
 print(json.dumps(report),flush=True)
 return report

def run(stage,episode,root):
 base(episode)
 if stage=='diagnose':
  report=diagnose(episode);atomic(Path(root)/'publication-diagnostics.json',report);return report
 if stage=='preflight':
  report=preflight();atomic(Path(root)/'preflight-report.json',report)
  return report
 if stage=='facebook':
  if not enabled('PUBLISH_ENABLED') or not enabled('FACEBOOK_ENABLED'):return {'disabled':True,'reason':'facebook_paused'}
  require_config(FACEBOOK_CONFIG)
 if not backup_enabled():return {'disabled':True}
 root=Path(root);root.mkdir(parents=True,exist_ok=True);store=Store();key=base(episode)+'/state.json';state=store.load(key,{})
 def save():atomic(root/'publication.json',state);store.save(key,state)
 if stage=='restore':
  if not state.get('backup_complete'):raise ValueError('No complete relaxation backup for recovery')
  for name in ESSENTIALS:atomic(root/name,store.load(base(episode)+'/'+name,{}))
  for item in state['media']:
   if item['name'] not in MEDIA or item['key']!=base(episode)+'/'+item['name']:raise ValueError('Unsafe restore path')
   store.download(item['id'],root/item['name'])
   with (root/item['name']).open('rb') as f:checksum=hashlib.file_digest(f,'md5').hexdigest()
   if checksum!=item['md5']:raise ValueError('Restored relaxation media checksum mismatch')
  if any(x['name']=='video.mp4.zst' for x in state['media']):
   from .archive import unpack
   item=next(x for x in state['media'] if x['name']=='video.mp4.zst')
   unpack(root/item['name'],root/'video.mp4',item['source_sha256'],item['source_size'])
  return {'restored':True}
 if stage=='youtube':
  if state.get('youtube',{}).get('phase')=='published':return state['youtube']
  if state.get('youtube',{}).get('upload_started') and not state['youtube'].get('video_id'):raise ValueError('Ambiguous YouTube upload requires reconciliation; refusing duplicate')
  plan=json.loads((root/'plan.json').read_text());metadata=json.loads((root/'metadata.json').read_text());validate(plan,metadata)
  if plan!=store.load(f'relaxation/production-drafts/{episode}/plan.json',None):raise ValueError('AI plan differs from original Drive checkpoint')
  source=root/('relaxation-episode.mp4' if (root/'relaxation-episode.mp4').exists() else 'relaxation-3-hours.mp4');target=root/'video.mp4'
  from .inputs import MissingInputs
  missing=[name for name in (*ESSENTIALS,'thumbnail.jpg') if not (root/name).is_file()]
  if not source.is_file() and not target.is_file():missing.append(source.name)
  if missing:raise MissingInputs(missing)
  if not target.exists():os.link(source,target)
  verify_media(root,plan)
  backup(root,episode,plan,store,state,save)
  if not enabled('PUBLISH_ENABLED'):return state
  from pipeline import youtube_client,publish
  publish(youtube_client(),root,metadata['snippet'],state['youtube'],save,settings=settings(),metadata=metadata['snippet'])
  return state['youtube']
 if stage=='facebook':
  if not enabled('PUBLISH_ENABLED') or not enabled('FACEBOOK_ENABLED'):return {'disabled':True}
  if state.get('youtube',{}).get('phase')!='published':raise ValueError('Verified public YouTube publication required')
  restore_video(root,episode,store,state)
  import facebook_publish as fb
  fb.PAGE_ID=required('FACEBOOK_PAGE_ID');snippet=state['youtube']['upload_body']['snippet']
  fb.publish(fb.Facebook(required('FACEBOOK_PAGE_ACCESS_TOKEN')),root/'video.mp4','video',dict(title=snippet['title'],description=snippet['description']),None,state['facebook'],save,attempts=240)
  return state['facebook']
 return cleanup(root,episode,store,state,save)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['preflight','youtube','facebook','cleanup','restore','diagnose']);p.add_argument('--episode',required=True);p.add_argument('--root',type=Path,default=Path('output/relaxation-production'));a=p.parse_args()
 try:print(json.dumps(run(a.stage,a.episode,a.root)))
 except Exception as error:
  # Never print API bodies, authorization strings or local credentials.
  report=failure_record(a.stage,error)
  atomic(a.root/'publication-failure.json',report)
  if os.getenv('GITHUB_STEP_SUMMARY'):
   with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as summary:
    summary.write('## Publication requires attention\n'+json.dumps(report)+'\n')
    if report.get('code')=='missing_configuration' and a.stage=='facebook':
     summary.write('Facebook is pending: configure this repository FACEBOOK_PAGE_ACCESS_TOKEN secret and FACEBOOK_PAGE_ID variable, then recover stage facebook using the original episode ID. Existing YouTube publication is preserved; Drive cleanup remains blocked.\n')
  print(json.dumps(report),flush=True);raise SystemExit(1)
