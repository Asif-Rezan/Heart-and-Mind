"""Calm animal photography briefs, selected consistently with an episode habitat."""
REGIONS=(
 ('south_asia','a lush South Asian monsoon forest and peaceful forest-edge sanctuary garden',[
  ('snake','one relaxed tree python resting naturally on a thick branch'),
  ('elephant','one Asian elephant standing peacefully beside forest greenery'),
  ('cat','one adult domestic cat resting in a quiet outdoor forest-edge sanctuary garden'),
  ('wild_cat','one jungle cat resting naturally at the edge of dense vegetation'),
  ('bird','one hornbill perched on a natural branch'),
  ('monkey','one macaque sitting quietly among tree roots'),
  ('deer','one spotted deer in a peaceful fern clearing'),
  ('butterfly','one butterfly on a rain-wet tropical flower'),
  ('frog','one small tree frog resting on a wet leaf'),
  ('kingfisher','one kingfisher perched above a calm forest pool')]),
 ('amazon','a lush Amazon rainforest and quiet forest-edge sanctuary garden',[
  ('snake','one relaxed emerald tree boa resting on a natural branch'),
  ('wild_cat','one jaguar resting peacefully among shaded forest vegetation'),
  ('cat','one adult domestic cat resting in a quiet outdoor forest-edge sanctuary garden'),
  ('capybara','one capybara at a calm rainforest riverbank'),
  ('tapir','one lowland tapir in a green forest clearing'),
  ('bird','one toucan perched on a natural branch'),
  ('sloth','one sloth resting in the canopy'),
  ('monkey','one squirrel monkey resting on a thick branch'),
  ('butterfly','one blue morpho butterfly resting near tropical foliage'),
  ('frog','one small tree frog resting on a wet leaf')]),
 ('central_africa','a lush Central African rainforest and quiet forest-edge sanctuary garden',[
  ('snake','one relaxed African rock python resting naturally on a thick branch'),
  ('elephant','one African forest elephant standing peacefully beside forest greenery'),
  ('cat','one adult domestic cat resting in a quiet outdoor forest-edge sanctuary garden'),
  ('wild_cat','one leopard resting peacefully among shaded forest vegetation'),
  ('gorilla','one gorilla sitting quietly among forest plants'),
  ('mandrill','one mandrill resting naturally beside tree roots'),
  ('bird','one hornbill perched on a natural branch'),
  ('deer','one forest duiker in a peaceful green clearing'),
  ('butterfly','one butterfly resting on a rain-wet forest flower'),
  ('pangolin','one pangolin resting beside a mossy log')]),
)

def region_for(seed):return REGIONS[seed%len(REGIONS)]

def apply_wildlife(scenes,region):
 key,habitat,catalog=region
 for i,scene in enumerate(scenes):
  scene['wildlife_region']=key
  if i%3==2:
   scene['animal']='none';scene['animal_brief']='';continue
  animal,brief=catalog[(i//3*2+i%3)%len(catalog)]
  scene['animal']=animal;scene['animal_brief']=brief
  if animal=='cat':
   scene['composition_brief']='Peaceful outdoor forest-edge sanctuary garden path with natural foliage'
   scene['water_region']='none'
  elif animal in ('snake','bird','monkey','frog','kingfisher','sloth','butterfly'):
   # Keep each scene's distinct nature subject instead of replacing most
   # compositions with the same generic animal portrait.
   existing=scene.get('composition_brief','Natural forest setting')
   scene['composition_brief']=existing+'. Include the animal naturally within this scene, with realistic scale and clear habitat detail; avoid repeating the same centered animal portrait'
   scene['water_region']='none'
 return scenes
