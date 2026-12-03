# Handoff — 2026-12-03 (job 121 finished; render bug fixed)

## Start here

- Read this file, then the **bottom** of `.memory/STATE.md`, then `docs/EDITING_INTELLIGENCE.md` only if you are working on the editing-intelligence recovery branch.
- Main checkout: `E:\01-AI-PROJECTS\ai-shorts-generator`, branch `claude/project-thread-jpljmh`, HEAD `d076550` (`Keep the exported YouTube cookies when a download gets logged out`). Uncommitted: the 2026-12-03 render/true-peak fixes and the memory updates.
- Do not touch the user's pre-existing untracked files in the main checkout: `AGENTS.md`, `backend/.env.bak-budget-20261123`, `scripts/pr_body.md`, `scripts/rerender_job.py`, and `scripts/rerender_titles_job120.json`.
- **Restart both services** (`Restart-Service ShortsBackend, ShortsWorker`, admin) to load the render fix; until then the running worker still renders with the old crop expression.

## Job 121 (completed)

- Finished 2026-12-03 16:45 Athens: 10 clips, all saved. Clips 1, 3, 4, 6 (directories `clip_1`, `clip_3`, `clip_4`, `clip_6`) are 1920x960 because of the crop-expression bug, now fixed in `services/vertical.py`; their quality reports say `failed` and they were never queued.
- Nothing was auto-queued: the selector path was `heuristic` (OmniRoute offline), and the publish queue skips unreviewed clips. Clip #2 was published manually at 16:47 (`O0BU3oKocjc`). `auto_upload=1` is still set on the job, so check the queue before any due upload.
- After the service restart, re-render the four failed clips from their stored windows (`scripts/rerender_job.py 121 --only 1,3,4,6 --dry` first) and re-check `quality.json`; do not publish unverified LLM/fallback copy.

## Render bug fixed 2026-12-03

- ffmpeg 9 rejects a crop x/y expression past ~100 nested `if()` levels. Long clips produced 120-200 keyframes. `services.vertical._piecewise_expr` now decimates the trajectory (RDP, max 40, jumps preserved), and `smart_crop.py` reports ffmpeg's stderr on failure.
- True peak: the anti-fingerprint EQ runs after loudnorm and pushed the delivered peak to about -0.3 dBTP. `services/anti_copyright.py` now ends with `alimiter` at the -1.5 dBTP ceiling.
- Verification: full suite 1281 passed, 1 skipped; ruff clean; real job-121 clip re-rendered at 1080x1920; real anti-fingerprint render measured -1.5 dBTP.

## Next actions

1. Restart the two services, then re-render clips 1/3/4/6 of job 121 and review them and the publish queue. Do not publish directly.
2. Restore the local OmniRoute service before treating future model-selected clips, generated titles, metadata, or claim checks as reliable. Do not silently change providers or spend paid API credits.
3. Decide whether job 121's fallback-derived clips should be reviewed only or reselected/regenerated after OmniRoute returns.
4. Re-render parity is still open: `api/clips._rerender_media` rebuilds with the sequential pipeline, so a Studio re-render drops edit-timeline effects, stickers, popup, smart blur and sound design. A faithful fix needs the worker's render block extracted into a shared function.
5. Separately decide whether to promote the recovery worktree's Phase 9/title-placement work after a current production validation. Keep its unresolved list: playback-sync check, reproducibly re-running a render from its manifest, editorial calibration, optional licensed music, and SFX provenance.

## Invariants

- Tests never call a real LLM. Every FFmpeg invocation gets `timeout=`. Voice remains at unity; only the SFX bus is ducked. Titles must be truthful; editorial findings remain advisory. Never tune for Content ID evasion.
