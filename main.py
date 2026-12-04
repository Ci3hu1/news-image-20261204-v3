"""News-image 20261204 v3 entrypoint.

Renders the front page to /output/entry.png, or to $MAKEFUN_OUTPUT_DIR
when the grader sets it. Deterministic: no network, no clock, no
randomness — two runs write identical bytes.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from render_poster import render  # noqa: E402


def main():
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    out_path = out_dir / "entry.png"
    render(str(out_path))
    try:
        os.chmod(out_path, 0o644)
    except OSError:
        pass
    print(out_path)


if __name__ == "__main__":
    main()
