"""Shared natural photographic direction; historical checkpoints retain their style."""
STYLE_ID='natural-photorealistic-v1'
ART_DIRECTION=('Ultra-realistic professional nature photography, lifelike foliage and rocks, '
 'natural botanical detail, physically plausible water and rain, realistic soft daylight, '
 'subtle atmospheric depth, authentic camera perspective and fine photographic textures. '
 'Beautiful pristine jungle landscape, layered habitat-appropriate rainforest canopy, natural emerald and olive greens, realistic leaf colour variation, no orange/teal filter. Balanced exposure, true-to-life greens, believable reflections and gentle natural colour variation. '
 'Looks like a real location photographed with a high-quality camera, not rendered artwork. '
 'Tranquil outdoor scenery, no people, no text; avoid neon colours and excessive HDR.')

def negative_prompt(style_id):
 base='text, typography, watermark, logo, person, people, human, blurry, low quality, collage, border'
 if style_id=='bright-3d-storybook-v1':
  return base+', photograph, photorealistic, flat 2D art, sketch, dull desaturated colours, gloomy, underexposed, harsh neon, oversaturated highlights'
 return base+', cartoon, illustration, 3D render, CGI, storybook, painting, plastic foliage, artificial textures, neon, oversaturated, excessive HDR, extra animal limbs, fused animal bodies, duplicate animal heads, malformed animal anatomy, toy animals'


COMPOSITIONS=(
 'Wide river bend with an open reflective channel and distant layered canopy',
 'Intimate macro of rain beads on a fern with a softly blurred forest behind',
 'Low view beside moss-covered roots and wet rounded stones',
 'Elevated view across a lush valley with a winding stream far below',
 'View beneath an arch of giant leaves toward a luminous forest clearing',
 'Close botanical study of orchids beside a softly reflecting pool',
 'Expansive canopy vista with an ancient emergent tree as the focal point',
 'Ground-level view along a shallow rocky stream with miniature cascades',
 'Side view of a broad still lagoon framed by hanging vines',
 'Forest-floor view of mushrooms, moss and fallen leaves beneath tall trunks',
 'Upward view through a cathedral of tree branches toward a soft grey sky',
 'Wide bank-side view with a fallen log creating a diagonal leading line',
)
