<div align="center">
  <h1>🎬 AI Shorts Generator</h1>
  <p><b>A local-first AI pipeline that turns long-form videos into viral vertical shorts.</b></p>
  
  [![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-00a393.svg)](https://fastapi.tiangolo.com/)
  [![OpenAI](https://img.shields.io/badge/OmniRoute-Enabled-black.svg)]()
  [![Yolov8](https://img.shields.io/badge/YOLOv8-Tracking-yellow.svg)]()
</div>

<br/>

## ✨ Key Features

- 👤 **Dynamic Focus Tracking (YOLOv8):** Uses AI to track faces and objects. Intelligently performs split-screen camera changes ("one up, one down" panning) between multiple speakers.
- 🧠 **Scene Attention (what the clip is *about*):** A three-tier understanding of each clip decides where the crop should look — a local **keyword** tier (a spoken word names an on-screen object), an **LLM text** tier (the transcript implies a subject), and an optional **VLM vision** tier (a frame is described by a vision model). When YOLO's 80 COCO classes find nothing focus-worthy — buildings, construction, cities, fields, which COCO cannot name — a **VLM scene-understanding fallback** steps in: Google Gemini Vision → OmniRoute vision → a pure-transcript **hybrid** tier that always produces scenes without any external API. This is what keeps real-world content (MrBeast-style builds, travel, demos) from collapsing to a static centre crop.
- 🎨 **Cinematic Motion Titles:** Generates clean, professional text overlays with soft drop-shadows, fading/sliding animations, and custom aesthetic accents without generic gray background boxes.
- ✂️ **Smart AI Clip Selection:** Finds and extracts the most viral moments from long transcripts.
- 🎙️ **Audio & Caption Sync:** Auto-transcribes using local **Whisper**, generating accurate word-level dynamic captions (ASS).
- 🧹 **Clean Pipeline output:** Instead of littering your folder with 10 intermediate copies, it intelligently cleans up after itself and spits out one perfect `final_video.mp4` for you to use.
- 🔊 **Auto SFX & Enhancements:** Adds transitions, sound effects, metadata generation, and custom YouTube/TikTok descriptions.
- 🎬 **Editing intelligence:** a per-clip edit timeline drives colour emoji stickers, zoom/shake/flash/tint effects, sound design with a sidechain, caption motions, a quality check of the finished file and a render manifest. See [docs/EDITING_INTELLIGENCE.md](docs/EDITING_INTELLIGENCE.md).

---

## 🏗️ Architecture

- **`backend/`** — Built with FastAPI. Contains the worker, API, config, service layers, and tracking algorithms.
- **`storage/`** — SQLite databases (`app.db`) and user media (`storage/jobs/<job_id>`).
- **`n8n_workflows/`** — Automations to trigger pipelines externally.
- **`docs/`** — Longer references: [docs/CHANGELOG.md](docs/CHANGELOG.md) (what changed and when), [docs/EDITING_INTELLIGENCE.md](docs/EDITING_INTELLIGENCE.md) (the editing pipeline and its open issues), [docs/OPERATIONS.md](docs/OPERATIONS.md), [docs/SHORTS_PACKAGING.md](docs/SHORTS_PACKAGING.md).
- **`.memory/`** — Notes for agents working in the repo: `.memory/HANDOFF.md` is the latest operational snapshot (read it first), then `.memory/STATE.md` before changing the pipeline. See also [AGENTS.md](AGENTS.md).

---

## 🛠️ Requirements

Before flying, ensure you have:
1. **Python 3.11+** installed
2. **FFmpeg** configured on your `PATH`
3. An **OmniRoute** or **OpenAI-compatible** API running for LLM prompts 

---

## 🚀 Quick Start

### 1-Click Launch (Windows)

From the root project directory, run:
```powershell
./start_ai_shorts.ps1
```
*This script will auto-create your backend virtual env, install `pip` packages (including PyTorch, Ultralytics YOLO & Whisper), and start both the API & Worker.*

### Manual Terminal Setup

1. **Initialize the Virtual Environment**
   ```bash
   cd backend
   python -m venv .venv
   . .venv\Scripts\activate
   # Or on Mac/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
   *`requirements.txt` lists version ranges. `requirements.lock` pins the exact
   versions CI tests and the Docker images install. After changing
   `requirements.txt`, regenerate the lock (with uv 0.11.32, the version CI checks with) using
   `uv pip compile requirements.txt --universal --python-version 3.11 -o requirements.lock`.
   To move every pin to the newest allowed version, add `--upgrade`.*

2. **Configure Environment Variables**
   ```bash
   copy backend\.env.example backend\.env
   ```
   *Edit `.env` according to your specific setup (Example values):*
   ```env
   AI_PROVIDER=omniroute
   OMNIROUTE_BASE_URL=http://localhost:20128/v1
   OMNIROUTE_API_KEY=your_key_here
   STORAGE_ROOT=/app/storage
   ```

3. **Start the API Server** (in Terminal 1)
   ```powershell
   cd backend
   $env:PYTHONPATH='.'
   python main.py
   ```

4. **Start the AI Worker** (in Terminal 2)
   ```powershell
   cd backend
   $env:PYTHONPATH='.'
   python worker.py
   ```

### Running as a Windows service (NSSM)

`backend/install_shorts_service.bat` registers a `ShortsBackend` NSSM service
that runs `run_service.py` — the FastAPI API on `:5001`, with an idle-restart
that exits after `SHORTS_IDLE_RESTART_SECONDS` (default 600) of no HTTP traffic
so NSSM reloads fresh code. **The service hosts the API only.** The worker that
claims and renders jobs (`python worker.py`) is a *separate* process: the API
never starts it, so if the worker dies, jobs sit at `created` and nothing
renders until it is relaunched. `backend/install_shorts_worker_service.bat`
registers that worker as its own `ShortsWorker` service, which is how this
machine runs it; keep a terminal on it only if you skip that install. The
install scripts need an elevated prompt and expect the venv at `backend\.venv`
(a junction to the root `.venv` works).

After any code change, **restart both** (`Restart-Service ShortsBackend,
ShortsWorker` from an elevated prompt). A running worker keeps rendering with
the code it loaded at start-up, so a fix that is already on disk does nothing
until it restarts.

---

## 🔒 Network access

The API has no login, so it listens on `127.0.0.1` (this computer only) by
default. Anyone who can reach it can start jobs, delete them and publish to the
connected YouTube channel. To open it to your network, set `API_HOST=0.0.0.0`
in `backend/.env` (or `SHORTS_API_HOST` for the NSSM service), and only on a
network you trust. The Docker stack listens on every interface inside the
container but publishes its port on the host's loopback only.

---

## 🧠 Scene attention configuration

Scene attention decides *what the clip is about* so the crop can look at it
instead of defaulting to a static centre frame. It is layered, and every layer
degrades gracefully to the one below it:

| Tier | What it does | Cost | Env |
| --- | --- | --- | --- |
| **keyword** | a spoken word names an on-screen YOLO object | local, always on | `SCENE_ATTENTION_ENABLED=true` (default) |
| **text LLM** | the transcript implies a subject | one gateway call / clip | same flag |
| **VLM vision** | a sampled keyframe is described by a vision model | uploads frames | `SCENE_ATTENTION_VLM=true` + `SCENE_ATTENTION_VLM_MODEL=<image-capable id>` |
| **VLM fallback** | when YOLO's COCO classes find nothing (buildings, construction, fields): Gemini Vision → OmniRoute vision → pure-transcript **hybrid** | hybrid is free, no API | `GOOGLE_AI_STUDIO_KEY` / `GOOGLE_AI_STUDIO_MODEL` for the Gemini tier |

The hybrid fallback always produces scenes from the transcript alone, so a clip
never collapses to a static crop just because COCO has no class for "city" or
"construction site". Set `SCENE_ATTENTION_ENABLED=false` to turn the whole stage
off and keep the person heuristics.

```env
# optional vision tiers (keys configured in environment, never committed)
GOOGLE_AI_STUDIO_KEY=
GOOGLE_AI_STUDIO_MODEL=gemini-flash-latest
SCENE_ATTENTION_VLM=false                 # off by default: uploads frames
SCENE_ATTENTION_VLM_MODEL=
```

### Local VLM (no account, no API cost)

The remote tiers can both be unavailable (credits, or the gateway does not serve
a vision model). A **local Ollama vision model** is the account-free tier that
names buildings, construction, cities, and fields on screen. Set it up once on an
elevated prompt:

```powershell
# backend/ ; installs Ollama (winget, needs admin), pulls a small CPU-friendly
# vision model, and smoke-tests /api/generate
powershell -ExecutionPolicy Bypass -File setup_local_vlm.ps1
```

Then enable it in `backend/.env`:

```env
LOCAL_VLM_ENABLED=true
LOCAL_VLM_URL=http://localhost:11434
LOCAL_VLM_MODEL=moondream
```

`moondream` is the default because it is the vision model that actually runs on
this CUDA-less box (~1.7 GB, CPU inference in a few seconds). A richer model such
as `qwen2.5vl:3b` follows instructions better but crashes the Ollama runner on a
CPU-only build, so it is not the default. The local tier accepts a plain prose
caption (not JSON) and turns it into a scene, so it works with caption models.

When enabled, the local tier runs **before** the remote tiers (it answers on this
machine without their timeouts). A missing server or model is a soft-fail: the
chain falls through to Gemini → OmniRoute → hybrid, so enabling it can never
hard-fail a clip. moondream stays resident at roughly 2 GB RAM on CPU.

---

## 📹 Generating a Short

You can either pass Jobs via the API/frontend, or test it programmatically. 
Direct media (MP4) URLs usually prove more reliable than YouTube links (due to IP blocks).

```powershell
cd backend
$env:PYTHONPATH='.'
python .\scripts\smoke_run_job.py "https://test-videos.co.uk/vids/bigbuckbunny/mp4/h264/720/Big_Buck_Bunny_720_10s_1MB.mp4"
```

## 📁 Output Artifacts

Generated assets land directly inside: `storage/jobs/<job_id>/`

A successfully processed job keeps the directory clean. You will typically find:

- `source.mp4` (The raw video)
- `words.json` & `segments.json` (Word-level timings; `audio.wav` is deleted once
  the transcript is written - it is only ever an input to the transcriber)
- **`clip_X/`**
  - `metadata.json` (Social-ready descriptions)
  - `thumbnail.jpg` (Custom title thumbnail)
  - `storyboard.jpg`
  - `edit_timeline.json`, `quality.json`, `render_manifest.json` (what was edited and why, how the file measured, how it was rendered)
  - **`final_video.mp4` (The processed, ready-to-upload Short)**
- `pipeline.log` (Internal event logs)

---

## 🧹 Storage maintenance

A finished job keeps the whole source video, so a single multi-hour upload can
sit on the disk at 15-20 GB. `prune_storage.py` reclaims that, and reports
before it deletes anything:

```bash
cd backend
python -m scripts.prune_storage                 # what would go, and why
python -m scripts.prune_storage --apply         # delete that report
python -m scripts.prune_storage --older-than-days 3 --keep-last 2
```

It only ever considers: interrupted-download fragments, `audio.wav` whose
transcript already exists, job directories with no database row, and the
`source.mp4` of jobs that finished more than `--older-than-days` ago (keeping
the newest `--keep-last`). Clips that were never uploaded are never touched;
uploaded ones only with `--include-uploaded-clips`.

The worker itself refuses to start a job while the volume has less than
`MIN_FREE_DISK_GB` free (default 10), and aborts a download that runs out of
room mid-flight, so a full disk queues work instead of corrupting the database.

---

## 📤 Auditing what was actually published

The `uploaded` flag and what YouTube has can drift apart. An old caller posted
the placeholder id `queued` to the status endpoint, which marked a clip published,
recorded no video, and took it off every pending list without anything reaching
YouTube; the endpoint now rejects that, but the rows survive. `reconcile_uploads.py`
reads the clip table and the files on disk and reports the mismatch, changing
nothing unless told to:

```bash
cd backend
python -m scripts.reconcile_uploads                      # audit every clip
python -m scripts.reconcile_uploads --verify             # also ask YouTube about each id
python -m scripts.reconcile_uploads --status placeholder_id
python -m scripts.reconcile_uploads --apply              # rewrite stale file paths
python -m scripts.reconcile_uploads --apply --reset-placeholders
```

Every clip lands in one bucket: `published`, `placeholder_id` / `no_video_recorded`
(flagged uploaded with no real id), `duplicate_id`, `id_without_flag`,
`id_not_on_youtube` (only with `--verify`), `uploadable`, `blocked_by_retries`,
or `nothing_to_upload`. `--apply` only repairs file pointers and, with
`--reset-placeholders`, clears the bogus uploaded flag so the clip returns to the
pending list. It never marks anything uploaded and never uploads anything -
publishing stays a human decision.

---

## ⚙️ Running more than one worker

Jobs are handed out with a compare-and-swap (`UPDATE ... WHERE status IN
('created','queued')`), so any number of worker processes can poll the same
database and exactly one of them wins each job. A worker that dies mid-job left
the row stuck at `processing` forever; a 60-second heartbeat refreshes its lease,
and `JOB_LEASE_MINUTES` (default 90) after the last heartbeat another worker
reclaims it. This is all tested in `backend/tests/test_worker_concurrency.py`.

```bash
# Local: every worker is just another poller over the same database
cd backend && python worker.py

# Docker: the worker service has no fixed container_name, so it scales
docker compose up -d --scale shorts-worker=2
```

Rendering is ffmpeg-bound and a single encode already uses every core, so N
concurrent jobs on one machine do not finish N times faster - they mostly wait
on each other. Cap the encoder when you scale: with 8 cores and 2 workers at 2
jobs each, set `WORKER_FFMPEG_THREADS=2` (in the shell or a `.env` next to
`docker-compose.yml`; compose passes it into the container as `FFMPEG_THREADS`)
so the renders split the machine instead of fighting over
it. `WORKER_MAX_JOBS` controls jobs-per-worker (arq concurrency) and defaults to
`2`.

Each worker process also loads its own Whisper and YOLO models - around 1 GB
resident just to transcribe with the `tiny` model, more with a larger one - so
the second worker costs memory as well as cores.

---

## 🐳 The Docker stack

`docker-compose.yml` starts four services on one bridge network: `shorts-api`
(the FastAPI app and the web UI), `shorts-worker` (the render pipeline), `n8n`
(optional automations) and `omniroute` (LLM gateway). Copy `.env.example` to
`.env` first - compose substitutes those variables when it builds the file, so
this is where Docker knobs live, as opposed to `backend/.env`, which configures
the app itself.

| Service | Inside the network | On your machine |
| --- | --- | --- |
| shorts-api | `http://shorts-api:5001` | `http://localhost:5002` (set `SHORTS_API_HOST_PORT` to move it) |
| n8n | `http://n8n:5678` | `http://localhost:5678` |
| omniroute | `http://omniroute:20128` | `http://localhost:3001` |

Container-to-container calls use the left column; the two files in
`n8n_workflows/` already do, so import them as they are rather than editing the
URLs. `health_check.py` talks to the published port, so point it wherever the
stack actually answers: `SHORTS_API_BASE_URL=http://localhost:5002 python
health_check.py`.

n8n webhook basic auth is off by default. Turn it on by setting
`N8N_BASIC_AUTH_USER` and `N8N_BASIC_AUTH_PASSWORD` in `.env` (and
`N8N_BASIC_AUTH_ACTIVE=true`) - the compose file deliberately has no fallback
password, because a committed `admin`/`admin123` is readable by everyone who can
read the repository. It guards the `/webhook` endpoints only; the n8n editor has
its own owner account, created in the browser the first time you open it.

---

## 🧪 Tests and verification

From the repo root (the commands CI runs):

```bash
python -m pytest -q --timeout=180        # backend suite
ruff check backend --select F,E9         # lint gate used by CI
for f in backend/static/js/*.js; do node --check "$f"; done   # frontend syntax
```

- CI runs the suite and the lint gate on every pull request and every push to
  `master` (`.github/workflows/ci.yml`). Measured on this checkout on
  2026-12-03, running from the root with the CI flags: **1281 passed, 1 skipped**
  (1282 collected) in about 3m20s, and `ruff check backend --select F,E9`
  reports *All checks passed!*.
- Run pytest from the **root**, not from `backend/`: `pytest.ini` lives there,
  and a root `.env` can otherwise change deployment values that the tests read.
- The suite is kept off the paid APIs by `backend/tests/conftest.py`, which
  blanks `ANTHROPIC_API_KEY` (an env var outranks `.env`, so the clip selector
  stays on its fakes) and sets `CAPTION_FIX_ENABLED=false`. The ffmpeg-dependent
  tests (crop expressions, visual regression, A/B checks) are real runs and are
  skipped when ffmpeg or the assets are missing, so a passing local suite can be
  smaller than the CI one - check the skip count. Encoding calls in the render
  path carry a `timeout=`; a few peripheral services and scripts still shell out
  without one.
- Visual regression baselines: `cd backend && python scripts/visual_baseline.py
  capture` re-approves the golden frames after a deliberate visual change, and
  the change is only accepted once someone has looked at the frames.
- `backend/tests/visual/` and the crop/true-peak tests are the fast way to see
  whether a render change actually took effect; a job's own
  `quality.json` / `render_manifest.json` are the slow, real answer.

---

## 🔧 Recent changes (2026-12-03)

- **Long crop trajectories are decimated before they reach ffmpeg.** ffmpeg 9
  stops configuring a crop x/y expression past roughly 100 nested `if()`
  levels, and a 60 s clip sampled every 0.5 s produced 120-200 keyframes, so
  the vertical conversion failed and left un-cropped 1920x960 output.
  `backend/services/vertical.py` now simplifies the trajectory with
  Ramer-Douglas-Peucker to `MAX_CROP_KEYFRAMES = 40`, keeping endpoints and
  jump corners.
- **The delivered true peak is capped after the EQ.** The anti-fingerprint pass
  adds its shelves *after* the loudnorm stage set the ceiling, so the file came
  in around -0.3 dBTP instead of -1.5. `backend/services/anti_copyright.py`
  ends the audio chain with an `alimiter` at the linear equivalent of
  `LOUDNORM_TARGET_TP`.
- **Failed conversions now report why.** `backend/services/smart_crop.py`
  raises with the last lines of ffmpeg stderr instead of a bare non-zero exit.
- Full list, including the test and baseline changes, in
  [docs/CHANGELOG.md](docs/CHANGELOG.md).

---

## 🩺 Troubleshooting / FAQ

- **Wrong/Stale Subtitles on re-run?:** Fixed in v1.1. Changing the source repository URL natively purges old cached artifacts automatically.
- **Missing or Blank Video Screen:** Ffmpeg/Yolov8 bounding crop issues? Ensure Python's Path features correctly interpret your local drive letter.
- **YouTube 403 / Geoblocked:** Depending on network environments, `yt-dlp` might fail. Just feed a direct MP4 file URL.
- **No Fonts Found:** The pipeline falls back cleanly to OS-defaults (like `arial` or `liberation`), though injecting `Montserrat-ExtraBold` is advised for the best cinematic overlays.

---

## 📄 License

[MIT](LICENSE)
