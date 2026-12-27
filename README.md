## Current production: 30-minute evening affirmations

New daily/manual episodes are **30 minutes**, with a deep, warm adult female Kokoro `af_bella` voice (speed 0.90, gentle -1 semitone pitch with tempo compensation) on CPU. Qwen writes a new episode-specific title, description, SEO tags, thumbnail headline, chapter names, an episode-specific 50–75 word opening hook, emotional portrait thumbnail brief, and 177 unique, brief first-person affirmations. The hook fills about 27 seconds of the opening 30-second slot; affirmations begin at 00:30 and then every ten seconds through 29:50. Each affirmation has 5–12 words and at most 8.5 seconds of speech. Bounded tempo fitting preserves a pause; speech that cannot fit naturally stops for repair instead of overlapping. Speech spans the entire half hour, not just the opening. Repeated lines, absolute/miracle claims and repeated recent title/headline wording are rejected with bounded correction attempts and saved progress.

The 100 AI nature images remain in 20 parallel image jobs (five images each); the timeline changes views every 10 seconds without adjacent duplicates. Only needed camera variants are rendered for the 180-slot half-hour timeline. The thumbnail uses a fresh episode-specific wellbeing portrait, emotionally relevant headline and complementary colour, with a clear **SPOKEN AFFIRMATIONS** label. Titles disclose affirmations, piano and rain; description openings disclose spoken female voice. Actual 00:00, 10:00 and 20:00 chapter timestamps are inserted automatically. The existing YouTube publishing, Facebook pause, guarded Drive cleanup and daily schedule remain enabled as configured.

A parallel voice job creates verified sparse narration. The final mixer keeps the piano/rain bed constant during speech (no ducking or automatic mix normalization). Voice targets RMS 0.18 and the mix verifies speech is at least 6 dB above the constant bed. Global peak limits provide summing headroom. Checksums and speech-count receipts follow narration through mixing, assembly and publication; there is no silent instrumental fallback. Voice download/model failures stop the voice job. A separate CPU voice-check workflow synthesizes a real sample using pinned Kokoro weights. Historical three-hour artifacts and publication recovery remain supported; new artifacts are named `relaxation-episode-<run>` with `relaxation-episode.mp4`.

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

## Continuous rain, scene variety and wildlife

Rain is composited as a separate shared layer after each background dissolve,
with periodic trajectories over ten-second clip boundaries. Incoming scenery
pre-rolls during the dissolve instead of blending into a frozen frame.

The reference project's composition/thumbnail/search improvements are included:
100 AI images use balanced foreground subjects and shot scales, titles enforce
a relevant uppercase mood power word, thumbnail copy invites discovery without
repeating the title, and large text highlights a complementary-colour keyword.
`thumbnail-design.json` records the chosen text placement and accent. New upload
metadata is checked for English, Music category 10, AI disclosure, not made for
kids and no paid promotion before the existing publication readback checks.

Heart and Mind additionally includes calm, photorealistic animal subjects in
roughly two thirds of new image prompts, with scenery-only views between them.
Episode habitat briefs vary among South Asian, Amazon and Central African
rainforests. The animal catalog follows the selected habitat: elephants in
appropriate Asian/African forests, snakes, wild cats, birds, monkeys, deer-like
forest animals, butterflies and other local wildlife. Domestic cats appear in
quiet outdoor forest-edge sanctuary gardens, never as deep-wild-forest animals.
No mixed-continent collections, attack scenes, predation or distress are requested.
Each still image is generated independently by AI; animals are photographic
subjects with gentle compositing effects, not newly simulated animal animation.
The soundtrack remains instrumental piano plus rain, with no promised animal calls.
Publishing accounts, default-on schedule and guarded Drive cleanup remain unchanged.

### Long relaxation publication backups

New three-hour episode backups store `video.mp4.zst` in the existing private Drive folder. Streaming Zstandard long-range compression preserves the original MP4 bytes; SHA-256 and byte count are checked by decompression before upload and again on restoration. YouTube receives the original MP4. Existing raw MP4 backups remain supported. Quota checks, resumable uploads, private-folder checks and the requirement to verify both requested platforms before Drive cleanup remain enabled. A full Drive still stops safely; compression cannot guarantee capacity for arbitrary media.

For a completed generation whose Drive backup failed, run **Recover Heart and Mind relaxation publishing**, select its original numeric episode ID, stage `youtube`, and enable `artifact_source`. This downloads the original `three-hour-relaxation-<episode>` Actions artifact without generating another video. Use it before artifact retention expires. Publication receipts prevent blindly inserting a duplicate YouTube upload. `backup-report.json` records the verified original/compressed byte counts; publication failures include safe diagnostic codes in the workflow artifacts.

If recovery reports `missing_configuration` for Facebook, YouTube may already be successfully published. Check the separate YouTube step and saved `video_id`; do not regenerate or insert another upload. Configure **this repository's** `FACEBOOK_PAGE_ACCESS_TOKEN` Actions secret and `FACEBOOK_PAGE_ID` Actions variable, then dispatch recovery with the **original generation episode ID**, stage **facebook**, and `artifact_source=false`. The verified Drive backup is retained until Facebook publication succeeds. Missing credentials intentionally remain an actionable failure rather than silently disabling requested Facebook publishing.

Facebook publication is temporarily paused by owner request (2026-11-30) in both relaxation workflows. New episodes require YouTube verification before cleanup; Facebook is visibly skipped and missing Page credentials do not fail generation. YouTube publishing, private Drive backup/verified cleanup and the daily 03:00 Asia/Dhaka schedule remain enabled. Previously saved episodes retain their original cleanup requirements.

Publication artifacts are checked with `python -m relaxation.inputs check` before upload. Keep each artifact filename on its own line in a YAML literal (`|`) block; folded single-quoted strings can merge adjacent filenames and silently omit the thumbnail. The workflow regression test parses the actual YAML and checks the complete file list. Recovery can rebuild an omitted thumbnail from the original AI plan and the selected image shard, without regenerating the video or inventing another scene. Missing input errors expose only known filenames.

### Quota recovery after the Facebook pause

The explicit owner pause policy `owner-paused-2026-11-30` also reconciles older relaxation checkpoints that were still waiting for Facebook. Only after freshly verifying the saved public-HD YouTube video and thumbnail may cleanup record that Facebook is no longer required. A false Facebook flag alone cannot waive a historical requirement. The policy change is retained in the checkpoint receipt.

Preflight reconciles history-indexed completed relaxation episodes before expensive generation. If a new backup's aggregate pending media does not fit, publication attempts the same guarded reconciliation and rechecks quota before uploading. Cleanup uses the existing exact private-folder, workflow-key, file ID, size and MD5 manifest checks; it never deletes arbitrary Drive files or unpublished episodes. Preflight, publishing, recovery and cleanup share a concurrency group. `prior-cleanup-report.json` records reclaimed bytes and blocked episodes. If space is still insufficient, quota checks stop safely with `drive_storage_full`; no paid storage or video quality reduction is attempted.

New affirmation thumbnails use an additional episode-specific photorealistic, modest adult wellbeing portrait with warm light and rainy nature bokeh, rather than an arbitrary video landscape. AI generates the visual brief and emotional headline together; the renderer adds the SPOKEN AFFIRMATIONS label and keeps large mobile-readable text. The image worker saves thumbnail-source.png with the image artifacts. Existing v1 saved episodes retain their original timing for recovery.

Affirmation batch recovery uses a run/batch/attempt-specific model seed and a different concrete reflection focus per attempt. A duplicate-only batch shrinks its repair request to five lines, then advances to another focus. The full accepted-script uniqueness check remains mandatory; no duplicate or canned fallback is admitted. Four consecutive stalled batches stop with accepted lines checkpointed for diagnosis.

If the opening hook misses its 50–75-word target, only the hook is repaired: three separately word-bounded sentences cover recognition, a reason to stay and invitation. The accepted episode metadata and affirmation batch are preserved. Repair has a three-attempt limit and never accepts an invalid short hook.

Concept diversity recovery: shared piano/rain search words do not by themselves indicate a duplicate episode. Exact repeated ideas, titles and concept IDs remain blocked. On a novelty rejection, planning requests a small AI visual concept consistent with the episode wildlife habitat, validates it against history, and locks its fields in the next full package schema. Recovery is limited to three planning attempts, with planning-diagnostics.json and concept-recovery.json saved for diagnosis. No duplicate idea is silently accepted.

Generation recovery (2026-12-06): Repeated affirmation title/headline repair uses a small independently seeded AI request while retaining valid hook, script lines and metadata. Three attempts remain bounded and duplicates are never silently accepted.

Concept-only recovery now tries up to three independently seeded candidates, includes rejected candidates in feedback, and checks every candidate against full history. Duplicate protection remains enabled.

Nature visual direction v3: thumbnail uses a fresh episode-related photographic nature focal point with clean dark text space instead of a mandatory human portrait. Keep the truthful spoken-affirmation label and episode-specific emotional benefit headline. Background shot families and camera layouts rotate by episode seed, with layered natural depth, realistic exposure and restrained highlights. CTR uplift requires analytics validation.

### Bounded generation recovery

Public-model 429 recovery now honors Retry-After with bounded exponential waits and per-worker jitter. Affirmation title/headline repair includes rejected candidates and a distinct repair pass while keeping the accepted script.
CPU text-runtime installation prefers the pinned official wheel and falls back to the same pinned release from the official PyPI source distribution when the wheel host fails. Both installation paths have time limits; permanent failures remain visible.

Planning catches local-model schema failures, records the failed field and measured bound, and retries with a new seed and concise prose instructions. Scene-batch model validation failures also use bounded recovery rather than escaping without diagnostics.
