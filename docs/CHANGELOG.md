# Changelog — ai-shorts-generator

All notable changes to this repository. Newest first. Entries describe the
working tree at the time of writing and are not necessarily committed.

## 2026-12-03 — Job 121 render failure fixed, true peak corrected, docs synced

Working tree state: branch `claude/project-thread-jpljmh`, HEAD `d076550`
(`Keep the exported YouTube cookies when a download gets logged out`), all
entries below uncommitted unless stated otherwise.

### Fixed

- **FFmpeg crop expression limit (job 121, clips 1, 3, 4, 6).** ffmpeg 9.0.2
  refuses a crop x/y expression past roughly 100 nested `if()` levels
  (measured: nested n=90 configures, n=100 fails). A 49-60 s clip sampled every
  0.5 s produced 120-200 keyframes, so `crop=540:960:x='if(...)...'` failed to
  configure ("Failed to configure input pad on Parsed_crop_0"). The single-pass
  render fell back to sequential, the sequential vertical conversion failed the
  same way, and the job kept the un-cropped 1920x960 output.
- `backend/services/vertical.py`: added `MAX_CROP_KEYFRAMES = 40`,
  `_dedupe_points`, `_rdp_keep` (iterative Ramer-Douglas-Peucker over
  `(t, x, y)`, with time scaled 50 px/s so a 0.04 s jump corner is not
  flattened) and `simplify_trajectory_points` (RDP with epsilon doubling from
  2.0 to 128.0, uniform sampling as the degenerate fallback, endpoints always
  kept). `_piecewise_expr` now decimates first, so every builder
  (`_build_timed_crop`, `_build_blur_box_overlay`) stays inside the limit.
  Verified on the real failing window of job 121 clip 1: 1080x1920 render,
  rc 0.
- `backend/services/smart_crop.py`: the vertical conversion no longer runs with
  `check=True`; on a non-zero return code it raises `RuntimeError` carrying the
  last 12 lines of ffmpeg stderr instead of a bare "returned non-zero exit
  status".
- `backend/services/anti_copyright.py`: true peak corrected. The anti-fingerprint
  pass adds a +2 dB low shelf and a -2 dB high shelf after the loudnorm stage
  that set the -1.5 dBTP ceiling, so the delivered peak measured -0.7 dBTP from
  the EQ alone and about -0.3 dBTP for loudnorm + EQ (the -0.04 dBTP the quality
  check reported on a test render). New `_true_peak_limit()` converts
  `LOUDNORM_TARGET_TP` to a linear ceiling (0.841 = -1.5 dBTP) and the audio
  chain now ends with `alimiter=limit=...:level=false:latency=true`;
  `level=false` avoids re-normalising quiet audio and `latency=true` keeps the
  track aligned with burned-in captions. Measured -1.5 dBTP on a hot tone and
  on a real clip.
- `backend/services/reframe_plan.py`: removed a duplicated pair of constants
  (`ATTENTION_MIN_IMPORTANCE`, `ATTENTION_MIN_VISIBILITY`) that appeared twice
  with the same values.

### Tests added or adjusted

- New (untracked at the time of writing)
  `backend/tests/test_crop_expression_limit.py`, 6 tests: decimation keeps the
  keyframe budget and endpoints with strictly increasing times, a hard speaker
  jump survives, short trajectories are untouched, the generated expression
  stays under `MAX_CROP_KEYFRAMES` with balanced parentheses, x and y share the
  same keyframe times in `_build_timed_crop`, and a real 200-keyframe
  trajectory configures and renders in ffmpeg (skipped when ffmpeg is not on
  PATH).
- `backend/tests/test_anti_fingerprint_av_sync.py` (+46 lines): helpers
  `_make_hot_source` (near-full-scale tone) and `_true_peak_dbfs` (ebur128),
  plus `test_transform_keeps_the_delivered_true_peak_under_the_ceiling`, which
  asserts the transformed file stays at or below -1.0 dBFS (headroom for AAC
  inter-sample overshoot).
- `backend/tests/test_clip_judging.py`: the penalty test now monkeypatches
  `MIN_CLIP_SECONDS=30` / `MAX_CLIP_SECONDS=60`, so it checks the penalty
  policy against the shipped range rather than the local deployment `.env`.
- `backend/tests/test_clip_selector.py`: `test_the_shipped_defaults_allow_a_story_up_to_a_minute`
  now reads `Settings.model_fields[...].default` instead of the loaded
  settings, so a repo-root `.env` (20/30) no longer fails it.

### Visual baselines re-captured

- `backend/tests/visual/baselines/scene/frame_0.png` (40786 -> 42385 bytes),
  `frame_1.png` (34071 -> 34130), `frame_2.png` (40889 -> 40746),
  `frame_3.png` (41266 -> 41103). Re-captured after `b80a92e` "title high"
  moved the title and made the old baseline fail at SSIM 0.84; the only
  visible difference was the title's vertical position. The frames are
  approved by Claude after viewing, **not yet by the user**.

### Documentation and memory notes updated

- `.memory/HANDOFF.md`: rewritten for 2026-12-03 (job 121 finished, render bug
  fixed, next actions, invariants); the older Phase 9 handoff text is gone.
- `.memory/PROJECT.md`: new "Current operational state (2026-12-03)" section
  (production checkout and HEAD, YouTube cookie jar location, OmniRoute
  fallback behavior, pointer to HANDOFF).
- `.memory/STATE.md`: new "Done 2026-12-03", "Live update 2026-12-03" and
  "Next" sections (root cause, fixes, tests, live job state, open items).
- `CLAUDE.md`: points agents at `HANDOFF.md` first and notes that a live job
  can advance after a handoff, so status must be checked in `storage/app.db`
  and `pipeline.log`.
- `docs/EDITING_INTELLIGENCE.md`: true-peak issue marked explained and fixed;
  crop-expression limit added to known issues; baseline re-capture noted;
  roadmap item 6 struck through as done; new status block for 2026-12-03.
- Pre-existing untracked markdown left untouched: `AGENTS.md` (repo-root agent
  instructions) and `scripts/pr_body.md` (PR body draft).

### Tooling (untracked, one-off)

- `scripts/rerender_job.py`: re-renders every clip of one job in place, keeping
  each clip's window, DB row and title; supports `--only 0,1` and `--dry`.
- `scripts/rerender_titles_job120.json`: the title set used for the job 120
  re-render.
- `backend/.env.bak-budget-20261123`: local `.env` backup from 2026-11-22. Not
  source material; never copy its values into docs.

### Verification (as recorded in `.memory/STATE.md`)

- Full backend suite: 1281 passed, 1 skipped; ruff clean. (Corrected after the
  final run; 1282 collected, one conditional skip.)
- Job 121 clip 1 re-rendered at 1080x1920 from its real window.
- Real anti-fingerprint render measured -1.5 dBTP after the limiter.
- `ShortsBackend` and `ShortsWorker` still run the old code until
  `Restart-Service ShortsBackend, ShortsWorker` (admin).
- These checks were not re-run during the documentation pass that wrote this
  entry.

### Still open

- Restart the two services, then re-render job 121 clips 1/3/4/6
  (`scripts/rerender_job.py 121 --only 1,3,4,6 --dry` first) and review them
  and the publish queue. Do not publish unverified LLM/fallback copy.
- Re-render parity: `api/clips._rerender_media` still rebuilds with the old
  sequential pipeline and loses timeline effects, stickers, popup, smart blur
  and sound design.
- `scripts/reproduce_render.py` (render from a manifest) not written.
- Editorial calibration on 5 user-labelled clips not done.
- Phase 8 music (optional, licensed assets only) not done.
- Local OmniRoute (`http://localhost:20128/v1`) is offline; selection,
  metadata, claim checks and platform copy may fall back to heuristic output
  and need operator review.
- User approval of the re-captured baseline frames is pending.
- Phase 9 / editing-intelligence work remains isolated in the recovery
  worktree `claude/editing-intelligence-recovery-925a80`; production
  validation first, then a separate promotion decision.
