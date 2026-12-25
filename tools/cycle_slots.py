#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate a fixed INSTABOX_CYCLE_AT timetable.

Why: free-plan machines are capped at maxRunMinutes=120 (managed by the
platform; PATCH returns permission_denied). When a machine hits that cap the
platform suspends it at an unpredictable moment. The keepalive rotation
fallback ("轮转(limit)") catches it, but the more predictable way is to
rotate on purpose BEFORE the cap: put fixed slots closer than 120 minutes
apart so every suspension happens at a known, quiet time.

Usage:
    python3 tools/cycle_slots.py                    # 90-minute grid, 16 slots
    python3 tools/cycle_slots.py --every 90 --offset 00:00
    python3 tools/cycle_slots.py --every 90 --format env
    # -> INSTABOX_CYCLE_AT=00:00,01:30,03:00,...,22:30

Notes:
    --every must be < 120 for free machines (the max-run cap). Values >= 120
    just reintroduce the unpredictable "limit" rotation.
"""
import argparse
import sys

CAP_MIN = 120


def slots(every: int, offset_min: int = 0):
    out = []
    t = offset_min
    while t < 24 * 60:
        out.append("%02d:%02d" % (t // 60, t % 60))
        t += every
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="INSTABOX_CYCLE_AT timetable generator")
    ap.add_argument("--every", type=int, default=90,
                    help="minutes between slots, must be < 120 on the free plan (default 90)")
    ap.add_argument("--offset", default="00:00", help="first slot HH:MM (default 00:00)")
    ap.add_argument("--format", choices=("csv", "env"), default="csv")
    a = ap.parse_args()

    if a.every <= 0 or a.every >= CAP_MIN:
        sys.stderr.write("--every must be in 1..%d (free plan max-run cap)\n" % (CAP_MIN - 1))
        return 2
    try:
        hh, mm = a.offset.split(":")
        off = int(hh) * 60 + int(mm)
    except Exception:
        sys.stderr.write("--offset must be HH:MM\n")
        return 2

    value = ",".join(slots(a.every, off))
    if a.format == "env":
        print("INSTABOX_CYCLE_AT=" + value)
    else:
        print(value)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
