# Heart and Mind — relaxing piano and natural rain

The active niche now matches `Asif-Rezan/youtube-motivation-automation`: three-hour
relaxation videos with original AI instrumental piano, quiet licensed recorded rain
and photorealistic Amazon-inspired jungle/nature scenery. AI generates a fresh
concept, searchable title/description/tags, scene prompts, thumbnail brief and
twelve chapter titles for every episode. Source generation was ported from commit
`6f11431`; Heart and Mind publishing/storage clients were retained.

## Video generation

- **3 hours**, 1280×720 at 24 fps; 1080 ten-second scene slots.
- **20 image workers × 5 images = 100 AI-generated source images**. Four gentle
  camera variants per image produce 400 reusable clips. Images repeat throughout
  the long video, with no adjacent repeated image.
- Photographic foliage, water, soft daylight and realistic natural colours; no
  storybook/CGI direction. Subtle depth motion, foliage/water/rain/mist overlays
  and two-second dissolves follow the reference compositor. AI images are still
  images with 2.5D effects, not fully reconstructed 3D scenes.
- ACE-Step creates fresh **instrumental piano**, not English singing/narration.
  Short piano/rain beds are crossfaded and reused across three hours; this is not
  three hours of distinct musical composition. Rain is the reference's verified
  CC BY field recording, not an unreliable newly synthesized rain clip.
- Bright 1920×1080 Python thumbnail, episode-specific short text, contrast-aware
  complementary text colours. No fixed thumbnail shared across episodes.
- Description and embedded MP4 contain twelve chapters at fifteen-minute intervals.
  Concise rain attribution stays in the description, with no credit end card.

## Existing publishing, Drive and cleanup policy

This migration does **not** copy another channel's accounts, page IDs or credentials.
It uses this repository's `YOUTUBE_TOKEN_JSON`, `EXPECTED_CHANNEL_ID`,
`FACEBOOK_PAGE_ACCESS_TOKEN`, `FACEBOOK_PAGE_ID`, `DRIVE_TOKEN_JSON` and
`DRIVE_FOLDER_ID`. The existing `SongStore` private child folder, ownership/quota
checks and resumable YouTube/Facebook upload clients remain in use.

The existing `ENGLISH_SONG_*` runtime variable names are retained for compatibility
with the guarded publication clients. The active relaxation workflow now explicitly
enables YouTube, Facebook, private backup and verified cleanup for marker-triggered
full runs and daily scheduled runs. Manual dispatch defaults `publish=true`;
uncheck it only for an intentional unpublished preview. The old repository-level
English-song enable/pause flags no longer silently disable this relaxation workflow.
To pause daily relaxation generation, remove its schedule or disable the workflow.

The new episode uses separate `relaxation/*` keys inside the same private folder.
AI history/planning checkpoints, metadata, media hashes and platform IDs are kept.
Final video and thumbnail are backed up before publication. Old English song data
and old uploads are not removed by this migration.

The Actions graph shows account preflight → AI plan → parallel images/piano/rain
→ clips/audio → assembly/thumbnail → YouTube → Facebook → verified Drive cleanup.
Cleanup freshly verifies public-HD YouTube metadata/settings and, when required
in the saved checkpoint, Facebook publication. It only deletes this episode's
manifested video/thumbnail after exact ID, private parent, workflow key, size and
checksum checks. Failed publication retains the backup; ambiguous uploads stop
instead of blindly creating duplicates. Metadata/history/receipts remain.

Uploads use Music category 10, English metadata/audio language, not made for kids,
no paid placement and AI disclosure. These settings describe the generated content;
SEO wording/thumbnail treatment does not guarantee rankings, CTR or virality.

## Schedule and manual use

The previous daily time is retained: **03:00 Asia/Dhaka / 21:00 UTC**. The old
English-song workflow is manual recovery only; it no longer has a daily trigger.
GitHub may delay scheduled starts.

Run **Heart and Mind · relaxing piano and natural rain** in Actions for the new
niche. A marker update at `.generation/relaxation-production-request.json` on main
also starts full generation with YouTube/Facebook publishing and verified cleanup.
No new full run is started merely by deploying code changes.

Local CLI entry points:

```sh
python -m relaxation.production plan --out output/relaxation-production --run-id ORIGINAL_ACTIONS_RUN_ID
python -m relaxation.production images --out output/relaxation-production --index 0
python -m relaxation.production clips --out output/relaxation-production --index 0
python -m relaxation.production audio --out output/relaxation-production
python -m relaxation.production assemble --out output/relaxation-production
```

`relaxation.publication` provides preflight/youtube/facebook/cleanup/restore using
the original numeric Actions episode ID. These commands retain the same existing
runtime publication flags. Use the original ID when recovering so upload receipts are reused.
For Drive restore, `ENGLISH_SONG_PUBLISH_ENABLED` or explicit backup must be enabled.
Never rerun an ambiguous insert without reconciling the existing platform upload.

The previous niche documentation is retained in
[the English-song archive](docs/archive/before-relaxation-2026-11-30-README.md).

## Publishing preflight diagnostics

Preflight checks YouTube ownership/long-upload capability and private Drive access
with the real repository credentials. Missing core configuration stops immediately
with the exact missing field names; credentials and API response bodies are never
printed. A missing Facebook token/Page ID is reported as `configuration_pending`,
not as a verified Facebook connection. YouTube generation/publication may continue.
Facebook remains required in the saved episode receipt, so missing/unverified
Facebook publication always retains Drive media and blocks cleanup.

The preflight artifact contains only safe check results/configuration field names.
Use this repository's Actions secret `FACEBOOK_PAGE_ACCESS_TOKEN` and Actions
variable `FACEBOOK_PAGE_ID` for Facebook. A reference project's documentation or
a configured token in another repository does not supply credentials to this one.

After supplying Facebook configuration, use **Recover Heart and Mind relaxation
publishing**, stage `facebook`, with the original generation run ID. It publishes
the saved, checksum-verified Drive video and then performs fresh guarded cleanup,
without repeating AI generation. Use `youtube` only to resume a saved YouTube
upload (ambiguous inserts still stop); `cleanup` only retries verified deletion.
