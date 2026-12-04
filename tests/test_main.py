"""Tests for the news-image 20261204 v3 poster.

Run from the repo root:  python3 -m pytest tests/ -q
or:  python3 tests/test_main.py
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import render_poster as rp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _run_main(out_dir):
    env = dict(os.environ)
    env["MAKEFUN_OUTPUT_DIR"] = str(out_dir)
    r = subprocess.run([sys.executable, str(ROOT / "main.py")],
                       env=env, capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, f"main.py failed: {r.stderr}"
    return out_dir / "entry.png"


def test_png_size_format():
    with tempfile.TemporaryDirectory() as td:
        p = _run_main(Path(td))
        assert p.exists()
        assert p.stat().st_size <= 1_048_576, f"too big: {p.stat().st_size}"
        with Image.open(p) as im:
            assert im.size == (1024, 1024), im.size
            assert im.format == "PNG"


def test_determinism_two_runs():
    with tempfile.TemporaryDirectory() as td:
        a = _run_main(Path(td) / "run0")
        b = _run_main(Path(td) / "run1")
        assert a.read_bytes() == b.read_bytes(), "runs differ"


def test_audit_clean():
    with tempfile.TemporaryDirectory() as td:
        p = _run_main(Path(td))
        with Image.open(p) as im:
            problems = rp.audit(im.copy())
        assert problems == [], f"layout problems: {problems}"


def test_story_counts():
    assert len(rp.FEATURED) == 12, len(rp.FEATURED)
    assert len(rp.LIST_ITEMS) == 8, len(rp.LIST_ITEMS)
    assert len(rp.TICKER) == 4, len(rp.TICKER)
    total = sum(c for _, c in rp.REGION_COUNTS)
    assert total == 32, total
    assert len(rp.REGION_COUNTS) == 7


def test_300px_sharpness():
    # Same method as the pre-submit judge's legibility_300px gate (numpy
    # Laplacian variance on the 300px greyscale render, threshold 1200).
    # The old PIL-Kernel variant measured a different scale and no longer
    # tracked the gate after the list was de-densified.
    with tempfile.TemporaryDirectory() as td:
        p = _run_main(Path(td))
        with Image.open(p) as im:
            small = im.convert("L").resize((300, 300), Image.LANCZOS)
            a = np.asarray(small, dtype=np.float64)
            lap = (a[1:-1, 1:-1] * -4 + a[:-2, 1:-1] + a[2:, 1:-1]
                   + a[1:-1, :-2] + a[1:-1, 2:])
            var = float(lap.var())
        assert var > 1200, f"300px Laplacian variance too low: {var}"


if __name__ == "__main__":
    test_png_size_format()
    test_determinism_two_runs()
    test_audit_clean()
    test_story_counts()
    test_300px_sharpness()
    print("5/5 tests pass")
