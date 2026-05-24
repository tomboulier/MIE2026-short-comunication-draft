#!/usr/bin/env python3
"""Parse the MIE2026 conference programme PDF into data.js for the static viewer.

Usage:
    python build_data.py [path/to/programme.pdf]

If no path is given it looks for ./programme.pdf next to this script.
Requires PyMuPDF:  pip install pymupdf
"""
import json
import re
import shutil
import sys
from pathlib import Path

import fitz  # PyMuPDF

HERE = Path(__file__).resolve().parent

DAYS = [
    ("Monday, May 25th", "2026-05-25"),
    ("Tuesday, May 26th", "2026-05-26"),
    ("Wednesday, May 27th", "2026-05-27"),
    ("Thursday, May 28th", "2026-05-28"),
]

# Page ranges (1-based in the PDF) -> 0-based indices.
GRID_PAGES = range(6, 10)      # pages 7-10
DETAIL_PAGES = range(10, 57)   # pages 11-57

TIME_RE = re.compile(r"^\d{1,2}:\d{2}$")
INT_RE = re.compile(r"^\d+$")
CODE_RE = re.compile(r"^\(([A-Za-z]+\d+)\)$")
HEADER_RE = re.compile(r"Session\s+([A-Za-z]+\d+)\s*-\s*(.*)", re.DOTALL)

MARKERS = {"ID", "TYPE", "PRESENTER", "TITLE"}


def get_spans(page):
    """Return list of (x0, y0, text) for non-empty spans."""
    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for s in line["spans"]:
                txt = s["text"].strip()
                if txt:
                    x0, y0, _, _ = s["bbox"]
                    spans.append((round(x0, 1), round(y0, 1), txt))
    return spans


def join_lines(spans):
    """Join span texts ordered by (y, x), keeping hyphenated words glued."""
    spans = sorted(spans, key=lambda s: (s[1], s[0]))
    out = ""
    for _, _, txt in spans:
        if not out:
            out = txt
        elif out.endswith("-"):
            out += txt           # open-/access -> open-access
        else:
            out += " " + txt
    return re.sub(r"\s+", " ", out).strip()


# --------------------------------------------------------------------------- #
# Grid pages -> timetable
# --------------------------------------------------------------------------- #
def parse_grid(page):
    spans = get_spans(page)

    # Time slots from the left column; their top y marks where the grid body starts.
    times = sorted(
        [s for s in spans if s[0] < 66 and TIME_RE.match(s[2])],
        key=lambda s: s[1],
    )
    body_top = times[0][1] if times else 112

    # Room header columns sit above the first time row (below the day title).
    daytitle_re = re.compile(r"Monday|Tuesday|Wednesday|Thursday|May", re.I)
    header = [
        s for s in spans
        if s[0] >= 66 and 30 < s[1] < body_top - 4 and not daytitle_re.search(s[2])
    ]
    cols = {}  # rounded-x -> list of spans
    for x, y, t in header:
        key = next((k for k in cols if abs(k - x) <= 6), None)
        if key is None:
            cols[x] = []
            key = x
        cols[key].append((x, y, t))
    columns = []  # (center_x, room_name)
    for key, group in cols.items():
        name = join_lines(group)
        columns.append((min(s[0] for s in group), name))
    columns.sort()
    centers = [c[0] for c in columns]
    rooms = [c[1] for c in columns]

    slots = []
    i = 0
    while i < len(times):
        start = times[i]
        end = times[i + 1] if i + 1 < len(times) else start
        slots.append({"start": start[2], "end": end[2], "y": start[1]})
        i += 2

    # Cell content spans (everything in the grid body).
    content = [s for s in spans if s[1] >= body_top - 4 and s[0] >= 66]

    def nearest_room(x):
        return min(range(len(centers)), key=lambda i: abs(centers[i] - x))

    # bucket[(slot_idx, room_idx)] = list of spans
    buckets = {}
    for x, y, t in content:
        # which slot?
        sidx = None
        for j, slot in enumerate(slots):
            lo = slot["y"] - 6
            hi = slots[j + 1]["y"] - 6 if j + 1 < len(slots) else 1e9
            if lo <= y < hi:
                sidx = j
                break
        if sidx is None:
            continue
        ridx = nearest_room(x)
        buckets.setdefault((sidx, ridx), []).append((x, y, t))

    out_slots = []
    for j, slot in enumerate(slots):
        cells = {}
        for ridx, room in enumerate(rooms):
            group = buckets.get((j, ridx))
            if not group:
                continue
            code = None
            rest = []
            for sp in sorted(group, key=lambda s: (s[1], s[0])):
                m = CODE_RE.match(sp[2])
                if m and code is None:
                    code = m.group(1)
                else:
                    rest.append(sp)
            label = join_lines(rest)
            if code or label:
                cells[room] = {"code": code, "label": label}
        out_slots.append({"start": slot["start"], "end": slot["end"], "cells": cells})

    return rooms, out_slots


# --------------------------------------------------------------------------- #
# Detail pages -> sessions
# --------------------------------------------------------------------------- #
def parse_detail(page, sessions):
    spans = get_spans(page)
    spans = [s for s in spans if 25 <= s[1] <= 795]

    # Session headers.
    headers = []
    for x, y, t in spans:
        if t.startswith("Session ") and x >= 70:
            same = sorted(
                [s for s in spans if abs(s[1] - y) <= 3 and s[0] >= 70],
                key=lambda s: s[0],
            )
            full = re.sub(r"\s+", " ", " ".join(s[2] for s in same)).strip()
            m = HEADER_RE.match(full)
            if not m:
                continue
            code = m.group(1)
            rest = m.group(2)
            chair = ""
            if "Chair" in rest:
                title_part, chair_part = re.split(r"\|\s*Chair", rest, maxsplit=1)
                chair = chair_part.lstrip(" :").strip()
            else:
                title_part = rest
            title = re.sub(r"\s+", " ", title_part).strip()
            headers.append({"code": code, "title": title, "chair": chair, "y": y})
    headers.sort(key=lambda h: h["y"])
    if not headers:
        return

    header_ys = [h["y"] for h in headers]

    def in_header_band(y):
        return any(hy - 18 <= y <= hy + 3 for hy in header_ys)

    # time + room for each header
    for h in headers:
        hy = h["y"]
        ts = sorted(
            [s for s in spans if s[0] < 66 and TIME_RE.match(s[2]) and hy - 20 <= s[1] <= hy + 2],
            key=lambda s: s[1],
        )
        h["start"] = ts[0][2] if ts else ""
        h["end"] = ts[1][2] if len(ts) > 1 else ""
        room_spans = sorted(
            [s for s in spans if 70 <= s[0] <= 260 and hy - 20 <= s[1] <= hy - 6],
            key=lambda s: s[0],
        )
        h["room"] = re.sub(r"\s+", " ", " ".join(s[2] for s in room_spans)).strip()

    # Stacked sessions (e.g. back-to-back demos) repeat neither room nor a full
    # time range - they inherit the room of the block directly above them.
    last_room = ""
    for h in headers:
        if h["room"]:
            last_room = h["room"]
        else:
            h["room"] = last_room

    def section_of(y):
        chosen = None
        for h in headers:
            if h["y"] <= y:
                chosen = h
            else:
                break
        return chosen

    # anchors (IDs)
    anchors = {}  # id(header)->list of (y, idnum)
    for x, y, t in spans:
        if x < 66 and INT_RE.match(t) and not in_header_band(y):
            h = section_of(y)
            if h:
                anchors.setdefault(h["code"], []).append((y, int(t)))

    # collect typed columns assigned to nearest anchor
    rows = {}  # (code, idnum) -> {"type":[], "presenter":[], "title":[]}

    def add(code, anchor_list, span, key):
        if not anchor_list:
            return
        ay = min(anchor_list, key=lambda a: abs(a[0] - span[1]))
        rows.setdefault((code, ay[1]), {"type": [], "presenter": [], "title": []})[key].append(span)

    for x, y, t in spans:
        if in_header_band(y) or t in MARKERS or t.startswith("Session "):
            continue
        h = section_of(y)
        if not h:
            continue
        alist = anchors.get(h["code"], [])
        if x < 66:
            continue  # id column / time
        elif x < 110:
            add(h["code"], alist, (x, y, t), "type")
        elif x < 230:
            add(h["code"], alist, (x, y, t), "presenter")
        else:
            add(h["code"], alist, (x, y, t), "title")

    for h in headers:
        code = h["code"]
        items = []
        for (y, idnum) in sorted(anchors.get(code, []), key=lambda a: a[0]):
            cell = rows.get((code, idnum), {"type": [], "presenter": [], "title": []})
            items.append({
                "id": idnum,
                "type": join_lines(cell["type"]),
                "presenter": join_lines(cell["presenter"]),
                "title": join_lines(cell["title"]),
            })
        rec = {
            "code": code,
            "title": h["title"],
            "chair": h["chair"],
            "day": h.get("day", ""),
            "start": h["start"],
            "end": h["end"],
            "room": h["room"],
            "items": items,
        }
        if code in sessions:
            sessions[code]["items"].extend(items)  # continued session
        else:
            sessions[code] = rec


# --------------------------------------------------------------------------- #
def main():
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "programme.pdf"
    if not pdf_path.exists():
        sys.exit(f"PDF not found: {pdf_path}")

    doc = fitz.open(pdf_path)

    # 1. Timetable from grid pages, in day order.
    days = []
    rooms_master = []
    for gi, page_idx in enumerate(GRID_PAGES):
        rooms, slots = parse_grid(doc[page_idx])
        if len(rooms) > len(rooms_master):
            rooms_master = rooms
        name, date = DAYS[gi]
        days.append({"name": name, "date": date, "slots": slots})

    # 2. Sessions from detail pages, tracking current day.
    sessions = {}
    current_day = ""
    for page_idx in DETAIL_PAGES:
        page = doc[page_idx]
        text = page.get_text()
        for name, _ in DAYS:
            if name in text:
                current_day = name
                break
        before = set(sessions)
        parse_detail(page, sessions)
        for code in set(sessions) - before:
            if not sessions[code]["day"]:
                sessions[code]["day"] = current_day

    # Backfill day/time/room from the (authoritative) grid for any gaps.
    grid_info = {}
    for day in days:
        for slot in day["slots"]:
            for room, cell in slot["cells"].items():
                if cell["code"]:
                    grid_info[cell["code"]] = {
                        "day": day["name"], "start": slot["start"],
                        "end": slot["end"], "room": room,
                    }
    for code, sess in sessions.items():
        info = grid_info.get(code)
        if not info:
            continue
        for key in ("day", "start", "end", "room"):
            if not sess.get(key):
                sess[key] = info[key]

    program = {
        "meta": {
            "title": "MIE 2026",
            "subtitle": "Opening the Personal Gate between Technology and Health Care",
            "dates": "25-28 May 2026",
            "venue": "Magazzini del Cotone, Genova, Italy",
            "pdf": "programme.pdf",
        },
        "rooms": rooms_master,
        "days": days,
        "sessions": sessions,
    }

    out = HERE / "data.js"
    out.write_text(
        "// Auto-generated by build_data.py - do not edit by hand.\n"
        "window.PROGRAM = " + json.dumps(program, ensure_ascii=False, indent=1) + ";\n",
        encoding="utf-8",
    )

    # Copy the source PDF next to the site for the download link.
    dest_pdf = HERE / "programme.pdf"
    if pdf_path.resolve() != dest_pdf.resolve():
        shutil.copyfile(pdf_path, dest_pdf)

    # --- sanity report ---
    n_items = sum(len(s["items"]) for s in sessions.values())
    print(f"days={len(days)} rooms={len(rooms_master)} sessions={len(sessions)} items={n_items}")
    c1 = sessions.get("C1")
    if c1:
        has471 = [it for it in c1["items"] if it["id"] == 471]
        print(f"C1: {c1['title']!r} {c1['day']} {c1['start']}-{c1['end']} {c1['room']} chair={c1['chair']!r} items={len(c1['items'])}")
        if has471:
            print("  471 ->", has471[0]["presenter"], "|", has471[0]["title"])
    for code in ("Pa1", "W27", "A1"):
        s = sessions.get(code)
        if s and s["items"]:
            it = s["items"][0]
            print(f"{code}: {len(s['items'])} items; first: [{it['type']}] {it['presenter']} - {it['title'][:60]}")
    empties = [(c, it['id']) for c, s in sessions.items() for it in s["items"]
               if not it["title"] or not it["presenter"]]
    print(f"items with empty title/presenter: {len(empties)}", empties[:8])


if __name__ == "__main__":
    main()
