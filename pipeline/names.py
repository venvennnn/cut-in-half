"""Classify messy PMGSY and OSM place names into the five everyday types."""
from __future__ import annotations

import re

SKIP_EDU = re.compile(
    r"primary|prathamik|anganwadi|nursery|kindergarten|\bkg\b|pre[- ]?school|"
    r"middle school|\bmiddle\b|upper primary|\bu\.?p\.?s\b|\bups\b|"
    r"up school|u\.p school",
    re.I,
)
COLLEGE = re.compile(
    r"college|university|degree|\biti\b|polytechnic|\+2|junior college|"
    r"higher secondary school college",
    re.I,
)
HIGH_SCHOOL = re.compile(
    r"high\s*school|highschool|higher\s*sec[eo]ndary|secondary\s*school|"
    r"\bh\.?\s*s\.?\b|govt\.? high|government high",
    re.I,
)
HEALTH = re.compile(
    r"\bphc\b|\bchc\b|health|hospital|dispens|medical|clinic|ayush|"
    r"maternity|nursing home",
    re.I,
)
MARKET = re.compile(r"market|mandi|haat|\bhat\b|bazaar|bazar|weekly market", re.I)
BUS = re.compile(r"\bbus\b|busstand|bus stop|bus stand", re.I)
LEAVE_OUT = re.compile(
    r"petrol|fuel|bank|panchayat|panchyat|post office|police|angan|"
    r"veterinary|collection center|collection centre|gram\b|csc\b",
    re.I,
)


def classify_pmgsy(desc: str, category: str) -> str | None:
    s = (desc or "").strip()
    cat = (category or "").strip()
    if not s:
        return None
    if LEAVE_OUT.search(s) and not (HEALTH.search(s) or HIGH_SCHOOL.search(s) or BUS.search(s)):
        return None
    if cat == "Education" or SKIP_EDU.search(s) or COLLEGE.search(s) or HIGH_SCHOOL.search(s) or re.search(r"school", s, re.I):
        if SKIP_EDU.search(s):
            return None
        if COLLEGE.search(s):
            return "college"
        if HIGH_SCHOOL.search(s) or re.search(r"high|secondary", s, re.I):
            return "high school"
        if cat == "Education":
            return None
    if HEALTH.search(s) or cat == "Medical" and HEALTH.search(s):
        if re.search(r"veterinary", s, re.I):
            return None
        return "health"
    if MARKET.search(s):
        return "market"
    if BUS.search(s):
        return "bus stop"
    if cat == "Medical" and not re.search(r"veterinary", s, re.I):
        return "health"
    return None


def osm_school_level(tags: dict) -> str:
    """Return high school, college, school_unknown, or skip."""
    name = " ".join(
        str(tags.get(k, ""))
        for k in ("name", "name:en", "name:or", "official_name", "alt_name")
    )
    amenity = tags.get("amenity", "")
    isced = str(tags.get("isced:level", ""))
    school = str(tags.get("school", "")).lower()
    if amenity == "college" or tags.get("amenity") == "university":
        return "college"
    if SKIP_EDU.search(name) or school in {"primary", "kindergarten"}:
        return "skip"
    if isced:
        levels = {p.strip() for p in re.split(r"[;,:]", isced) if p.strip()}
        if levels & {"2", "3"} and not (levels <= {"0", "1"}):
            if "3" in levels and "2" not in levels:
                return "college"
            return "high school"
        if levels <= {"0", "1"}:
            return "skip"
    if COLLEGE.search(name) and not HIGH_SCHOOL.search(name):
        return "college"
    if HIGH_SCHOOL.search(name) or school in {"secondary", "high_school"}:
        return "high school"
    if amenity == "school":
        return "school_unknown"
    return "skip"


def classify_osm(tags: dict) -> str | None:
    amenity = tags.get("amenity", "")
    if amenity in {"college", "university"}:
        return "college"
    if amenity == "school":
        level = osm_school_level(tags)
        if level in {"high school", "college"}:
            return level
        return None
    if amenity in {"hospital", "clinic", "doctors"}:
        return "health"
    if amenity == "marketplace":
        return "market"
    if amenity in {"bus_station"} or tags.get("highway") == "bus_stop" or tags.get("public_transport") == "station" and tags.get("bus") == "yes":
        return "bus stop"
    return None
