<!-- claude-projects-attribution: {"github_login":"tianola"} -->
_Requested by **Thanasys** · [project thread](https://claude.ai/code/project/chan_013y7qkuc2SpFUWgzMHbveFY?thread=cmsg_013y7qkuc2SpFUWgzMHbveFYWSpXDfMMY8tKkdeQfryJZG)_

## Why
tianola/AI-Shorts-Generator#8 was merged before its CI fixes were pushed, so master's CI fails on lint and on the visual scene tests.

## Changes
- Remove 7 unused imports and locals (Phase 5-9 code and tests) that fail `ruff check backend --select F,E9`.
- Skip the visual scene tests when ffmpeg/ffprobe are not on PATH, like the other video tests. CI runners do not have ffmpeg; the tests still run locally.
- "Next releases" showed the times each clip was first given, in UTC; with a backlog those were in the past. `/api/publish/queue` now also returns the expected upload and release time per row (due order, one `UPLOAD_MIN_GAP_SECONDS` after the last publish, a passed release moved to upload + lead), and the dashboard shows them in the browser's local time.

- yt-dlp writes its cookie jar back to the file it read; a logged-out response deleted the sign-in cookies from `storage/secrets/cookies.txt`. Each download now uses a throwaway copy beside the original, removed afterwards.

## Tests
`ruff check backend --select F,E9` passes, `node --check` passes on the dashboard JS, and the touched test files pass locally (new test: a backlog shows when each clip will really go out).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
