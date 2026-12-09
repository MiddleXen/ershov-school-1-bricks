#!/usr/bin/env python3
"""
Brick-by-brick architectural masonry generator, physics validator, OBJ exporter,
and 1:1 A4 tiled base-template PDF generator for the VERTICAL ON-EDGE ("на ребро")
variant of the historic 1939 building of School No. 1, Ershov (ul. XXII Syezda Partii, 23).

Hybrid structural masonry engineered specifically for thick PVA Stolyar glue (ПВА Столяр):
- Physical brick size: 16.0 x 7.5 x 4.0 mm (1:16 gypsum miniature bricks).
- Courses 1-2 (Foundation / Plinth / Цоколь): laid FLAT ("плашмя") — 16.0 x 7.5 x 4.0 mm
  (7.5 mm wide base for ~2x contact stability on plywood, 100% whole bricks, zero cuts,
  4.2 mm/course -> 8.2 mm authentic plinth with 1.75 mm architectural ledge all around).
- Courses 3-14 (1st & 2nd floor walls): stood ON EDGE ("на ребро") — 16.0 x 4.0 x 7.5 mm
  (4.0 mm wall thickness, 7.5 mm course height, 7.75 mm PVA pitch -> 101.2 mm / 10.1 cm total height,
  +42% taller than the 7.1 cm flat model, using ~190 fewer bricks!).
- Exact same BTI footprint & 1:122 scale (511.0 x 189.25 mm) and 100% authentic BTI window/door layout.
"""

import json
import math
import os
from collections import Counter, defaultdict

# Physical constants (mm) — tuned natively for PVA Stolyar (ПВА Столяр)
BRICK_L = 16.0
BRICK_W = 7.5   # flat width / vertical course height
BRICK_H = 4.0   # flat course height / vertical wall thickness

Q_UNIT = 4.125                    # quarter-brick module (4Q = 16.50 mm = 16.0 + 0.50 mm PVA head seam)
H_UNIT = 2.0 * Q_UNIT             # 8.25 mm = 1 half-brick module (~1.00 m real, scale 1:122)
JOINT_H = 4.0 * Q_UNIT - BRICK_L  # 0.50 mm PVA Stolyar head seam
JOINT_V_FLAT = 0.20               # 0.20 mm PVA bed seam on flat plinth
JOINT_V_VERT = 0.25               # 0.25 mm PVA bed seam on vertical courses
PITCH_FLAT = BRICK_H + JOINT_V_FLAT  # 4.20 mm per flat plinth course
PITCH_VERT = BRICK_W + JOINT_V_VERT  # 7.75 mm per vertical course
CENTER_SHIFT = (BRICK_W - BRICK_H) / 2.0  # 1.75 mm symmetric architectural plinth ledge

NUM_FLAT_COURSES = 2
NUM_COURSES = 14
ALLOWED_Q = {4: "F", 3: "T", 2: "H"}

# Exact same BTI Liter A walls (12 perimeter walls) & 4 optional interior cross-walls
LITER_A_WALLS = [
    # id, label_ru, dir ('H'=along X, 'V'=along Y), fixed_coord (in H_UNIT), start, end,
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


def course_z0(c, pitch_flat=PITCH_FLAT, pitch_vert=PITCH_VERT):
    if c <= NUM_FLAT_COURSES:
        return (c - 1) * pitch_flat
    return NUM_FLAT_COURSES * pitch_flat + (c - NUM_FLAT_COURSES - 1) * pitch_vert


def course_top_h(c, pitch_flat=PITCH_FLAT, pitch_vert=PITCH_VERT):
    dz = BRICK_H if c <= NUM_FLAT_COURSES else BRICK_W
    return course_z0(c, pitch_flat, pitch_vert) + dz


def decompose_q(qa, qb, forbidden_joints):
    """
    Optimal DP decomposition of integer Q-span [qa, qb] into brick lengths {4Q (F), 2Q (H), 3Q (T)}
    while strictly forbidding any internal joint in `forbidden_joints` (100% running-bond stagger)
    and minimizing cuts (maximizing whole 16 mm bricks and minimizing 3/4 cuts).
    """
    length = qb - qa
    if length == 0:
        return []
    assert length >= 2, f"Cannot decompose Q-span [{qa}..{qb}] (length {length}Q < 2Q)"

    inf = (10**9, 10**9)
    dp = {qb: (0, 0)}
    choice = {}
    for pos in range(qb - 1, qa - 1, -1):
        best = inf
        best_sz = None
        for sz, cut_cost in ((4, 0), (2, 1), (3, 2)):
            nxt = pos + sz
            if nxt > qb:
                continue
            if nxt < qb and nxt in forbidden_joints:
                continue
            if nxt in dp:
                cand = (dp[nxt][0] + cut_cost, dp[nxt][1] + 1)
                if cand < best:
                    best = cand
                    best_sz = sz
        if best_sz is not None:
            dp[pos] = best
            choice[pos] = best_sz

    assert qa in dp, (
        f"No staggered Q-decomposition for [{qa}..{qb}] avoiding "
        f"{sorted(j for j in forbidden_joints if qa < j < qb)}"
    )
    out = []
    cur = qa
    while cur < qb:
        sz = choice[cur]
        out.append((cur, cur + sz))
        cur += sz
    return out


def active_openings_on_course(wall, c):
    _, _, _, _, _, _, w1, d1, w2, d2 = wall
    opens = set()
    # Courses 1-2: solid flat foundation/plinth (continuous threshold under doors!)
    # Course 3: 1F vertical sill (doors open!)
    # Courses 4-6: 1F windows + doors (3 vertical courses = 23.0 mm windows, 4 courses = 30.8 mm doors)
    # Course 7: 1F lintels (ODD -> H owns corners!)
    # Courses 8-9: Inter-floor solid belt + 2F sill (interior corridor doors open at c=9..12)
    # Courses 10-12: 2F windows (3 vertical courses = 23.0 mm)
    # Course 13: 2F lintels (ODD -> H owns corners!)
    # Course 14: Top frieze/cornice ring
    if 3 <= c <= 6:
        opens.update(d1)
    if 4 <= c <= 6:
        opens.update(w1)
    if 9 <= c <= 12:
        opens.update(d2)
    if 10 <= c <= 12:
        opens.update(w2)
    return sorted(opens)


def active_typed_openings(wall, c):
    _, _, _, _, _, _, w1, d1, w2, d2 = wall
    res = []
    if 3 <= c <= 6:
        for k in d1:
            res.append((k, "door"))
    if 4 <= c <= 6:
        for k in w1:
            res.append((k, "win"))
    if 9 <= c <= 12:
        for k in d2:
            res.append((k, "door"))
    if 10 <= c <= 12:
        for k in w2:
            res.append((k, "win"))
    res.sort(key=lambda t: t[0])
    return res


def generate_all_bricks():
    all_bricks = []
    prev_joints = defaultdict(set)

    for c in range(1, NUM_COURSES + 1):
        h_owns_corners = (c % 2 == 1)
        is_flat = (c <= NUM_FLAT_COURSES)
        z0 = course_z0(c)
        dz = BRICK_H if is_flat else BRICK_W

        for part, wall_list in (("main", LITER_A_WALLS), ("interior", INTERIOR_WALLS)):
            for w in wall_list:
                wid, label, d, fix, s0, s1, *_ = w

                if is_flat:
                    # Courses 1-2: solid flat plinth ("плашмя"), 100% whole bricks on Liter A!
                    if part == "main":
                        if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                            t0, t1 = s0, s1
                        else:
                            t0, t1 = s0 + 1, s1 - 1
                        assert (t1 - t0) % 2 == 0, f"Flat plinth main wall {wid} c={c} odd span [{t0}..{t1}]"
                        spans = [(a, a + 2) for a in range(t0, t1, 2)]
                    else:
                        t0, t1 = s0, s1
                        if c == 1:
                            spans = [(6, 7)] + [(a, a + 2) for a in range(7, 15, 2)]
                        else:
                            spans = [(a, a + 2) for a in range(6, 14, 2)] + [(14, 15)]

                    cur_j = set()
                    for a, b in spans:
                        u = b - a  # 2 = F, 1 = H
                        btype = "F" if u == 2 else "H"
                        phys_len = u * H_UNIT - JOINT_H
                        if d == "H":
                            x0, dx = a * H_UNIT, phys_len
                            y0, dy = fix * H_UNIT, BRICK_W
                        else:
                            x0, dx = fix * H_UNIT, BRICK_W
                            y0, dy = a * H_UNIT, phys_len
                        all_bricks.append({
                            "c": c,
                            "part": part,
                            "wall": wid,
                            "dir": d,
                            "orient": "flat",
                            "type": btype,
                            "lintel": False,
                            "x0": round(x0, 3),
                            "y0": round(y0, 3),
                            "z0": round(z0, 3),
                            "dx": round(dx, 3),
                            "dy": round(dy, 3),
                            "dz": round(dz, 3),
                        })
                        if b < t1:
                            cur_j.add(2 * b)
                    prev_joints[wid] = cur_j
                else:
                    # Courses 3-14: vertical on-edge walls ("на ребро") centered on the 7.5 mm plinth!
                    if part == "main":
                        if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                            q0, q1 = 2 * s0, 2 * s1 - 1
                        else:
                            q0, q1 = 2 * s0 + 1, 2 * s1 - 2
                    else:
                        # Interior vertical cross-wall fits cleanly between W9 (Q=10) and W10/W11 (Q=30)
                        q0, q1 = 2 * (s0 - 1) + 1, 2 * s1

                    cur_opens = active_openings_on_course(w, c)
                    prev_opens = active_openings_on_course(w, c - 1) if c > NUM_FLAT_COURSES + 1 else []
                    bridged = sorted(k for k in prev_opens if k not in cur_opens)
                    # Course 3 sits shifted +1.75 mm on flat plinth Course 2; from Course 4+ enforce strict Q-joint stagger
                    forb = set() if c == NUM_FLAT_COURSES + 1 else prev_joints[wid]

                    intervals = []
                    if bridged:
                        assert not cur_opens, f"Mixed lintel + openings on {wid} c={c}"
                        cur = q0
                        for k in bridged:
                            la, lb = 2 * k - 1, 2 * k + 3
                            assert la >= cur, f"Lintel overlap/underflow on {wid} c={c} k={k}: la={la} < cur={cur}"
                            if la > cur:
                                for pa, pb in decompose_q(cur, la, forb):
                                    intervals.append((pa, pb, False))
                            intervals.append((la, lb, True))
                            cur = lb
                        if q1 > cur:
                            for pa, pb in decompose_q(cur, q1, forb):
                                intervals.append((pa, pb, False))
                    elif cur_opens:
                        cur = q0
                        for k in cur_opens:
                            oa, ob = 2 * k, 2 * k + 2
                            assert oa >= cur and ob <= q1, f"Opening {k} out of bounds [{q0},{q1}] on {wid} c={c}"
                            if oa > cur:
                                for pa, pb in decompose_q(cur, oa, forb):
                                    intervals.append((pa, pb, False))
                            cur = ob
                        if q1 > cur:
                            for pa, pb in decompose_q(cur, q1, forb):
                                intervals.append((pa, pb, False))
                    else:
                        for pa, pb in decompose_q(q0, q1, forb):
                            intervals.append((pa, pb, False))

                    cur_j = set()
                    for idx_i, (qa, qb, is_lintel) in enumerate(intervals):
                        sz = qb - qa
                        assert sz in ALLOWED_Q, f"Disallowed Q-size {sz} on {wid} c={c}"
                        btype = ALLOWED_Q[sz]
                        phys_len = sz * Q_UNIT - JOINT_H
                        if d == "H":
                            x0 = qa * Q_UNIT + CENTER_SHIFT
                            dx = phys_len
                            y0 = 2 * fix * Q_UNIT + CENTER_SHIFT
                            dy = BRICK_H
                        else:
                            x0 = 2 * fix * Q_UNIT + CENTER_SHIFT
                            dx = BRICK_H
                            y0 = qa * Q_UNIT + CENTER_SHIFT
                            dy = phys_len
                        all_bricks.append({
                            "c": c,
                            "part": part,
                            "wall": wid,
                            "dir": d,
                            "orient": "vert",
                            "type": btype,
                            "lintel": is_lintel,
                            "x0": round(x0, 3),
                            "y0": round(y0, 3),
                            "z0": round(z0, 3),
                            "dx": round(dx, 3),
                            "dy": round(dy, 3),
                            "dz": round(dz, 3),
                        })
                        if idx_i + 1 < len(intervals) and intervals[idx_i + 1][0] == qb:
                            cur_j.add(qb)
                    prev_joints[wid] = cur_j

    return all_bricks


def validate_physics(bricks):
    by_course = defaultdict(list)
    for b in bricks:
        by_course[b["c"]].append(b)

    errors = []

    # Check 1 & 2: Exact brick sizes (flat vs vertical) & zero same-course collisions
    for c, blist in sorted(by_course.items()):
        is_flat = (c <= NUM_FLAT_COURSES)
        exp_w = BRICK_W if is_flat else BRICK_H
        exp_dz = BRICK_H if is_flat else BRICK_W
        exp_lens = (16.0, 7.75) if is_flat else (16.0, 11.875, 7.75)

        for i, a in enumerate(blist):
            L = max(a["dx"], a["dy"])
            W = min(a["dx"], a["dy"])
            if abs(W - exp_w) > 1e-6 or abs(a["dz"] - exp_dz) > 1e-6:
                errors.append(f"Bad cross-section c={c} {a['wall']}: {a['dx']}x{a['dy']}x{a['dz']} (expected W={exp_w}, dz={exp_dz})")
            if not any(abs(L - target) < 1e-6 for target in exp_lens):
                errors.append(f"Bad length c={c} {a['wall']}: L={L} (allowed {exp_lens})")
            for j in range(i + 1, len(blist)):
                b = blist[j]
                ox = min(a["x0"] + a["dx"], b["x0"] + b["dx"]) - max(a["x0"], b["x0"])
                oy = min(a["y0"] + a["dy"], b["y0"] + b["dy"]) - max(a["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    errors.append(f"COLLISION c={c}: {a['wall']}({a['x0']},{a['y0']}) vs {b['wall']}({b['x0']},{b['y0']})")

    # Check 3: Gravity, balance & lintel bearing from course c-1 (including flat plinth -> vertical transition!)
    min_lintel_bearing = 999.0
    min_support_ratio = 999.0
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
                min_lintel_bearing = min(min_lintel_bearing, left_sup, right_sup)
                if left_sup < 3.0 or right_sup < 3.0:
                    errors.append(f"WEAK LINTEL c={c} {a['wall']}: left={left_sup:.2f}mm right={right_sup:.2f}mm")
            else:
                ratio = sup_area / total_area
                min_support_ratio = min(min_support_ratio, ratio)
                if ratio < 0.85:
                    errors.append(f"LOW SUPPORT c={c} {a['wall']}: {ratio*100:.1f}%")

    # Check 4: All 12 corners of Liter A locked & alternating H/V across ALL 14 courses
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

    # Check 5: Running-bond joint stagger across ALL consecutive courses (1..14) on ALL 16 walls
    min_joint_stagger = 999.0
    for w in LITER_A_WALLS + INTERIOR_WALLS:
        wid, _, d = w[0], w[1], w[2]
        for c1 in range(1, NUM_COURSES):
            c2 = c1 + 1
            def internal_joints(blist):
                s = sorted(blist, key=lambda b: b["x0"] if d == "H" else b["y0"])
                pts = []
                for i in range(len(s) - 1):
                    end_i = (s[i]["x0"] + s[i]["dx"]) if d == "H" else (s[i]["y0"] + s[i]["dy"])
                    start_n = s[i + 1]["x0"] if d == "H" else s[i + 1]["y0"]
                    if abs((start_n - end_i) - JOINT_H) < 0.08:
                        pts.append((end_i + start_n) / 2.0)
                return pts
            j1 = internal_joints([b for b in by_course[c1] if b["wall"] == wid])
            j2 = internal_joints([b for b in by_course[c2] if b["wall"] == wid])
            for p1 in j1:
                for p2 in j2:
                    dist = abs(p1 - p2)
                    min_joint_stagger = min(min_joint_stagger, dist)
                    if dist < 2.0:
                        errors.append(f"ALIGNED VERTICAL JOINTS {wid} c={c1}->{c2}: {p1:.2f} vs {p2:.2f} (dist={dist:.2f}mm)")

    # Check 6: Plinth containment — Course 3 vertical main walls must sit completely inside Course 2 plinth width
    for a in by_course[3]:
        if a["part"] != "main":
            continue
        # Verify cross-wall bounds sit squarely inside [0..511] x [0..189.25] with >= 1.5 mm plinth margin
        if a["dir"] == "H":
            if a["y0"] < 1.5 or a["y0"] + a["dy"] > 61 * H_UNIT + BRICK_W - 1.5:
                errors.append(f"PLINTH EDGE OVERHANG c=3 {a['wall']}")
        else:
            if a["x0"] < 1.5 or a["x0"] + a["dx"] > 22 * H_UNIT + BRICK_W - 1.5:
                errors.append(f"PLINTH EDGE OVERHANG c=3 {a['wall']}")

    # Check 7: BTI opening counts
    w_map = {w[0]: w for w in LITER_A_WALLS}
    assert len(w_map["W1"][6]) == 4 and len(w_map["W1"][7]) == 0 and len(w_map["W1"][8]) == 4 and len(w_map["W1"][9]) == 0
    assert len(w_map["W9"][6]) == 14 and len(w_map["W9"][8]) == 15
    assert len(w_map["W7"][6]) == 1 and len(w_map["W7"][8]) == 2
    assert len(w_map["W5"][6]) == 0 and len(w_map["W5"][8]) == 0
    assert len(w_map["W6"][6]) == 2 and len(w_map["W6"][8]) == 2
    assert len(w_map["W10"][6]) == 6 and len(w_map["W11"][6]) == 6
    assert len(w_map["W12"][6]) == 4 and len(w_map["W12"][7]) == 1 and len(w_map["W12"][8]) == 5
    assert len(w_map["W2"][6]) == 4 and len(w_map["W2"][7]) == 1 and len(w_map["W2"][8]) == 5

    return errors, {
        "min_lintel_bearing_mm": round(min_lintel_bearing, 3),
        "min_support_pct": round(min_support_ratio * 100.0, 1),
        "min_joint_stagger_mm": round(min_joint_stagger, 3),
    }


def summarize(bricks):
    stats = {}
    for p in ("main", "interior"):
        pb = [b for b in bricks if b["part"] == p]
        counts = Counter(b["type"] for b in pb)
        flat_cnt = sum(1 for b in pb if b["orient"] == "flat")
        vert_cnt = sum(1 for b in pb if b["orient"] == "vert")
        raw_needed = counts["F"] + math.ceil(counts["H"] / 2) + counts["T"]
        stats[p] = {
            "total_pieces": len(pb),
            "flat_pieces": flat_cnt,
            "vert_pieces": vert_cnt,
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
        f.write("# Historic School No. 1, Ershov (1939) — Vertical On-Edge Miniature Gypsum Brick Shell\n")
        f.write("# Brick: 16x7.5x4 mm | Courses 1-2 flat plinth (7.5mm wide) + Courses 3-14 on edge (7.5mm tall, 4mm thick)\n")
        f.write("# Units: 1 unit = 1 mm | Y-up | PVA Stolyar | Scale 1:122 (511.0 x 189.25 x 101.2 mm)\n")
        v_idx = 1
        by_group = defaultdict(list)
        for b in bricks:
            by_group[(b["part"], b["c"], b["orient"])].append(b)
        for (part, c, orient), blist in sorted(by_group.items()):
            f.write(f"\ng {part}_Course_{c:02d}_{orient}\n")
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
                faces = [
                    (o+0, o+1, o+2, o+3),
                    (o+4, o+7, o+6, o+5),
                    (o+0, o+4, o+5, o+1),
                    (o+2, o+6, o+7, o+3),
                    (o+0, o+3, o+7, o+4),
                    (o+1, o+5, o+6, o+2),
                ]
                for a, b2, c2, d2 in faces:
                    f.write(f"f {a} {b2} {c2} {d2}\n")
                v_idx += 8


def export_1to1_a4_pdf(bricks, out_path):
    """
    Generate exact 1:1 millimeter-scale 3-sheet A4 Landscape tiled PDF template
    for the PVA Stolyar vertical-brick build (511.0 x 189.25 mm):
    - Draws Course 1 flat plinth bricks (7.5 mm wide, 100% whole bricks) at 1:1 mm scale.
    - Overlays crisp orange dashed outlines of Course 3 vertical walls (4.0 mm thick, centered with 1.75 mm ledge)
      so the builder sees both the flat plinth and the centered vertical wall axis on one sheet!
    """
    import pymupdf

    MM_TO_PT = 72.0 / 25.4
    PAGE_W_MM = 297.0
    PAGE_H_MM = 210.0

    # Cut lines snapped cleanly to W9 PVA joints (Y = 18*8.25 - 0.25 = 148.25 and Y = 46*8.25 - 0.25 = 379.25 mm)
    tiles = [
        ("ЛИСТ 1 из 3 — Север (СЗ крыло)",                 -28.0, 162.0, None,   148.25),
        ("ЛИСТ 2 из 3 — Центр (Спортзал / Ризалит)",       135.0, 392.0, 148.25, 379.25),
        ("ЛИСТ 3 из 3 — Юг (Главный вход + ЮЗ крыло)",     366.0, 536.0, 379.25, None),
    ]

    c1_bricks = [b for b in bricks if b["c"] == 1]
    c3_main_bricks = [b for b in bricks if b["c"] == 3 and b["part"] == "main"]

    doc = pymupdf.open()
    for idx, (title, y_min, y_max, cut_left, cut_right) in enumerate(tiles, 1):
        page = doc.new_page(width=PAGE_W_MM * MM_TO_PT, height=PAGE_H_MM * MM_TO_PT)
        shape = page.new_shape()

        margin_x = 18.0
        margin_y = 10.375  # (210 - 189.25) / 2 = 10.375 mm top & bottom margins!

        def pt(ym, xm):
            return pymupdf.Point((margin_x + (ym - y_min)) * MM_TO_PT, (margin_y + xm) * MM_TO_PT)

        # Light 16.5 mm (1 full brick + 0.5 mm PVA seam) reference grid
        grid_y_start = max(0.0, y_min)
        grid_y_end = min(511.0, y_max)
        gy = math.ceil(grid_y_start / 16.5) * 16.5
        while gy <= grid_y_end + 1e-6:
            shape.draw_line(pt(gy, 0), pt(gy, 189.25))
            gy += 16.5
        if grid_y_end > grid_y_start:
            gx = 0.0
            while gx <= 189.5:
                shape.draw_line(pt(grid_y_start, gx), pt(grid_y_end, gx))
                gx += 16.5
        shape.finish(color=(0.88, 0.88, 0.88), width=0.3)

        # Registration cut/tape lines + crosshairs
        for cy_line in (cut_left, cut_right):
            if cy_line is not None:
                shape.draw_line(pt(cy_line, -2), pt(cy_line, 191.25))
                shape.finish(color=(0.15, 0.45, 0.85), width=0.7, dashes="[4 3] 0")
                for cx_mark in (20.0, 94.5, 169.0):
                    p = pt(cy_line, cx_mark)
                    r = 4.0 * MM_TO_PT
                    shape.draw_circle(p, r * 0.65)
                    shape.draw_line(pymupdf.Point(p.x - r, p.y), pymupdf.Point(p.x + r, p.y))
                    shape.draw_line(pymupdf.Point(p.x, p.y - r), pymupdf.Point(p.x, p.y + r))
                    shape.finish(color=(0.15, 0.45, 0.85), width=0.6)

        # 1. Draw Course 1 flat plinth bricks (7.5 mm wide) at exact 1:1 mm scale
        for b in c1_bricks:
            bx0, by0 = b["x0"], b["y0"]
            bx1, by1 = bx0 + b["dx"], by0 + b["dy"]
            if by1 < y_min or by0 > y_max:
                continue
            cy0 = max(by0, y_min)
            cy1 = min(by1, y_max)
            rect = pymupdf.Rect(pt(cy0, bx0), pt(cy1, bx1))
            if b["part"] == "main":
                fill = (0.94, 0.90, 0.82)
                stroke = (0.20, 0.14, 0.10)
                w = 0.75
            else:
                fill = (0.88, 0.91, 0.96)
                stroke = (0.35, 0.45, 0.65)
                w = 0.5
            shape.draw_rect(rect)
            shape.finish(color=stroke, fill=fill, width=w, dashes="[2 2] 0" if b["part"] == "interior" else None)

        # 2. Overlay Course 3 vertical wall footprint (4.0 mm thick, centered with 1.75 mm plinth ledge)
        for b in c3_main_bricks:
            bx0, by0 = b["x0"], b["y0"]
            bx1, by1 = bx0 + b["dx"], by0 + b["dy"]
            if by1 < y_min or by0 > y_max:
                continue
            cy0 = max(by0, y_min)
            cy1 = min(by1, y_max)
            rect = pymupdf.Rect(pt(cy0, bx0), pt(cy1, bx1))
            shape.draw_rect(rect)
            shape.finish(color=(0.82, 0.34, 0.08), fill=None, width=0.55, dashes="[2 1.5] 0")

        # 100.0 mm Exact Calibration Scale Bar
        bar_y = 0.0 if idx == 1 else (y_min + 22.0)
        bar_x = 166.0 if idx != 2 else 18.0
        shape.draw_rect(pymupdf.Rect(pt(bar_y, bar_x), pt(bar_y + 100.0, bar_x + 4.0)))
        shape.finish(color=(0.1, 0.1, 0.1), fill=(0.95, 0.95, 0.95), width=0.7)
        for seg in range(10):
            if seg % 2 == 0:
                shape.draw_rect(pymupdf.Rect(pt(bar_y + seg * 10.0, bar_x), pt(bar_y + (seg + 1) * 10.0, bar_x + 4.0)))
                shape.finish(color=(0.1, 0.1, 0.1), fill=(0.15, 0.15, 0.15), width=0.4)

        shape.commit()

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

        if idx == 1:
            page.insert_text(
                pymupdf.Point(18 * MM_TO_PT, 195.0 * MM_TO_PT),
                f"Школа №1 г. Ершов — НА РЕБРО (ПВА Столяр, цоколь 1–2 ряд плашмя, 3–14 на ребро) | {title}",
                fontsize=7.8, fontname=fname, color=(0.1, 0.1, 0.1)
            )
            page.insert_text(pt(-24, 66), "← СЕВЕР", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
            page.insert_text(pt(16, 46), "↑ ЗАПАД (главный фасад)", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
        elif idx == 2:
            page.insert_text(
                pymupdf.Point(36 * MM_TO_PT, 16.0 * MM_TO_PT),
                f"Школа №1 г. Ершов — НА РЕБРО (ПВА Столяр, 511 × 189.3 × 101.2 мм) | {title}",
                fontsize=7.8, fontname=fname, color=(0.1, 0.1, 0.1)
            )
            page.insert_text(pt(238, 173), "ДВЕРЬ СПОРТЗАЛА (с 3 ряда) ↓", fontsize=6.8, fontname=fname, color=(0.7, 0.15, 0.1))
            page.insert_text(pt(225, 106), "Центральный восточный ризалит (Спортзал)", fontsize=7.5, fontname=fname, color=(0.25, 0.25, 0.3))
        elif idx == 3:
            page.insert_text(pt(445, 113), "ГЛАВНЫЙ ВХОД (с 3 ряда) →", fontsize=6.8, fontname=fname, color=(0.75, 0.1, 0.1))
            lx = 194.0 * MM_TO_PT
            page.insert_text(pymupdf.Point(lx, 17 * MM_TO_PT), "Школа №1 г. Ершов — НА РЕБРО", fontsize=8.8, fontname=fname, color=(0.1, 0.1, 0.1))
            page.insert_text(pymupdf.Point(lx, 23 * MM_TO_PT), "ЛИСТ 3 из 3 · ПВА Столяр (1:1)", fontsize=7.8, fontname=fname, color=(0.3, 0.3, 0.35))
            page.insert_text(pymupdf.Point(lx, 34 * MM_TO_PT), "Условные обозначения:", fontsize=8.5, fontname=fname, color=(0.1, 0.1, 0.1))
            page.insert_text(pymupdf.Point(lx, 41 * MM_TO_PT), "• Бежевый — Ряд 1 цоколя (плашмя 7.5 мм,", fontsize=7.3, fontname=fname, color=(0.25, 0.18, 0.12))
            page.insert_text(pymupdf.Point(lx, 46.5 * MM_TO_PT), "   100% ЦЕЛЫЕ кирпичи без резки!)", fontsize=7.3, fontname=fname, color=(0.25, 0.18, 0.12))
            page.insert_text(pymupdf.Point(lx, 53.5 * MM_TO_PT), "• Оранжевый пунктир — ось стен 3-го ряда", fontsize=7.3, fontname=fname, color=(0.75, 0.30, 0.06))
            page.insert_text(pymupdf.Point(lx, 59 * MM_TO_PT), "   (на ребро 4.0 мм, отступ 1.75 мм)", fontsize=7.3, fontname=fname, color=(0.75, 0.30, 0.06))
            page.insert_text(pymupdf.Point(lx, 66 * MM_TO_PT), "• Голубой пунктир — Перегородки (опц.)", fontsize=7.3, fontname=fname, color=(0.25, 0.38, 0.60))
            page.insert_text(pymupdf.Point(lx, 78 * MM_TO_PT), "Сборка фундамента (Ряды 1–2):", fontsize=8.2, fontname=fname, color=(0.1, 0.25, 0.55))
            page.insert_text(pymupdf.Point(lx, 85 * MM_TO_PT), "1. Проверьте линейкой шкалу 100 мм.", fontsize=7.3, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 91 * MM_TO_PT), "2. Обрежьте по синему пунктиру и склейте.", fontsize=7.3, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 97 * MM_TO_PT), "3. Выложите Ряды 1 и 2 ПЛАШМЯ сплошь.", fontsize=7.3, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 103 * MM_TO_PT), "4. С Ряда 3 ставьте кирпичи НА РЕБРО", fontsize=7.3, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 109 * MM_TO_PT), "   строго по центру цоколя (выступ 1.75 мм)!", fontsize=7.3, fontname=fname, color=(0.2, 0.2, 0.2))
            page.insert_text(pymupdf.Point(lx, 122 * MM_TO_PT), "Габарит Литера А: 511.0 × 189.3 мм", fontsize=7.6, fontname=fname, color=(0.15, 0.15, 0.15))
            page.insert_text(pymupdf.Point(lx, 129 * MM_TO_PT), "Высота 14 рядов: 101.2 мм (10.1 см!)", fontsize=7.6, fontname=fname, color=(0.15, 0.15, 0.15))
            page.insert_text(pymupdf.Point(lx, 136 * MM_TO_PT), "Клей: ПВА Столяр (шов ~0.5 мм)", fontsize=7.6, fontname=fname, color=(0.1, 0.55, 0.35))
            page.insert_text(pymupdf.Point(lx, 146 * MM_TO_PT), "Расход (Литер А): 1 123 шт (+10% = 1 236)", fontsize=7.3, fontname=fname, color=(0.25, 0.25, 0.25))

    doc.subset_fonts()
    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def main():
    bricks = generate_all_bricks()
    errors, metrics = validate_physics(bricks)
    stats = summarize(bricks)

    print("=== VERTICAL MODEL VALIDATION RESULT ===")
    if errors:
        print(f"FAILED with {len(errors)} errors!")
        for e in errors[:30]:
            print("  ERROR:", e)
        raise SystemExit(1)
    else:
        print(
            f"ALL 7 CHECK SUITES PASSED! 0 collisions, 0 floating/unbalanced bricks, "
            f"min lintel bearing = {metrics['min_lintel_bearing_mm']} mm (both sides), "
            f"min support = {metrics['min_support_pct']}%, "
            f"min joint stagger = {metrics['min_joint_stagger_mm']} mm across all 13 transitions & 16 walls, "
            f"12/12 Liter A corners locked & alternating, BTI counts verified!"
        )

    print("\n=== BILL OF MATERIALS (VERTICAL ON-EDGE) ===")
    for p, s in stats.items():
        print(
            f"  {p:10s}: {s['total_pieces']:4d} pieces (flat={s['flat_pieces']:3d}, vert={s['vert_pieces']:4d} | "
            f"F={s['F']:3d}, H={s['H']:3d}, T={s['T']:3d}) -> {s['raw_bricks']:4d} raw (+10% = {s['raw_with_10pct_reserve']})"
        )

    out_dir = os.path.dirname(os.path.abspath(__file__))

    part_map = {"main": 0, "interior": 1}
    type_map = {"F": 0, "H": 1, "T": 2}
    orient_map = {"flat": 0, "vert": 1}

    # Format: [c, part_idx, wall_id, type_idx, lintel_int, orient_int, x0, y0, z0, dx, dy, dz]
    compact_bricks = [
        [
            b["c"], part_map[b["part"]], b["wall"], type_map[b["type"]],
            1 if b["lintel"] else 0, orient_map[b["orient"]],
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
    clear_open_w = round(2 * Q_UNIT + JOINT_H, 2)  # 8.75 mm
    for c in range(1, NUM_COURSES + 1):
        olist = []
        for w, pidx in all_wall_defs:
            wid, label, d, fix, s0, s1, *_ = w
            for k, otype in active_typed_openings(w, c):
                if d == "H":
                    ox0 = round(2 * k * Q_UNIT + CENTER_SHIFT - JOINT_H, 2)
                    oy0 = round(2 * fix * Q_UNIT + CENTER_SHIFT, 2)
                    odx, ody = clear_open_w, BRICK_H
                else:
                    ox0 = round(2 * fix * Q_UNIT + CENTER_SHIFT, 2)
                    oy0 = round(2 * k * Q_UNIT + CENTER_SHIFT - JOINT_H, 2)
                    odx, ody = BRICK_H, clear_open_w
                olist.append([pidx, wid, 1 if otype == "door" else 0, ox0, oy0, odx, ody])
        openings_by_course[str(c)] = olist

    wall_meta = {}
    for w, pidx in all_wall_defs:
        wall_meta[w[0]] = {"label": w[1], "dir": w[2], "fixed": w[3], "s0": w[4], "s1": w[5], "part": pidx}

    course_notes = [
        {"c": 1, "orient": "flat", "stage": "Фундамент плашмя (1/2)", "title": "Ряд 1 — Базовый цоколь ПЛАШМЯ (100% целые кирпичи)",
         "desc": "Закладываем прочный фундамент ПЛАШМЯ (ширина 7.5 мм, высота 4.0 мм) на клей ПВА Столяр прямо по шаблону 1:1. Все 88 кирпичей Литера А — ЦЕЛЫЕ, без единой резки! Сплошной контур без разрывов под двери даёт жёсткое основание и имитирует реальный цоколь школы 1939 года."},
        {"c": 2, "orient": "flat", "stage": "Фундамент плашмя (2/2)", "title": "Ряд 2 — Верх цоколя ПЛАШМЯ (перевязка углов, 100% целые)",
         "desc": "Второй и последний плоский ряд (высота цоколя ~8.2 мм ≈ 1.0 м в реале). Продольные стены выходят на все 12 углов, намертво запирая фундамент в полкирпича. Опять 88 ЦЕЛЫХ кирпичей без единой резки! Дайте цоколю подсохнуть 15–20 мин, прежде чем ставить стены на ребро."},
        {"c": 3, "orient": "vert", "stage": "Переход на ребро (1 эт.)", "title": "Ряд 3 — ПЕРЕХОД НА РЕБРО! Подоконный ряд 1-го этажа (+7.5 мм)",
         "desc": "Поднимаем кирпичи вертикально НА РЕБРО (высота 7.5 мм, толщина 4.0 мм)! Ставим их строго по центру 7.5-мм цоколя — с каждой стороны остаётся аккуратный архитектурный выступ цоколя по ~1.75 мм (отлично виден на 2D-подложке!). На этом ряду открываются 2 наружные двери 1-го этажа (южный главный вход и дверь спортзала на востоке)."},
        {"c": 4, "orient": "vert", "stage": "Стены 1-го этажа (на ребро)", "title": "Ряд 4 — Открытие окон 1-го этажа (1 из 3, высота +7.5 мм)",
         "desc": "Начинаются все оконные проёмы 1-го этажа строго по БТИ (14 окон на главном западном фасаде, 1 на западе СЗ-крыла, 2 на ЮЗ-крыле, 6+6 на восточном коридоре, 4+дверь на востоке спортзала, 2 на юге спортзала). Ширина каждого проёма — 8.75 мм. Углы чередуются в перевязку на толщину 4 мм."},
        {"c": 5, "orient": "vert", "stage": "Стены 1-го этажа (на ребро)", "title": "Ряд 5 — Окна 1-го этажа (2 из 3, перевязка простенков)",
         "desc": "Продолжаем простенки 1-го этажа на ребро со строгим смещением всех вертикальных швов минимум на 4.1 мм. Проверяйте вертикальность тонких 4-мм стен маленьким угольником и калибром 8.75 мм в проёмах."},
        {"c": 6, "orient": "vert", "stage": "Стены 1-го этажа (на ребро)", "title": "Ряд 6 — Верх окон и дверей 1-го этажа (3 из 3)",
         "desc": "Завершающий ряд проёмов 1-го этажа! Три ряда на ребро дают высоту окон 23.0 мм (пропорция 2.6:1 — почти 1 в 1 как реальные высокие окна сталинской школы 1939 г.!), высота дверей — 30.8 мм. Дайте ПВА Столяр схватиться 15–20 мин перед укладкой перемычек."},
        {"c": 7, "orient": "vert", "stage": "Перемычки 1-го этажа", "title": "Ряд 7 — ПЕРЕМЫЧКИ 1-го этажа на ребро (ключевой ряд!)",
         "desc": "Все 47 окон и дверей 1-го этажа перекрываются ЦЕЛЫМИ кирпичами 16 мм, поставленными НА РЕБРО! Опора по 3.63 мм с каждой стороны (прочнее, чем в плоской кладке!), а ребро высотой 7.5 мм работает как жёсткая балка — в 6.6 раза жёстче на изгиб, чем плашмя!"},
        {"c": 8, "orient": "vert", "stage": "Междуэтажный пояс", "title": "Ряд 8 — Сплошной пояс жёсткости 1–2 этажа (1 из 2)",
         "desc": "Сплошной обвязочный ряд по всему периметру Литера А (с перевязкой всех 12 углов и смещением всех швов над перемычками 7-го ряда). Связывает стены 1-го этажа в жёсткую коробку на высоте ~54.7 мм."},
        {"c": 9, "orient": "vert", "stage": "Междуэтажный пояс", "title": "Ряд 9 — Подоконный пояс 2-го этажа (2 из 2)",
         "desc": "Второй сплошной ряд междуэтажного пояса (высота ~62.4 мм). Задаёт идеально ровную подоконную линию 2-го этажа (если включены внутренние перегородки — в них открываются коридорные проёмы 2-го этажа)."},
        {"c": 10, "orient": "vert", "stage": "Стены 2-го этажа (на ребро)", "title": "Ряд 10 — Открытие окон 2-го этажа (1 из 3)",
         "desc": "Начинаются все окна 2-го этажа строго по БТИ! Отличия от 1-го этажа сохранены: на главном западном фасаде все 15 окон (добавляется центральное), на западе СЗ-крыла 2 окна, над южным входом и дверью спортзала — окна (по 5 окон на торце и востоке ризалита)."},
        {"c": 11, "orient": "vert", "stage": "Стены 2-го этажа (на ребро)", "title": "Ряд 11 — Окна 2-го этажа (2 из 3, перевязка простенков)",
         "desc": "Середина окон 2-го этажа (высота уже ~77.9 мм — выше всей плоской модели!). Контролируйте вертикальность длинного западного фасада угольником."},
        {"c": 12, "orient": "vert", "stage": "Стены 2-го этажа (на ребро)", "title": "Ряд 12 — Верх окон 2-го этажа (3 из 3)",
         "desc": "Верхний ряд оконных простенков 2-го этажа (высота ~85.7 мм). Дайте клею ПВА Столяр подсохнуть 15–20 минут перед установкой верхних перемычек."},
        {"c": 13, "orient": "vert", "stage": "Перемычки и фриз 2-го эт.", "title": "Ряд 13 — ПЕРЕМЫЧКИ 2-го этажа на ребро (ключевой ряд!)",
         "desc": "Перекрываем все 49 окон 2-го этажа целыми кирпичами 16 мм на ребро с симметричной опорой 3.63 мм на оба простенка — аналогично 7-му ряду."},
        {"c": 14, "orient": "vert", "stage": "Перемычки и фриз 2-го эт.", "title": "Ряд 14 — Финальный карнизный пояс под крышу (10.1 см!)",
         "desc": "Завершающий сплошной ряд на ребро связывает верхние перемычки в монолитный верхний контур на высоте 101.2 мм (10.1 см — на 42% выше классической плоской кладки при меньшем расходе кирпичей!). Готово под съёмную крышу и рамы!"},
    ]

    model_len = round(62 * H_UNIT - JOINT_H, 2)  # 511.0 mm
    model_wid = round(23 * H_UNIT - JOINT_H, 2)  # 189.25 mm
    h_pva = round(course_top_h(NUM_COURSES, PITCH_FLAT, PITCH_VERT), 1)       # 101.2 mm
    h_pva_tight = round(course_top_h(NUM_COURSES, 4.15, 7.65), 1)             # 99.9 mm

    model_data = {
        "meta": {
            "variant": "vertical_hybrid",
            "school": "МОУ СОШ № 1 г. Ершова (старое здание, 1939 г.) — Вариант НА РЕБРО",
            "address": "Саратовская обл., г. Ершов, ул. XXII съезда партии, д. 23",
            "real_dims_m": {
                "length_A": 62.5, "width_max": 22.85, "width_wings": 16.0,
                "width_spine": 11.2, "height_eaves": 8.8,
                "area_1f": 679.1, "area_2f": 672.3, "area_total": 1351.4,
                "corridor_len": 47.9
            },
            "brick_mm": {
                "L": BRICK_L, "W_flat": BRICK_W, "H_flat": BRICK_H,
                "W_vert": BRICK_H, "H_vert": BRICK_W,
                "joint_h": JOINT_H,
                "joint_v_flat": JOINT_V_FLAT, "joint_v_vert": JOINT_V_VERT,
                "Q_unit": Q_UNIT, "H_unit": H_UNIT,
                "pitch_flat": PITCH_FLAT, "pitch_vert": PITCH_VERT,
                "plinth_ledge": CENTER_SHIFT,
                "half_L": 7.75, "three_quarter_L": 11.88, "opening_W": clear_open_w,
                "lintel_bearing": metrics["min_lintel_bearing_mm"],
            },
            "model_mm_pva": {
                "length_A": model_len, "width_max": model_wid,
                "height": h_pva,
                "pitch_flat": PITCH_FLAT, "pitch_vert": PITCH_VERT,
                "scale": "1:122"
            },
            "model_mm_pva_tight": {
                "length_A": 503.5, "width_max": 186.5,
                "height": h_pva_tight,
                "pitch_flat": 4.15, "pitch_vert": 7.65,
                "scale": "1:124"
            },
            "num_flat_courses": NUM_FLAT_COURSES,
            "num_courses": NUM_COURSES,
            "lintel_courses": [7, 13],
            "grid_bounds": {"x_min": 0, "x_max": model_wid, "y_min": 0, "y_max": model_len},
            "validation": metrics,
        },
        "stats": stats,
        "walls": wall_meta,
        "courses": course_notes,
        "openings": openings_by_course,
        "bricks": compact_bricks,
    }

    json_path = os.path.join(out_dir, "model_data_vertical.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(model_data, f, ensure_ascii=False, separators=(",", ":"))

    js_path = os.path.join(out_dir, "model_data_vertical.js")
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("window.SCHOOL_VERTICAL_MODEL_DATA = ")
        json.dump(model_data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    obj_path = os.path.join(out_dir, "ershov_school1_bricks_vertical.obj")
    export_obj(bricks, obj_path)

    pdf_path = os.path.join(out_dir, "base_template_vertical_1to1_A4.pdf")
    export_1to1_a4_pdf(bricks, pdf_path)

    print("\nExported vertical assets:")
    for p in (json_path, js_path, obj_path, pdf_path):
        print(f"  {os.path.basename(p):40s} ({os.path.getsize(p):,} bytes)")


if __name__ == "__main__":
    main()
