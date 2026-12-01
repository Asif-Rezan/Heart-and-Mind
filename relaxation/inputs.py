"""Validate the complete publication artifact before crossing job boundaries."""
import argparse,json
from pathlib import Path

ARTIFACT_FILES=('relaxation-3-hours.mp4','thumbnail.jpg','thumbnail-design.json','metadata.json','plan.json','chapters.txt','production-report.json','rain-provenance.json','nature-license.txt')

class MissingInputs(ValueError):
 def __init__(self,names):
  self.names=names
  super().__init__('Required publication files are missing')

def check(root):
 root=Path(root)
 missing=[name for name in ARTIFACT_FILES if not (root/name).is_file() or (root/name).stat().st_size==0]
 if missing:raise MissingInputs(missing)
 return {'publication_inputs':'verified','files':list(ARTIFACT_FILES)}

def rebuild_thumbnail(root):
 from PIL import Image
 from .preview import thumbnail
 root=Path(root);plan=json.loads((root/'plan.json').read_text());index=plan['thumbnail']['scene_index']
 if type(index) is not int or not 0<=index<len(plan['scenes']):raise ValueError('Invalid original thumbnail scene index')
 source=root/f'scene-{index:02d}.png'
 if not source.is_file():raise MissingInputs([source.name])
 images=[None]*len(plan['scenes'])
 with Image.open(source) as image:
  images[index]=image.convert('RGB');thumbnail(root,images,plan)
 return {'thumbnail':'rebuilt_from_original_scene','scene_index':index}

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('stage',choices=['check','rebuild-thumbnail']);parser.add_argument('--root',type=Path,default=Path('output/relaxation-production'));args=parser.parse_args()
 print(json.dumps(check(args.root) if args.stage=='check' else rebuild_thumbnail(args.root)))
