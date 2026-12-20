"""Fixed run times for the mister and the fan: "08:00, 12:00, 16:00" each for some minutes (pure Python).

The humidity or temperature rules stay as they are. Fixed times come on top: the device runs at these times for the
set minutes, even when the sensor says the air is fine (moss on the land part, fresh air against mould).
"""
from __future__ import annotations

import re
from datetime import datetime, time, timedelta
from typing import Any

_TIME = re.compile(r"^(\d{1,2})(?::(\d{2}))?$")


def parse_times(value: Any) -> list[time] | None:
    """"08:00, 12:30 16" -> [08:00, 12:30, 16:00], sorted, without doubles. Empty -> []. Not readable -> None."""
    if value in (None, ""):
        return []
    parts = value if isinstance(value, (list, tuple)) else re.split(r"[,;\s]+", str(value).strip())
    out: set[time] = set()
    for p in parts:
        p = str(p).strip()
        if not p:
            continue
        m = _TIME.match(p) or _TIME.match(p[:5])  # "08:00:00" from a time selector
        if not m:
            return None
        h, mi = int(m.group(1)), int(m.group(2) or 0)
        if h > 23 or mi > 59:
            return None
        out.add(time(h, mi))
    return sorted(out)


def format_times(times: list[time]) -> str:
    return ", ".join(t.strftime("%H:%M") for t in times)


def active_slot(now: datetime, times: list[time], run_min: float) -> str | None:
    """The fixed run that is due right now, as a key ("2026-12-20T08:00"), or None.

    A run lasts `run_min` minutes from its start time and may go past midnight."""
    if not times or not run_min or run_min <= 0:
        return None
    for day in (now.date(), now.date() - timedelta(days=1)):
        for t in times:
            start = datetime.combine(day, t, tzinfo=now.tzinfo)
            if start <= now < start + timedelta(minutes=run_min):
                return start.strftime("%Y-%m-%dT%H:%M")
    return None
