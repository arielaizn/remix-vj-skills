"""Source identities, ordered entrances and phrase transitions for a list of songs."""

import math
import re
from media import need


def track_id(index):
    """Keep the historical a.wav and b.wav names. Continue z, aa, ab, ..."""
    need(index >= 0, "Negative input index")
    value, name = index + 1, ""
    while value:
        value, digit = divmod(value - 1, 26)
        name = chr(97 + digit) + name
    return name


def source_ids(plan):
    sources = plan["sources"]
    need(
        len(sources) <= 2 or "source_order" in plan,
        "Set source_order to the IDs in supplied order for projects with three or more songs",
    )
    order = plan.get("source_order", list(sources))
    need(
        isinstance(order, list)
        and len(order) == len(sources)
        and all(isinstance(n, str) and re.fullmatch("[a-z]+", n) for n in order)
        and set(order) == set(sources),
        "source_order must contain each declared source ID exactly once",
    )
    return order


def entries(plan):
    """Measure first use on the timeline, regardless of the order of JSON keys or clips."""
    order = source_ids(plan)
    first = {}
    for clip in plan["clips"]:
        key = clip["source"]
        name, dot, stem = key.partition(".")
        need(
            name in plan["sources"] and (not dot or stem in ("vocals", "other", "bass", "drums")),
            f"Unknown source or stem: {key}",
        )
        at = clip["at"]
        need(0 <= at < plan["beats"], f"Entry outside plan: {key}")
        first[name] = min(at, first.get(name, at))
    if "source_order" in plan:
        missing = [n for n in order if n not in first]
        need(not missing, f"Missing clips for {', '.join(missing)}")
        for left, right in zip(order, order[1:]):
            need(
                first[left] < first[right],
                f"Preserve source order: {left} must enter before {right} "
                f"(beats {first[left]}, {first[right]})",
            )
    return [
        dict(source=n, beat=first[n], seconds=round(first[n] * 60 / plan["bpm"], 6))
        for n in sorted(first, key=first.get)
    ]


def ordered_sketch(plan, stems):
    """Give each song a phrase and let the outgoing backing resolve over the next."""
    order = list(plan["sources"])
    plan["source_order"] = order
    bpm = plan["bpm"]
    # Keep a bar in reserve for the overlap and round phrases down to whole bars.
    cap = min(64, 4 * math.floor(15 * bpm / (4 * len(order))))
    need(cap >= 4, "Use separate bounces for more than 15 minutes of one-bar entries")
    at = previous = 0
    for i, n in enumerate(order):
        usable = plan["sources"][n]["usable"]
        more = i + 1 < len(order)
        span = min(cap, 4 * ((usable - 4) // 4))
        need(span >= 4, f"Source {n} needs at least eight usable beats for the ordered sketch")
        overlap = min(4, span // 2, cap // 2) if more else 0
        fade = overlap * 60 / bpm if more else 0.1
        if stems:
            # Only one lyric and bass line at once. Carry the accompaniment across the cut.
            parts = [
                (n + ".vocals", "vocal", -16, 0),
                (n + ".other", "music", -20, overlap),
                (n + ".bass", "bass", -19, 0),
                (n + ".drums", "drum", -21, 0),
            ]
        else:
            parts = [(n, "music", -17, overlap)]
        for key, role, db, tail in parts:
            plan["clips"].append(
                dict(
                    source=key,
                    role=role,
                    start=0,
                    at=at,
                    beats=span + tail,
                    db=db,
                    fade_in=(previous * 60 / bpm if previous and role == "music" else 0.009),
                    fade_out=fade if tail or not more else 0.034,
                )
            )
        plan["chapters"].append(
            dict(beat=at, title=f"שיר {i+1} · {n.upper()}", **({"entry": n} if i else {}))
        )
        previous = overlap
        at += span
    plan["beats"] = at
    plan["drums"] = [dict(at=4, beats=at - 4, db=-12 if stems else -10)]


def entry_scenes(timeline):
    """Automatic cuts follow edits to the entrances. Explicit scenes take priority."""
    rows = []
    for i, entry in enumerate(timeline):
        zoom = (0.86, 1.18) if i % 2 == 0 else (1.18, 0.86)
        rows.append(
            [
                entry["beat"] if i else 0,
                [0, 2, 4, 1, 3, 5][i % 6],
                [0, 1, 3, 2, 4][i % 5],
                *zoom,
                i % 4,
            ]
        )
    return rows


def sync_chapters(plan, timeline):
    """'entry' anchors a map chapter to the corresponding source even after a pickup edit."""
    beats = {item["source"]: item["beat"] for item in timeline}
    for chapter in plan.get("chapters", []):
        if "entry" in chapter:
            key = chapter["entry"]
            need(key in beats, f"Missing chapter source {key}")
            chapter["beat"] = beats[key]
