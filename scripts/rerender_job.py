"""One-off: re-render every clip of one job in place with the current render code.

Keeps each clip's window, its queue slot (same DB row) and its title (from metadata.json, or
NEW_TITLES). Popups are rebuilt from the query and timing the first run logged/rendered.
Usage (from backend/):  python rerender_job.py 120 [--only 0,1] [--dry]
"""
import asyncio
import json
import os
import re
import sys

BACKEND = os.getcwd()
sys.path.insert(0, BACKEND)

from config import settings  # noqa: E402

settings.TITLE_CLAIM_CHECK_ENABLED = False  # titles are decided; do not let the check swap them

import worker  # noqa: E402
from database.models import Clip, Job  # noqa: E402
from database.session import SessionLocal  # noqa: E402

NEW_TITLES = json.loads(os.environ.get("RERENDER_TITLES", "{}"))  # {"6": "New title", ...}

job_id = int(sys.argv[1])
only = None
if "--only" in sys.argv:
    only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")}
dry = "--dry" in sys.argv

job_dir = os.path.join(settings.JOBS_DIR, str(job_id))
words_file = os.path.join(job_dir, "words.json")
video_path = os.path.join(job_dir, "source.mp4")


def logged_popups():
    """clip index -> popup query, from the first run's log."""
    out, current = {}, None
    log = os.path.join(settings.STORAGE_ROOT, "logs", "app.log")
    tag = f"'job_id': {job_id},"
    with open(log, encoding="utf-8", errors="ignore") as f:
        for line in f:
            if tag not in line:
                continue
            m = re.search(r"Processing clip (\d+)/\d+", line)
            if m:
                current = int(m.group(1)) - 1
            m = re.search(r"Contextual visual popup prepared for '(.+?)' \(tone", line)
            if m and current is not None:
                out[current] = m.group(1)
    return out


def popup_timing(clip_dir):
    try:
        fg = json.load(open(os.path.join(clip_dir, "render_manifest.json"), encoding="utf-8"))["filtergraph"]
    except Exception:
        return None
    m = re.search(r"\[popup_anim_\d+\];\S*?enable='between\(t,([\d.]+),([\d.]+)\)'", fg)
    if not m:
        m = re.search(r"y='\d+\+25\*\(1-clip\(\(t-[\d.]+\)/0\.18,0,1\)\)':enable='between\(t,([\d.]+),([\d.]+)\)'", fg)
    if not m:
        return None
    start, end = float(m.group(1)), float(m.group(2))
    return start, end - start


async def main():
    db = SessionLocal()
    job = db.query(Job).get(job_id)
    rows = db.query(Clip).filter(Clip.job_id == job_id).order_by(Clip.index).all()
    queries = logged_popups()
    source_title = None
    try:
        source_title = json.load(open(os.path.join(job_dir, "meta.json"), encoding="utf-8")).get("title")
    except Exception:
        pass
    source_channel = None
    total = len(rows)
    errors = []
    for row in rows:
        if only is not None and row.index not in only:
            continue
        clip_dir = os.path.join(job_dir, f"clip_{row.index}")
        meta = json.load(open(os.path.join(clip_dir, "metadata.json"), encoding="utf-8"))
        title = NEW_TITLES.get(str(row.index)) or row.title or meta.get("title")
        meta["title"] = title
        sb = row.score_breakdown or {}
        clip = {
            "start": row.start, "end": row.end, "title": title, "hook": row.hook,
            "hook_style": row.hook_style, "tone_category": row.tone_category,
            "virality_score": row.score, "hook_score": row.hook_score,
            "coherence_score": row.coherence_score, "connection_score": row.connection_score,
            "trend_score": row.trend_score, "selection_path": sb.get("selection_path"),
            "llm_score_raw": sb.get("llm"), "audio_energy_score": sb.get("audio"),
            "keyword_score": sb.get("keyword"), "semantic_density": sb.get("density"),
            "structural_score": sb.get("structural"), "judge_score": sb.get("judge"),
            "judge_reason": sb.get("judge_reason"), "why": sb.get("why"),
        }
        timing = popup_timing(clip_dir)
        if row.index in queries:
            start, dur = timing if timing else (2.5, 2.0)
            clip["popup_cues"] = [{"query": queries[row.index], "start_offset": start,
                                   "duration": dur, "position": "upper_third"}]
        print(f"clip {row.index}: '{title}' popup={clip.get('popup_cues')}", flush=True)
        if dry:
            continue

        async def keep_meta(*a, _m=meta, **k):
            return dict(_m)
        worker.generate_metadata = keep_meta

        await worker.process_clip(db, job, job_id, worker.Path(job_dir), row.index, clip, total,
                                  errors, video_path, words_file, source_title, source_channel,
                                  "PUBLIC_TO_EVERYONE", lambda *a, **k: None)
        db.refresh(row)
        print(f"clip {row.index}: done -> {row.file_path} title='{row.title}' "
              f"due={row.publish_due_at} errors={len(errors)}", flush=True)
    print("ERRORS:", errors, flush=True)


asyncio.run(main())
