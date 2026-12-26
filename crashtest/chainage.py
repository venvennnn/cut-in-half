"""Parse NH-2 kilometre marks and place crashes on the centre line."""
from __future__ import annotations

import re

_PLUS = re.compile(r"^(\d+)\+(\d+)$")
_NUM = re.compile(r"^\d+(\.\d+)?$")


def parse_km(value) -> float | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    m = _PLUS.match(s)
    if m:
        whole = int(m.group(1))
        frac = m.group(2)
        if len(frac) <= 3:
            metres = int(frac.ljust(3, "0"))
            return whole + metres / 1000.0
        return None
    if not _NUM.match(s):
        return None
    v = float(s)
    if v > 10000:
        return v / 1000.0
    return v
