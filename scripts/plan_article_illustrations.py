#!/usr/bin/env python3
"""Plan and verify whole-article WeChat IP cover and section coverage."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ip_pic.article_coverage import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
