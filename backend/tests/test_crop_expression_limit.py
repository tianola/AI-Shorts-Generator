"""Crop trajectories must fit in one ffmpeg expression.

ffmpeg 9 stops configuring a crop x/y expression at roughly 100 nested if()
levels ("Failed to configure input pad on Parsed_crop_0"). Job 121 hit that:
its longer clips produced 120-200 keyframes and every vertical conversion in
the single-pass and the sequential path fell back to an un-cropped 1920x960
file. These tests pin the decimation that keeps the expression inside the
accepted shape, and one real ffmpeg run of a long trajectory.
"""
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.vertical import (  # noqa: E402
    MAX_CROP_KEYFRAMES,
    _build_timed_crop,
    _piecewise_expr,
    simplify_trajectory_points,
)


def _trajectory(n, step=0.5, src_w=1920):
    """A realistic sampled-but-smooth trajectory: pans, holds and two jumps."""
    points = []
    x = 400
    for i in range(n):
        t = i * step
        if i == n // 3:
            x = 90  # jump to another speaker
        elif i == (2 * n) // 3:
            x = 1300
        elif i % 4:
            x += 7
        x = max(0, min(x, src_w - 540))
        points.append((t, x, 200 + (i % 5), 540, 960))
    return points


def test_simplify_keeps_endpoints_and_budget():
    points = _trajectory(160)
    kept = simplify_trajectory_points(points)
    assert len(kept) <= MAX_CROP_KEYFRAMES
    assert kept[0] == points[0]
    assert kept[-1] == points[-1]
    assert all(b[0] > a[0] for a, b in zip(kept, kept[1:])), "times must increase"


def test_simplify_keeps_a_hard_jump():
    points = [(0.0, 100, 50, 540, 960), (5.0, 100, 50, 540, 960),
              (5.04, 1400, 50, 540, 960), (10.0, 1400, 50, 540, 960)]
    kept = simplify_trajectory_points(points)
    xs = [round(p[1]) for p in kept]
    assert 100 in xs and 1400 in xs
    # The hold just before the jump survives, so the cut stays a cut.
    assert (5.0, 100.0, 50.0, 540.0, 960.0) in kept


def test_short_trajectory_is_untouched():
    points = _trajectory(10)
    assert simplify_trajectory_points(points) == points


def test_piecewise_expr_stays_under_ffmpeg_limit():
    points = _trajectory(240)
    expr = _piecewise_expr(points, 1)
    assert expr.count("if(") <= MAX_CROP_KEYFRAMES
    assert expr.count("(") == expr.count(")"), expr


def test_timed_crop_uses_the_same_keyframes_for_x_and_y():
    frag = _build_timed_crop(_trajectory(240))
    match = re.search(r"x='(.*?)':y='(.*?)'$", frag, re.S)
    assert match, frag[:200]
    x_expr, y_expr = match.group(1), match.group(2)
    times = lambda e: re.findall(r"lt\(t,([0-9.]+)\)", e)  # noqa: E731
    assert times(x_expr) == times(y_expr)
    assert len(times(x_expr)) <= MAX_CROP_KEYFRAMES


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg on PATH")
def test_long_crop_trajectory_configures_in_ffmpeg(tmp_path):
    """The exact failure from job 121: a 200-keyframe crop must initialise."""
    points = []
    x = 10
    for i in range(200):
        if i == 66:
            x = 0
        elif i == 133:
            x = 120
        elif i % 4:
            x = min(x + 2, 120)
        points.append((i * 0.3, x, 10 + (i % 5), 60, 108))
    frag = _build_timed_crop(points)
    out = tmp_path / "frame.png"
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
         "-i", "testsrc2=s=192x108:r=10:d=1",
         "-vf", frag, "-frames:v", "1", str(out)],
        capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr[-1500:]
    assert out.exists() and out.stat().st_size > 0
