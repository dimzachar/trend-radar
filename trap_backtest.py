#!/usr/bin/env python3
"""Check the trap signs in radar.py against what GitHub actually removed.

The signs were worked out on repos first seen up to CUTOFF. Later days are the test: the
rules never saw them. Fails (exit 1) if a repo that GitHub still serves gets flagged, unless
it is listed in STILL_UP_BAIT below. Reads a copy of the database; changes nothing.

    python trap_backtest.py
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

import radar

CUTOFF = "2026-12-05"
TRUTH = radar.ROOT / "data" / "github-status-2026-12-18.json"
# Flagged, still served by GitHub on 2026-12-18, and judged by hand to be part of the
# 27 Nov wave of look-alike repos (9-10 days old, ~40 stars, made-up product names).
STILL_UP_BAIT = {"udit7799/fallout-76-talvoven", "bachalsoomro131/movavi-video-editor-license"}


def main() -> int:
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))
    removed = {s.lower() for s in truth["removed"]}
    blocked = {s.lower() for s in truth["blocked"]}
    with tempfile.TemporaryDirectory() as tmp:
        radar.DB_PATH = Path(shutil.copy(radar.DB_PATH, tmp))
        db = radar.open_db()
        signs = radar.trap_scan(db)
        first = dict(db.execute("SELECT repo, first_seen FROM repos WHERE first_seen<=?", (truth["asked_on"],)))
        db.close()
    flagged = {k for k, s in signs.items() if radar.is_trap(s)} & set(first)
    bad = []
    for label, keys in (("worked out on (to %s)" % CUTOFF, {k for k, d in first.items() if d <= CUTOFF}),
                        ("unseen (after %s)" % CUTOFF, {k for k, d in first.items() if d > CUTOFF})):
        gone, live = keys & removed, keys - removed - blocked
        false = sorted((flagged & live) - STILL_UP_BAIT)
        bad += false
        print(f"{label:28} removed repos flagged {len(flagged & gone):>2} of {len(gone):>2} | "
              f"still-served repos flagged {len(flagged & live):>2} of {len(live):>3} "
              f"({len(false)} not explained) | blocked flagged {len(flagged & keys & blocked)} of {len(keys & blocked)}")
    for k in bad:
        print(f"FALSE FLAG on a repo GitHub still serves: {k} {signs[k]}\n"
              f"  -> tighten the signs in radar.py (TRAP_SIGNS / trap_scan) until this repo is not flagged", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
