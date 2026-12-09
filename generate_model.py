#!/usr/bin/env python3
"""
Brick-by-brick architectural masonry generator, physics validator, OBJ exporter,
and 1:1 A4 tiled base-template PDF generator for the historic 1939 building of
School No. 1, Ershov (ul. XXII Syezda Partii, 23).

Derived strictly from the official 2006 BTI floor plans (Floor 1, Floor 2) and Explication.
Physical brick size: 16.0 x 7.5 x 4.0 mm (1:16 gypsum miniature bricks).
Modular grid: H = 8.5 mm (7.5 mm width + 1.0 mm mortar seam), M = 17.0 mm (16.0 mm length + 1.0 mm seam).
Course pitch: 4.5 mm (4.0 mm brick height + 0.5 mm bed seam) -> with tight PVA (~0.2-0.3 mm), ~4.25 mm/course.
Scale: ~1:119 (1 half-brick module = 1.00 m of the real school!).
"""

import json
import os
import math
from collections import Counter, defaultdict

# Physical constants (mm)
BRICK_L = 16.0
BRICK_W = 7.5
BRICK_H = 4.0
JOINT_H = 1.0      # horizontal mortar/glue seam (exact identity: 7.5 + 1.0 + 7.5 == 16.0)
JOINT_V = 0.5      # vertical bed seam
H_UNIT = BRICK_W + JOINT_H   # 8.5 mm = 1 half-brick module (~1.00 m real)
C_PITCH = BRICK_H + JOINT_V  # 4.5 mm per course

ALLOWED_UNITS = {1.0: "H", 1.5: "T", 2.0: "F"}
NUM_COURSES = 17

# ==============================================================================
# WALL DEFINITIONS (in H_UNIT grid coordinates: X = West->East, Y = North->South)
# Liter A outer footprint: X in [0..23), Y in [0..62) -> 194.5 x 526.0 mm
# ==============================================================================

LITER_A_WALLS = [
    # id, label_ru, dir ('H'=along X, 'V'=along Y), fixed_coord, start, end,
    # openings_1f_win, openings_1f_door, openings_2f_win, openings_2f_door
    ("W1",  "Северный торец",                 "H",  0,  0, 16, [2, 5, 7, 9],     [],   [2, 5, 7, 9],     []),
    ("W2",  "Южный фасад (главный вход)",     "H", 61,  0, 16, [2, 5, 7, 9],     [13], [2, 5, 7, 9, 13], []),
    ("W3",  "СЗ крыло (южный уступ)",         "H",  9,  0,  6, [2],              [],   [2],              []),
    ("W4",  "ЮЗ крыло (северный уступ)",      "H", 52,  0,  6, [2],              [],   [2],              []),
    ("W5",  "Восточный ризалит (север)",      "H", 23, 15, 23, [],               [],   [],               []),
    ("W6",  "Восточный ризалит (юг)",         "H", 38, 15, 23, [18, 20],         [],   [18, 20],         []),
    ("W7",  "СЗ крыло (западный фасад)",      "V",  0,  0, 10, [6],              [],   [3, 6],           []),
    ("W8",  "ЮЗ крыло (западный фасад)",      "V",  0, 52, 62, [55, 58],         [],   [55, 58],         []),
    ("W9",  "Главный западный фасад",         "V",  5,  9, 53,
        [12, 14, 16, 20, 22, 24, 27, 34, 37, 39, 41, 45, 47, 49], [],
        [12, 14, 16, 20, 22, 24, 27, 30, 34, 37, 39, 41, 45, 47, 49], []),
    ("W10", "Восточный фасад (север)",        "V", 15,  0, 24, [8, 10, 13, 15, 18, 20], [], [8, 10, 13, 15, 18, 20], []),
    ("W11", "Восточный фасад (юг)",           "V", 15, 38, 62, [41, 43, 46, 48, 51, 53], [], [41, 43, 46, 48, 51, 53], []),
    ("W12", "Восточный ризалит (восток)",     "V", 22, 23, 39, [26, 28, 33, 35], [31], [26, 28, 31, 33, 35], []),
]

INTERIOR_WALLS = [
    ("I1", "Внутр. перегородка СЗ (ось уступа)",   "H",  9, 6, 15, [], [12], [], [12]),
    ("I2", "Внутр. перегородка ризалита (север)",  "H", 23, 6, 15, [], [12], [], [12]),
    ("I3", "Внутр. перегородка ризалита (юг)",     "H", 38, 6, 15, [], [12], [], [12]),
    ("I4", "Внутр. перегородка ЮЗ (ось уступа)",   "H", 52, 6, 15, [], [12], [], [12]),
]


def decompose_span(a, b, target_parity=0):
    """
    Decompose solid interval [a, b] (multiples of 0.5H) into bricks in {2.0, 1.5, 1.0}H
    while enforcing true running-bond joint stagger:
    - For half-integer spans (lintel course end-spans: one integer end, one .5 end),
      place the 1.5H brick at the INTEGER end so every internal joint sits on a .5 grid
      coordinate (mathematically impossible to align with integer courses below/above).
    - For integer spans >= 3H, place every internal joint on `target_parity` (0=even, 1=odd),
      matching the wall's alternating course parity so zero vertical joints ever stack!
    """
    length = round((b - a) * 2)  # in 0.5H units: 2.0H=4, 1.5H=3, 1.0H=2
    if length == 0:
        return []
    assert length >= 2, f"Cannot decompose span [{a}, {b}] (length {length/2}H < 1.0H)"
    if length == 2:
        return [(a, a + 1.0)]
    if length == 3:
        return [(a, a + 1.5)]
    if length == 4:
        return [(a, a + 2.0)]

    if length % 2 == 1:
        a_is_half = (round(a * 2) % 2 == 1)
        b_is_half = (round(b * 2) % 2 == 1)
        if b_is_half and not a_is_half:
            return [(a, a + 1.5)] + decompose_span(a + 1.5, b, target_parity=target_parity)
        elif a_is_half and not b_is_half:
            return decompose_span(a, b - 1.5, target_parity=target_parity) + [(b - 1.5, b)]
        else:
            raise AssertionError(f"Impossible odd-length span with matching end parities: [{a}, {b}]")

    a_is_half = (round(a * 2) % 2 == 1)
    if a_is_half:
        # Both ends are .5 (middle span between two lintels): all internal joints are .5.
        out = []
        cur = a
        while b - cur >= 2.0 - 1e-9:
            out.append((cur, cur + 2.0))
            cur += 2.0
        if b - cur >= 1.0 - 1e-9:
            out.append((cur, b))
        assert abs(cur - b) < 1e-9 or abs((cur + 1.0) - b) < 1e-9
        return out

    # Both a and b are integers (length >= 3H): enforce exact running-bond joint parity.
    out = []
    cur = a
    if round(cur) % 2 != target_parity:
        out.append((cur, cur + 1.0))
        cur += 1.0
    while b - cur >= 2.0 - 1e-9:
        out.append((cur, cur + 2.0))
        cur += 2.0
    if b - cur >= 1.0 - 1e-9:
        out.append((cur, b))
        cur = b
    assert abs(cur - b) < 1e-9
    return out


def active_openings_on_course(wall, c):
    _, _, _, _, _, _, w1, d1, w2, d2 = wall
    opens = set()
    if 1 <= c <= 6:
        opens.update(d1)
    if 3 <= c <= 6:
        opens.update(w1)
    if 10 <= c <= 14:
        opens.update(d2)
    if 11 <= c <= 14:
        opens.update(w2)
    return sorted(opens)


def active_typed_openings(wall, c):
    """Return list of (cell_idx, 'door'|'win') on course c."""
    _, _, _, _, _, _, w1, d1, w2, d2 = wall
    res = []
    if 1 <= c <= 6:
        for k in d1:
            res.append((k, "door"))
    if 3 <= c <= 6:
        for k in w1:
            res.append((k, "win"))
    if 10 <= c <= 14:
        for k in d2:
            res.append((k, "door"))
    if 11 <= c <= 14:
        for k in w2:
            res.append((k, "win"))
    res.sort(key=lambda t: t[0])
    return res


def build_wall_course(wall, c, t_start, t_end, prev_opens, part):
    wid, label, direction, fixed, s0, s1, _, _, _, _ = wall
    cur_opens = active_openings_on_course(wall, c)
    bridged = sorted(k for k in prev_opens if k not in cur_opens)
    # Corner ownership flips t_start parity every course on main walls;
    # interior cross-walls have constant t_start so we alternate parity explicitly.
    target_parity = (s0 + (c - 1)) % 2 if part == "interior" else (t_start % 2)
    intervals = []

    if bridged:
        assert not cur_opens, f"Unexpected mixed lintel + openings on {wid} course {c}"
        cur = float(t_start)
        for k in bridged:
            la = k - 0.5
            lb = k + 1.5
            assert la >= cur - 1e-9, f"Lintel overlap/underflow on {wid} c={c} k={k}: la={la} < cur={cur}"
            if la > cur + 1e-9:
                for (pa, pb) in decompose_span(cur, la, target_parity=target_parity):
                    intervals.append((pa, pb, False))
            intervals.append((la, lb, True))
            cur = lb
        if t_end > cur + 1e-9:
            for (pa, pb) in decompose_span(cur, float(t_end), target_parity=target_parity):
                intervals.append((pa, pb, False))
    elif cur_opens:
        cur = float(t_start)
        for k in cur_opens:
            assert k >= cur and k + 1 <= t_end, f"Opening {k} out of bounds [{t_start},{t_end}] on {wid} c={c}"
            if k > cur:
                for (pa, pb) in decompose_span(cur, float(k), target_parity=target_parity):
                    intervals.append((pa, pb, False))
            cur = float(k + 1)
        if t_end > cur:
            for (pa, pb) in decompose_span(cur, float(t_end), target_parity=target_parity):
                intervals.append((pa, pb, False))
    else:
        for (pa, pb) in decompose_span(float(t_start), float(t_end), target_parity=target_parity):
            intervals.append((pa, pb, False))

    bricks = []
    for (a, b, is_lintel) in intervals:
        u = round((b - a) * 2) / 2.0
        assert u in ALLOWED_UNITS, f"Disallowed brick size {u}H on {wid} c={c} [{a}..{b}]"
        btype = ALLOWED_UNITS[u]
        phys_len = u * H_UNIT - JOINT_H
        if direction == "H":
            x0 = a * H_UNIT
            x1 = x0 + phys_len
            y0 = fixed * H_UNIT
            y1 = y0 + BRICK_W
        else:
            x0 = fixed * H_UNIT
            x1 = x0 + BRICK_W
            y0 = a * H_UNIT
            y1 = y0 + phys_len
        z0 = (c - 1) * C_PITCH
        z1 = z0 + BRICK_H
        bricks.append({
            "c": c,
            "part": part,
            "wall": wid,
            "dir": direction,
            "type": btype,
            "lintel": is_lintel,
            "x0": round(x0, 3),
            "y0": round(y0, 3),
            "z0": round(z0, 3),
            "dx": round(x1 - x0, 3),
            "dy": round(y1 - y0, 3),
            "dz": round(z1 - z0, 3),
            "ga": a,
            "gb": b,
            "gf": fixed,
        })
    return bricks


def generate_all_bricks():
    all_bricks = []

    # 1. Main building Liter A (Courses 1..17)
    for c in range(1, NUM_COURSES + 1):
        h_owns_corners = (c % 2 == 1)
        for w in LITER_A_WALLS:
            wid, label, d, fix, s0, s1, *_ = w
            if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                t0, t1 = s0, s1
            else:
                t0, t1 = s0 + 1, s1 - 1
            prev_opens = active_openings_on_course(w, c - 1) if c > 1 else []
            all_bricks.extend(build_wall_course(w, c, t0, t1, prev_opens, "main"))

    # 2. Optional Interior Stiffening Cross-Walls (Courses 1..17)
    for c in range(1, NUM_COURSES + 1):
        for w in INTERIOR_WALLS:
            wid, label, d, fix, s0, s1, *_ = w
            prev_opens = active_openings_on_course(w, c - 1) if c > 1 else []
            all_bricks.extend(build_wall_course(w, c, s0, s1, prev_opens, "interior"))

    return all_bricks


def validate_physics(bricks):
    by_course = defaultdict(list)
    for b in bricks:
        by_course[b["c"]].append(b)

    errors = []

    # Check 1 & 2: Exact brick sizes & zero same-course collisions across ALL parts combined
    for c, blist in sorted(by_course.items()):
        for i, a in enumerate(blist):
            L = max(a["dx"], a["dy"])
            W = min(a["dx"], a["dy"])
            if abs(W - BRICK_W) > 1e-6 or abs(a["dz"] - BRICK_H) > 1e-6:
                errors.append(f"Bad cross-section c={c} {a['wall']}: {a['dx']}x{a['dy']}x{a['dz']}")
            if not any(abs(L - target) < 1e-6 for target in (16.0, 11.75, 7.5)):
                errors.append(f"Bad length c={c} {a['wall']}: L={L}")
            for j in range(i + 1, len(blist)):
                b = blist[j]
                ox = min(a["x0"] + a["dx"], b["x0"] + b["dx"]) - max(a["x0"], b["x0"])
                oy = min(a["y0"] + a["dy"], b["y0"] + b["dy"]) - max(a["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    errors.append(f"COLLISION c={c}: {a['wall']}({a['x0']},{a['y0']}) vs {b['wall']}({b['x0']},{b['y0']})")

    # Check 3: Gravity & Lintel bearing support from course c-1 (each optional part must also stand independently on main!)
    for c in range(2, NUM_COURSES + 1):
        below = by_course[c - 1]
        for a in by_course[c]:
            valid_below = [b for b in below if b["part"] == a["part"] or b["part"] == "main"]
            total_area = a["dx"] * a["dy"]
            sup_area = 0.0
            is_h = (a["dir"] == "H")
            a0 = a["x0"] if is_h else a["y0"]
            aL = a["dx"] if is_h else a["dy"]
            sup_spans = []
            for b in valid_below:
                ox = min(a["x0"] + a["dx"], b["x0"] + b["dx"]) - max(a["x0"], b["x0"])
                oy = min(a["y0"] + a["dy"], b["y0"] + b["dy"]) - max(a["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    sup_area += ox * oy
                    s0 = (max(a["x0"], b["x0"]) - a0) if is_h else (max(a["y0"], b["y0"]) - a0)
                    s1 = (min(a["x0"] + a["dx"], b["x0"] + b["dx"]) - a0) if is_h else (min(a["y0"] + a["dy"], b["y0"] + b["dy"]) - a0)
                    sup_spans.append((s0, s1))

            if not sup_spans:
                errors.append(f"FLOATING BRICK c={c} {a['wall']} at ({a['x0']},{a['y0']})")
                continue

            min_s = min(s[0] for s in sup_spans)
            max_s = max(s[1] for s in sup_spans)
            if not (min_s <= aL / 2.0 + 1e-6 and max_s >= aL / 2.0 - 1e-6):
                errors.append(f"UNBALANCED c={c} {a['wall']} ({a['x0']},{a['y0']})")

            if a["lintel"]:
                left_sup = sum(max(0.0, min(s1, aL / 2.0) - s0) for s0, s1 in sup_spans if s0 < aL / 2.0)
                right_sup = sum(max(0.0, s1 - max(s0, aL / 2.0)) for s0, s1 in sup_spans if s1 > aL / 2.0)
                if left_sup < 3.0 or right_sup < 3.0:
                    errors.append(f"WEAK LINTEL c={c} {a['wall']}: left={left_sup:.2f}mm right={right_sup:.2f}mm")
            else:
                if sup_area / total_area < 0.70:
                    errors.append(f"LOW SUPPORT c={c} {a['wall']}: {sup_area/total_area*100:.1f}%")

    # Check 4: All 12 corners of Liter A locked (Courses 1..17) AND alternating H/V ownership!
    liter_a_corners = [
        (0, 0), (15, 0), (0, 9), (5, 9), (15, 23), (22, 23),
        (15, 38), (22, 38), (0, 52), (5, 52), (0, 61), (15, 61),
    ]
    for c in range(1, NUM_COURSES + 1):
        main_c = [b for b in by_course[c] if b["part"] == "main"]
        expected_dir = "H" if (c % 2 == 1) else "V"
        for (gx, gy) in liter_a_corners:
            cx, cy = gx * H_UNIT + BRICK_W / 2.0, gy * H_UNIT + BRICK_W / 2.0
            hits = [b for b in main_c if b["x0"] <= cx <= b["x0"] + b["dx"] and b["y0"] <= cy <= b["y0"] + b["dy"]]
            if len(hits) != 1 or hits[0]["dir"] != expected_dir:
                errors.append(f"LITER A CORNER ({gx},{gy}) c={c}: hits={len(hits)} dir={[h['dir'] for h in hits]} expected={expected_dir}")

    # Check 5: Running-bond joint stagger across ALL consecutive courses (1..17) on ALL walls (main, interior)!
    all_wall_defs = LITER_A_WALLS + INTERIOR_WALLS
    for w in all_wall_defs:
        wid, _, d = w[0], w[1], w[2]
        for c1 in range(1, NUM_COURSES):
            c2 = c1 + 1
            def internal_mortar_joints(blist):
                s = sorted(blist, key=lambda b: b["x0"] if d == "H" else b["y0"])
                pts = set()
                for i in range(len(s) - 1):
                    end_i = (s[i]["x0"] + s[i]["dx"]) if d == "H" else (s[i]["y0"] + s[i]["dy"])
                    start_n = s[i + 1]["x0"] if d == "H" else s[i + 1]["y0"]
                    if abs((start_n - end_i) - JOINT_H) < 0.05:
                        pts.add(round((end_i + start_n) / 2.0, 2))
                return pts
            j1 = internal_mortar_joints([b for b in by_course[c1] if b["wall"] == wid])
            j2 = internal_mortar_joints([b for b in by_course[c2] if b["wall"] == wid])
            overlap_joints = sorted(j1 & j2)
            if overlap_joints:
                errors.append(f"ALIGNED VERTICAL JOINTS {wid} c={c1}->{c2}: {overlap_joints}")

    # Check 6: Opening count assertions on Liter A (and verify no annex bricks exist)
    w_map = {w[0]: w for w in LITER_A_WALLS}
    assert len(w_map["W1"][6]) == 4 and len(w_map["W1"][7]) == 0 and len(w_map["W1"][8]) == 4 and len(w_map["W1"][9]) == 0, "W1 north gable must have 4 windows per floor and 0 doors"
    assert len(w_map["W9"][6]) == 14 and len(w_map["W9"][8]) == 15, "W9 BTI window count mismatch (14 on 1F, 15 on 2F)"
    assert len(w_map["W7"][6]) == 1 and len(w_map["W7"][8]) == 2, "W7 BTI window count mismatch (1 on 1F, 2 on 2F)"
    assert len(w_map["W5"][6]) == 0 and len(w_map["W5"][8]) == 0, "W5 must be solid (BTI)"
    assert len(w_map["W6"][6]) == 2 and len(w_map["W6"][8]) == 2, "W6 must have 2 windows (BTI)"
    assert len(w_map["W10"][6]) == 6 and len(w_map["W11"][6]) == 6, "East corridor must have 6+6 windows (BTI)"
    assert len(w_map["W12"][6]) == 4 and len(w_map["W12"][7]) == 1 and len(w_map["W12"][8]) == 5, "W12 gym east BTI mismatch"
    assert len(w_map["W2"][6]) == 4 and len(w_map["W2"][7]) == 1 and len(w_map["W2"][8]) == 5, "W2 south entrance BTI mismatch"
    assert all(b["part"] in ("main", "interior") and b["y0"] >= 0 and not b["wall"].startswith("A1_") for b in bricks), "Unexpected annex brick present!"

    return errors


def summarize(bricks):
    stats = {}
    for p in ("main", "interior"):
        pb = [b for b in bricks if b["part"] == p]
        counts = Counter(b["type"] for b in pb)
        raw_needed = counts["F"] + math.ceil(counts["H"] / 2) + counts["T"]
        stats[p] = {
            "total_pieces": len(pb),
            "F": counts["F"],
            "H": counts["H"],
            "T": counts["T"],
            "raw_bricks": raw_needed,
            "raw_with_10pct_reserve": math.ceil(raw_needed * 1.10),
        }
    return stats


def export_obj(bricks, out_path):
    """Export 3D brick-by-brick OBJ model in millimeters (Y-up: X=West->East, Y=Height, Z=North->South)."""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# Historic School No. 1, Ershov (1939) — Miniature Gypsum Brick Shell (16x7.5x4 mm)\n")
        f.write("# Units: 1 unit = 1 mm | Y-up | Scale ~1:119 (526 x 194.5 x 76 mm)\n")
        v_idx = 1
        by_group = defaultdict(list)
        for b in bricks:
            by_group[(b["part"], b["c"])].append(b)
        for (part, c), blist in sorted(by_group.items()):
            f.write(f"\ng {part}_Course_{c:02d}\n")
            for b in blist:
                x0, x1 = b["x0"], b["x0"] + b["dx"]
                y0, y1 = b["z0"], b["z0"] + b["dz"]
                z0, z1 = b["y0"], b["y0"] + b["dy"]
                verts = [
                    (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                    (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1),
                ]
                for vx, vy, vz in verts:
                    f.write(f"v {vx:.2f} {vy:.2f} {vz:.2f}\n")
                o = v_idx
                # 6 faces (CCW outward)
                faces = [
                    (o+0, o+1, o+2, o+3),  # bottom
                    (o+4, o+7, o+6, o+5),  # top
                    (o+0, o+4, o+5, o+1),  # north (-Z)
                    (o+2, o+6, o+7, o+3),  # south (+Z)
                    (o+0, o+3, o+7, o+4),  # west (-X)
                    (o+1, o+5, o+6, o+2),  # east (+X)
                ]
                for a, b2, c2, d2 in faces:
                    f.write(f"f {a} {b2} {c2} {d2}\n")
                v_idx += 8


def export_1to1_a4_pdf(bricks, out_path):
    """
    Generate an exact 1:1 millimeter-scale multi-page A4 tiled PDF template
    for laying Course 1 directly on plywood / foamboard!
    - A4 Landscape: 297 x 210 mm.
    - Total footprint of Liter A: Y in [0.0 .. 526.0] = 526.0 mm, X in [0 .. 194.5] = 194.5 mm.
    - Fits across 3 A4 Landscape sheets tiled along Y with clean overlap + registration crosses
      and a 100.0 mm calibration ruler on every sheet.
    """
    import pymupdf

    MM_TO_PT = 72.0 / 25.4
    PAGE_W_MM = 297.0
    PAGE_H_MM = 210.0

    # Tile along Y (building length, mapped to page X!) across 3 landscape A4 sheets.
    # Cut lines snapped to W9 mortar joints (Y=152.5 and Y=390.5 mm) with clean 12-13 mm overlap.
    tiles = [
        ("ЛИСТ 1 из 3 — Север (СЗ крыло)",                 -28.0, 165.0, None,  152.5),
        ("ЛИСТ 2 из 3 — Центр (Спортзал / Ризалит)",       140.0, 403.0, 152.5, 390.5),
        ("ЛИСТ 3 из 3 — Юг (Главный вход + ЮЗ крыло)",     378.0, 550.0, 390.5, None),
    ]

    c1_bricks = [b for b in bricks if b["c"] == 1]

    doc = pymupdf.open()
    for idx, (title, y_min, y_max, cut_left, cut_right) in enumerate(tiles, 1):
        page = doc.new_page(width=PAGE_W_MM * MM_TO_PT, height=PAGE_H_MM * MM_TO_PT)
        shape = page.new_shape()

        # Map model (y_mm, x_mm) -> page (px_mm, py_mm):
        # px_mm = 18.0 + (y_mm - y_min)    (left margin 18 mm -> max 18 + 255 = 273 mm <= 297 mm)
        # py_mm = 7.75 + x_mm              (X in [0..194.5] -> py in [7.75 .. 202.25] mm inside 210 mm!)
        margin_x = 18.0
        margin_y = 7.75

        def pt(ym, xm):
            return pymupdf.Point((margin_x + (ym - y_min)) * MM_TO_PT, (margin_y + xm) * MM_TO_PT)

        # Light 17mm (1 full brick) reference grid clamped to Liter A footprint Y in [0.0 .. 526.0]
        grid_y_start = max(0.0, y_min)
        grid_y_end = min(526.0, y_max)
        gy = math.ceil(grid_y_start / 17.0) * 17.0
        while gy <= grid_y_end + 1e-6:
            shape.draw_line(pt(gy, 0), pt(gy, 194.5))
            gy += 17.0
        if grid_y_end > grid_y_start:
            gx = 0.0
            while gx <= 195.0:
                shape.draw_line(pt(grid_y_start, gx), pt(grid_y_end, gx))
                gx += 17.0
        shape.finish(color=(0.88, 0.88, 0.88), width=0.3)

        # Registration cut/tape lines + crosshairs
        for cy_line, lbl in [(cut_left, "ЛИНИЯ СКЛЕЙКИ (ЛЕВАЯ)"), (cut_right, "ЛИНИЯ СКЛЕЙКИ (ПРАВАЯ)")]:
            if cy_line is not None:
                shape.draw_line(pt(cy_line, -2), pt(cy_line, 196.5))
                shape.finish(color=(0.15, 0.45, 0.85), width=0.7, dashes="[4 3] 0")
                for cx_mark in [20.0, 97.0, 174.0]:
                    p = pt(cy_line, cx_mark)
                    r = 4.0 * MM_TO_PT
                    shape.draw_circle(p, r * 0.65)
                    shape.draw_line(pymupdf.Point(p.x - r, p.y), pymupdf.Point(p.x + r, p.y))
                    shape.draw_line(pymupdf.Point(p.x, p.y - r), pymupdf.Point(p.x, p.y + r))
                    shape.finish(color=(0.15, 0.45, 0.85), width=0.6)

        # Draw Course 1 bricks at EXACT 1:1 mm scale!
        for b in c1_bricks:
            bx0, by0 = b["x0"], b["y0"]
            bx1, by1 = bx0 + b["dx"], by0 + b["dy"]
            if by1 < y_min or by0 > y_max:
                continue
            cy0 = max(by0, y_min)
            cy1 = min(by1, y_max)
            rect = pymupdf.Rect(pt(cy0, bx0), pt(cy1, bx1))
            if b["part"] == "main":
                fill = (0.94, 0.88, 0.78) if b["type"] == "F" else (0.95, 0.80, 0.68)
                stroke = (0.20, 0.14, 0.10)
                w = 0.8
            else:
                fill = (0.88, 0.91, 0.96)
                stroke = (0.35, 0.45, 0.65)
                w = 0.5
            shape.draw_rect(rect)
            shape.finish(color=stroke, fill=fill, width=w, dashes="[2 2] 0" if b["part"] == "interior" else None)

        # 100.0 mm Exact Calibration Scale Bar (in wide-open whitespace, safely >= 15 mm inside paper edges)
        bar_y = 0.0 if idx == 1 else (y_min + 22.0)
        bar_x = 172.0 if idx != 2 else 19.5
        shape.draw_rect(pymupdf.Rect(pt(bar_y, bar_x), pt(bar_y + 100.0, bar_x + 4.0)))
        shape.finish(color=(0.1, 0.1, 0.1), fill=(0.95, 0.95, 0.95), width=0.7)
        for seg in range(10):
            if seg % 2 == 0:
                shape.draw_rect(pymupdf.Rect(pt(bar_y + seg * 10.0, bar_x), pt(bar_y + (seg + 1) * 10.0, bar_x + 4.0)))
                shape.finish(color=(0.1, 0.1, 0.1), fill=(0.15, 0.15, 0.15), width=0.4)

        shape.commit()

        # Labels (Cyrillic via Windows Arial font) — ALL text placed >= 11 mm inside A4 borders so printers never clip!
        font_path = r"C:\Windows\Fonts\arial.ttf"
        if os.path.exists(font_path):
            page.insert_font(fontname="ar", fontfile=font_path)
            fname = "ar"
        else:
            fname = "helv"

        page.insert_text(
            pymupdf.Point((margin_x + (bar_y - y_min)) * MM_TO_PT, (margin_y + bar_x - 2.0) * MM_TO_PT),
            "КОНТРОЛЬ ПЕЧАТИ 100.0 мм (печатать 100%, БЕЗ масштабирования!)",
            fontsize=7.0, fontname=fname, color=(0.75, 0.1, 0.1)
        )
        # Sheet titles + door & orientation callouts safely inside printable area (>= 11 mm from top/bottom edges)
        if idx == 1:
            page.insert_text(
                pymupdf.Point(18 * MM_TO_PT, 196.5 * MM_TO_PT),
                f"Школа №1 г. Ершов (1939) — Шаблон 1-го ряда 1:1 (кирпич 16×7.5×4 мм, шов 1 мм) | {title}",
                fontsize=8.2, fontname=fname, color=(0.1, 0.1, 0.1)
            )
            page.insert_text(pt(-24, 68), "← СЕВЕР", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
            page.insert_text(pt(16, 48), "↑ ЗАПАД (главный фасад)", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
        elif idx == 2:
            page.insert_text(
                pymupdf.Point(40 * MM_TO_PT, 15.5 * MM_TO_PT),
                f"Школа №1 г. Ершов (1939) — Шаблон 1-го ряда 1:1 (кирпич 16×7.5×4 мм, шов 1 мм) | {title}",
                fontsize=8.2, fontname=fname, color=(0.1, 0.1, 0.1)
            )
            page.insert_text(pt(245, 178), "ДВЕРЬ СПОРТЗАЛА ↓", fontsize=7.0, fontname=fname, color=(0.7, 0.15, 0.1))
            page.insert_text(pt(235, 110), "Центральный восточный ризалит (Спортзал)", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
        elif idx == 3:
            page.insert_text(pt(468, 116), "ГЛАВНЫЙ ВХОД →", fontsize=7.5, fontname=fname, color=(0.75, 0.1, 0.1))
            # Clean title + legend in the right-hand empty margin of Sheet 3 (px = 194..288 mm, py >= 16 mm)
            lx = 194.0 * MM_TO_PT
            page.insert_text(pymupdf.Point(lx, 17 * MM_TO_PT), "Школа №1 г. Ершов (1939) — 1:1", fontsize=9.0, fontname=fname, color=(0.1, 0.1, 0.1))
            page.insert_text(pymupdf.Point(lx, 23 * MM_TO_PT), "ЛИСТ 3 из 3 — Юг (Главный вход)", fontsize=8.0, fontname=fname, color=(0.3, 0.3, 0.35))
            page.insert_text(pymupdf.Point(lx, 34 * MM_TO_PT), "Условные обозначения (Ряд 1):", fontsize=8.8, fontname=fname, color=(0.1, 0.1, 0.1))
            page.insert_text(pymupdf.Point(lx, 41 * MM_TO_PT), "• Бежевый — Основное здание (Литер А)", fontsize=7.8, fontname=fname, color=(0.25, 0.18, 0.12))
            page.insert_text(pymupdf.Point(lx, 48 * MM_TO_PT), "• Оранжевый — Половинка (7.5 мм)", fontsize=7.8, fontname=fname, color=(0.70, 0.32, 0.12))
            page.insert_text(pymupdf.Point(lx, 55 * MM_TO_PT), "• Голубой пунктир — Перегородки (опц.)", fontsize=7.8, fontname=fname, color=(0.25, 0.38, 0.60))
            page.insert_text(pymupdf.Point(lx, 68 * MM_TO_PT), "Склейка 3 листов А4:", fontsize=8.5, fontname=fname, color=(0.1, 0.25, 0.55))
            page.insert_text(pymupdf.Point(lx, 75 * MM_TO_PT), "1. Проверьте линейкой шкалу 100 мм.", fontsize=7.5, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 81 * MM_TO_PT), "2. Обрежьте по синему пунктиру.", fontsize=7.5, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 87 * MM_TO_PT), "3. Совместите 3 мишени (крестики).", fontsize=7.5, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 93 * MM_TO_PT), "4. Приклейте шаблон на фанеру и", fontsize=7.5, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 99 * MM_TO_PT), "   выкладывайте Ряд 1 точно в контур!", fontsize=7.5, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 112 * MM_TO_PT), "Габарит Литера А: 526 × 194.5 мм", fontsize=7.8, fontname=fname, color=(0.15, 0.15, 0.15))
            page.insert_text(pymupdf.Point(lx, 119 * MM_TO_PT), "Высота 17 рядов: 71–76 мм (без крыши)", fontsize=7.8, fontname=fname, color=(0.15, 0.15, 0.15))
            page.insert_text(pymupdf.Point(lx, 131 * MM_TO_PT), "Важно про шов:", fontsize=8.0, fontname=fname, color=(0.7, 0.15, 0.1))
            page.insert_text(pymupdf.Point(lx, 137.5 * MM_TO_PT), "Контур дан под зазор 1.0 мм.", fontsize=7.3, fontname=fname, color=(0.25, 0.25, 0.25))
            page.insert_text(pymupdf.Point(lx, 143.5 * MM_TO_PT), "Даже на ПВА ставьте кирпичи", fontsize=7.3, fontname=fname, color=(0.25, 0.25, 0.25))
            page.insert_text(pymupdf.Point(lx, 149.5 * MM_TO_PT), "ровно по нарисованным рамкам!", fontsize=7.3, fontname=fname, color=(0.25, 0.25, 0.25))

    doc.subset_fonts()
    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def main():
    bricks = generate_all_bricks()
    errors = validate_physics(bricks)
    stats = summarize(bricks)

    print("=== VALIDATION RESULT ===")
    if errors:
        print(f"FAILED with {len(errors)} errors!")
        for e in errors[:30]:
            print("  ERROR:", e)
        raise SystemExit(1)
    else:
        print(f"ALL 6 CHECK SUITES PASSED! 0 collisions, 0 floating bricks, 0 weak lintels (<3.0mm), "
              f"0 aligned vertical joints across all 17 courses & 16 walls, "
              f"12/12 Liter A corners locked & alternating, BTI counts verified!")

    print("\n=== BILL OF MATERIALS ===")
    for p, s in stats.items():
        print(f"  {p:10s}: {s['total_pieces']:4d} pieces (F={s['F']:4d}, H={s['H']:3d}, T={s['T']:3d}) -> {s['raw_bricks']:4d} raw (+10% = {s['raw_with_10pct_reserve']})")

    out_dir = os.path.dirname(os.path.abspath(__file__))

    part_map = {"main": 0, "interior": 1}
    type_map = {"F": 0, "H": 1, "T": 2}
    compact_bricks = [
        [
            b["c"], part_map[b["part"]], b["wall"], type_map[b["type"]],
            1 if b["lintel"] else 0,
            b["x0"], b["y0"], b["z0"], b["dx"], b["dy"], b["dz"]
        ]
        for b in bricks
    ]

    # Precompute openings per course for crisp 2D blueprint labels
    openings_by_course = {}
    all_wall_defs = (
        [(w, 0) for w in LITER_A_WALLS] +
        [(w, 1) for w in INTERIOR_WALLS]
    )
    for c in range(1, NUM_COURSES + 1):
        olist = []
        for w, pidx in all_wall_defs:
            wid, label, d, fix, s0, s1, *_ = w
            for k, otype in active_typed_openings(w, c):
                # Clear opening spans [k*8.5 - 1.0 .. (k+1)*8.5] = 9.5 mm along wall!
                if d == "H":
                    ox0, oy0, odx, ody = round(k * H_UNIT - JOINT_H, 2), round(fix * H_UNIT, 2), round(H_UNIT + JOINT_H, 2), BRICK_W
                else:
                    ox0, oy0, odx, ody = round(fix * H_UNIT, 2), round(k * H_UNIT - JOINT_H, 2), BRICK_W, round(H_UNIT + JOINT_H, 2)
                olist.append([pidx, wid, 1 if otype == "door" else 0, ox0, oy0, odx, ody])
        openings_by_course[str(c)] = olist

    wall_meta = {}
    for w, pidx in all_wall_defs:
        wall_meta[w[0]] = {"label": w[1], "dir": w[2], "fixed": w[3], "s0": w[4], "s1": w[5], "part": pidx}

    course_notes = [
        {"c": 1,  "stage": "Цоколь и разметка", "title": "Ряд 1 — Базовый контур (цоколь, 1-й ряд)",
         "desc": "Укладка первого ряда прямо по шаблону разметки 1:1 на жёстком основании (фанера 6–10 мм или пеноплекс 20–30 мм). Все горизонтальные стены (север, юг, уступы) выходят на 12 углов. Оставляем проёмы под 2 наружные двери 1-го этажа (южный главный вход и дверь спортзала на востоке). Северный торец (W1) выкладывается сплошной стеной."},
        {"c": 2,  "stage": "Цоколь и разметка", "title": "Ряд 2 — Подоконная кладка 1-го этажа (перевязка углов)",
         "desc": "Длинные продольные стены (запад/восток) теперь выходят на все 12 углов, перекрывая стыки 1-го ряда ровно в полкирпича! Дверные проёмы остаются открытыми. Проверьте угольником прямые углы всех 12 поворотов периметра."},
        {"c": 3,  "stage": "Стены 1-го этажа", "title": "Ряд 3 — Открытие оконных проёмов 1-го этажа (1 из 4)",
         "desc": "Начинаются все оконные проёмы 1-го этажа строго по плану БТИ: 14 окон на главном западном фасаде (среднее помещение №11 на 1-м этаже глухое!), 1 окно на западе СЗ-крыла, 2 окна на ЮЗ-крыле, по 6 окон на восточных коридорных стенах, 4 окна + дверь на востоке спортзала, 2 окна на юге спортзала (северная стена спортзала глухая). Ширина каждого проёма — 9.5 мм."},
        {"c": 4,  "stage": "Стены 1-го этажа", "title": "Ряд 4 — Окна 1-го этажа (2 из 4, перевязка простенков)",
         "desc": "Продолжаем простенки 1-го этажа со смещением швов в широких простенках и чередованием углов. Удобно проверять ширину каждого окна самодельным калибром шириной 9.5 мм из плотного картона или линейки."},
        {"c": 5,  "stage": "Стены 1-го этажа", "title": "Ряд 5 — Окна 1-го этажа (3 из 4)",
         "desc": "Повторяет схему 3-го ряда. Высота кладки достигает ~21–22 мм (~2.5 м в оригинале). Проверьте горизонтальность верхнего обреза линейкой по всему периметру."},
        {"c": 6,  "stage": "Стены 1-го этажа", "title": "Ряд 6 — Верх окон и дверей 1-го этажа (4 из 4)",
         "desc": "Повторяет схему 4-го ряда. Завершающий ряд проёмов 1-го этажа: высота окон — 4 ряда (~17.5 мм), дверей — 6 рядов (~26.5 мм). Дайте клею схватиться 10–15 минут перед укладкой перемычек 7-го ряда!"},
        {"c": 7,  "stage": "Перемычки и пояс 1–2 эт.", "title": "Ряд 7 — ПЕРЕМЫЧКИ 1-го этажа (ключевой ряд!)",
         "desc": "Все окна и двери 1-го этажа перекрываются ЦЕЛЫМИ кирпичами 16 мм! Каждый кирпич-перемычка (оранжевый) опирается на 3.25 мм на левый и на 3.25 мм на правый простенок — держатся сами по себе без подпорок и проволоки! На концах стен с окнами ставятся переходные кирпичи 3/4 (≈12 мм)."},
        {"c": 8,  "stage": "Перемычки и пояс 1–2 эт.", "title": "Ряд 8 — Сплошной пояс жёсткости (100% целые кирпичи)",
         "desc": "Полностью сплошной ряд Литера А: 88 ЦЕЛЫХ кирпичей без единой резки! Намертво связывает перемычки 1-го этажа в единый жёсткий контур."},
        {"c": 9,  "stage": "Перемычки и пояс 1–2 эт.", "title": "Ряд 9 — Междуэтажный пояс (база 2-го этажа)",
         "desc": "Второй полностью сплошной ряд Литера А из 88 ЦЕЛЫХ кирпичей без резки (с обратной угловой перевязкой)."},
        {"c": 10, "stage": "Перемычки и пояс 1–2 эт.", "title": "Ряд 10 — Сплошной подоконный ряд 2-го этажа (100% целые кирпичи)",
         "desc": "Третий подряд полностью сплошной ряд Литера А из 88 ЦЕЛЫХ кирпичей без единой резки (с обратной угловой перевязкой). Формирует ровную подоконную линию всех окон 2-го этажа."},
        {"c": 11, "stage": "Стены 2-го этажа", "title": "Ряд 11 — Открытие оконных проёмов 2-го этажа (1 из 4)",
         "desc": "Начинаются все окна 2-го этажа строго по плану БТИ! Отличия от 1-го этажа: на главном западном фасаде теперь ВСЕ 15 окон (добавляется центральное окно); на западе СЗ-крыла теперь 2 окна (кабинеты №13 и №11); над южным входом и дверью спортзала — окна (5 окон на южном торце и 5 окон на востоке ризалита)."},
        {"c": 12, "stage": "Стены 2-го этажа", "title": "Ряд 12 — Окна 2-го этажа (2 из 4, перевязка простенков)",
         "desc": "Продолжение простенков 2-го этажа со смещением швов и чередованием всех 12 углов."},
        {"c": 13, "stage": "Стены 2-го этажа", "title": "Ряд 13 — Окна 2-го этажа (3 из 4)",
         "desc": "Повторяет схему 11-го ряда. Высота кладки достигает ~56–58 мм. Проверяйте вертикальность длинных продольных стен угольником."},
        {"c": 14, "stage": "Стены 2-го этажа", "title": "Ряд 14 — Верх окон 2-го этажа (4 из 4)",
         "desc": "Повторяет схему 12-го ряда. Завершающий ряд проёмов 2-го этажа. Дайте простенкам подсохнуть 10–15 минут перед монтажом перемычек."},
        {"c": 15, "stage": "Фриз и обрез под крышу", "title": "Ряд 15 — ПЕРЕМЫЧКИ 2-го этажа (ключевой ряд!)",
         "desc": "Перекрываем все окна 2-го этажа целыми кирпичами 16 мм с симметричной опорой 3.25 мм с обеих сторон, аналогично 7-му ряду."},
        {"c": 16, "stage": "Фриз и обрез под крышу", "title": "Ряд 16 — Сплошной фризовый пояс (100% целые кирпичи)",
         "desc": "Полностью сплошной ряд из 88 ЦЕЛЫХ кирпичей без единой резки. Связывает верхние перемычки в монолитный верхний пояс."},
        {"c": 17, "stage": "Фриз и обрез под крышу", "title": "Ряд 17 — Финальный обрез стен под будущую крышу",
         "desc": "Завершающий сплошной ряд из 88 ЦЕЛЫХ кирпичей. Формирует идеально ровный горизонтальный верхний периметр на высоте ~7.1–7.6 см (~8.7–9.0 м в масштабе 1:119–1:122), готовый под установку съёмной крыши и оконных рам!"},
    ]

    model_data = {
        "meta": {
            "school": "МОУ СОШ № 1 г. Ершова (старое здание, 1939 г.)",
            "address": "Саратовская обл., г. Ершов, ул. XXII съезда партии, д. 23",
            "real_dims_m": {
                "length_A": 62.5, "width_max": 22.85, "width_wings": 16.0,
                "width_spine": 11.2, "height_eaves": 8.8,
                "area_1f": 679.1, "area_2f": 672.3, "area_total": 1351.4,
                "corridor_len": 47.9
            },
            "brick_mm": {
                "L": BRICK_L, "W": BRICK_W, "H": BRICK_H,
                "joint_h": JOINT_H, "joint_v": JOINT_V,
                "H_unit": H_UNIT, "course_pitch": C_PITCH,
                "half_L": 7.5, "three_quarter_L": 11.75, "opening_W": 9.5
            },
            "model_mm_mortar": {
                "length_A": 526.0, "width_max": 194.5,
                "height": round((NUM_COURSES - 1) * C_PITCH + BRICK_H, 1),
                "scale": "1:119"
            },
            "model_mm_pva": {
                "length_A": 511.0, "width_max": 189.0,
                "height": round((NUM_COURSES - 1) * 4.2 + BRICK_H, 1),
                "scale": "1:122"
            },
            "num_courses": NUM_COURSES,
            "grid_bounds": {"x_min": 0, "x_max": 23, "y_min": 0, "y_max": 62},
        },
        "stats": stats,
        "walls": wall_meta,
        "courses": course_notes,
        "openings": openings_by_course,
        "bricks": compact_bricks,
    }

    json_path = os.path.join(out_dir, "model_data.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(model_data, f, ensure_ascii=False, separators=(",", ":"))

    js_path = os.path.join(out_dir, "model_data.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("window.SCHOOL_MODEL_DATA = ")
        json.dump(model_data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    obj_path = os.path.join(out_dir, "ershov_school1_bricks_shell.obj")
    export_obj(bricks, obj_path)

    pdf_path = os.path.join(out_dir, "base_template_1to1_A4.pdf")
    export_1to1_a4_pdf(bricks, pdf_path)

    print(f"\nExported:")
    for p in (json_path, js_path, obj_path, pdf_path):
        print(f"  {os.path.basename(p):36s} ({os.path.getsize(p):,} bytes)")


if __name__ == "__main__":
    main()
