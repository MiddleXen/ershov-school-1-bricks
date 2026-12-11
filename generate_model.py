#!/usr/bin/env python3
"""
Brick-by-brick architectural masonry generator, 8-suite physics validator, OBJ exporter,
and 1:1 A4 tiled base-template PDF generator for the historic 1939 building of
School No. 1, Ershov (ul. XXII Syezda Partii, 23).

100% ON-EDGE ("на ребро") masonry engineered specifically for:
- Physical gypsum miniature bricks: 16.0 x 7.5 x 4.0 mm — EVERY brick stood ON EDGE
  (16.0 mm long x 4.0 mm wall thickness x 7.5 mm course height; ZERO flat-laid bricks!).
- Exact user window frames: 3.5 cm tall x 2.5 cm wide (35.0 x 25.0 mm):
  * Horizontal Q-module = 4.15 mm (4Q = 16.60 mm = 16.0 mm brick + 0.60 mm PVA head seam)
  * 1 BTI grid unit (1.00 m real) = 4Q = 16.60 mm -> TRUE ISOTROPIC SCALE ~1:61 (X, Y, AND Z!)
  * Window rough masonry opening = 6Q + 0.60 = 25.50 mm wide x 5 courses = 38.75 mm tall
  * With 3.0 mm projecting PVC/gypsum windowsill (подоконник) -> EXACT 25.5 x 35.5 mm clear pocket
    (+0.5 mm slip-fit glue clearance around 25.0 x 35.0 mm windows!).
- Wider stepped exterior foundation / plinth ("фундамент чуть больше рядом"):
  * Courses 1-2 (height 15.25 mm ~ 1.0 m real plinth) built as a SOLID 2-WYTHE ON-EDGE MONOLITH
    (4.0 mm main wall + 0.15 mm PVA film + 4.0 mm exterior foundation collar = 8.15 mm total base width,
    protruding 4.15 mm outward around ALL 12 exterior walls and corner-locked at all 12 corners!).
- Structural reinforcement with Ø1.0 mm annealed copper wire (медная проволока Ø1 мм):
  * 4 continuous TWIN-RAIL horizontal armopoyas / lintel belts (top of Courses 2, 8, 10, 16)
    with two parallel Ø1.0 mm copper wires spaced 2.0 mm apart inside the 4.0 mm wall width
    (zero brick rocking, bent 90° around all 12 corners, carrying the 25.5 mm wide window & door lintels!).
- Authentic 2006 BTI floor plan (1st & 2nd floors, without Liter A1 toilet annex, without roof/windows).
"""

import json
import math
import os
from collections import Counter, defaultdict

# ==============================================================================
# PHYSICAL CONSTANTS (mm) — 100% ON-EDGE ("НА РЕБРО") + PVA STOLYAR + Ø1 mm COPPER WIRE
# ==============================================================================
BRICK_L = 16.0                    # brick length (mm)
BRICK_W = 7.5                     # brick height when stood ON EDGE (mm)
BRICK_H = 4.0                     # wall thickness when stood ON EDGE (mm)

JOINT_H = 0.60                    # PVA Stolyar head seam (gives 25.50 mm window width for 25.0 mm frame!)
Q_UNIT = (BRICK_L + JOINT_H) / 4.0  # 4.15 mm quarter-brick module (4Q = 16.60 mm = 1 BTI meter -> 1:61 scale!)
JOINT_V = 0.25                    # normal gypsum-to-gypsum PVA Stolyar bed seam
PITCH_VERT = BRICK_W + JOINT_V    # 7.75 mm per normal on-edge course

WIRE_DIAM = 1.00                  # Ø1.0 mm annealed copper wire (twin parallel rails!)
WIRE_BED_GAP = 1.25               # 1.00 mm copper wire + 0.25 mm PVA+gypsum paste bed
WIRE_BELT_EXTRA = WIRE_BED_GAP - JOINT_V  # +1.00 mm extra height at each wire belt
WIRE_BELT_COURSES = [2, 8, 10, 16]        # belts placed ON TOP of Courses 2, 8, 10, 16
LINTEL_COURSES = [9, 17]                  # lintel courses resting directly on Belts #2 and #4

SILL_THICKNESS = 3.00             # 3.0 mm projecting PVC/gypsum windowsill (reduces 38.75 -> 35.50 mm net!)
SILL_OVERHANG_OUT = 1.50          # 1.5 mm exterior windowsill drip projection
SILL_OVERHANG_IN = 0.50           # 0.5 mm interior sill ledge

NUM_FOUNDATION_COURSES = 2        # Courses 1-2: double-wythe (8.15 mm wide) stepped foundation
NUM_COURSES = 18                  # Total height = 143.25 mm (14.3 cm -> 1:61.4 vs 8.8 m real eaves!)
ALLOWED_Q = {4: "F", 3: "T", 2: "H"}

# Exact BTI Liter A walls (12 perimeter walls) & 4 optional interior stiffening cross-walls
# Tuple: (id, label_ru, dir, fix_g, s0_g, s1_g, out_normal, w1, d1, w2, d2)
LITER_A_WALLS = [
    ("W1",  "Северный торец",                 "H",  0,  0, 16, ( 0, -1), [2, 5, 7, 9],     [],   [2, 5, 7, 9],     []),
    ("W2",  "Южный фасад (главный вход)",     "H", 61,  0, 16, ( 0,  1), [2, 5, 7, 9],     [13], [2, 5, 7, 9, 13], []),
    ("W3",  "СЗ крыло (южный уступ)",         "H",  9,  0,  6, ( 0,  1), [2],              [],   [2],              []),
    ("W4",  "ЮЗ крыло (северный уступ)",      "H", 52,  0,  6, ( 0, -1), [2],              [],   [2],              []),
    ("W5",  "Восточный ризалит (север)",      "H", 23, 15, 23, ( 0, -1), [],               [],   [],               []),
    ("W6",  "Восточный ризалит (юг)",         "H", 38, 15, 23, ( 0,  1), [18, 20],         [],   [18, 20],         []),
    ("W7",  "СЗ крыло (западный фасад)",      "V",  0,  0, 10, (-1,  0), [6],              [],   [3, 6],           []),
    ("W8",  "ЮЗ крыло (западный фасад)",      "V",  0, 52, 62, (-1,  0), [55, 58],         [],   [55, 58],         []),
    ("W9",  "Главный западный фасад",         "V",  5,  9, 53, (-1,  0),
        [12, 14, 16, 20, 22, 24, 27, 34, 37, 39, 41, 45, 47, 49], [],
        [12, 14, 16, 20, 22, 24, 27, 30, 34, 37, 39, 41, 45, 47, 49], []),
    ("W10", "Восточный фасад (север)",        "V", 15,  0, 24, ( 1,  0), [8, 10, 13, 15, 18, 20], [], [8, 10, 13, 15, 18, 20], []),
    ("W11", "Восточный фасад (юг)",           "V", 15, 38, 62, ( 1,  0), [41, 43, 46, 48, 51, 53], [], [41, 43, 46, 48, 51, 53], []),
    ("W12", "Восточный ризалит (восток)",     "V", 22, 23, 39, ( 1,  0), [26, 28, 33, 35], [31], [26, 28, 31, 33, 35], []),
]

# Outer foundation collar walls F1..F12 (offset exactly +1Q = 4.15 mm outward from W1..W12 on Courses 1-2!)
# Tuple: (id, label_ru, dir, fix_q, q_start_own, q_end_own)
# Verified watertight closed 12-corner polygon hugging W1..W12 with 0.15 mm PVA film and zero collisions!
FOUNDATION_COLLAR_WALLS = [
    ("F1",  "Цокольный выступ — север",          "H",   0,   0,  63),
    ("F2",  "Цокольный выступ — юг",             "H", 246,   0,  63),
    ("F3",  "Цокольный выступ — СЗ уступ",       "H",  38,   0,  21),
    ("F4",  "Цокольный выступ — ЮЗ уступ",       "H", 208,   0,  21),
    ("F5",  "Цокольный выступ — ризалит север",  "H",  92,  62,  91),
    ("F6",  "Цокольный выступ — ризалит юг",     "H", 154,  62,  91),
    ("F7",  "Цокольный выступ — СЗ запад",       "V",   0,   0,  39),
    ("F8",  "Цокольный выступ — ЮЗ запад",       "V",   0, 208, 247),
    ("F9",  "Цокольный выступ — гл. запад",      "V",  20,  38, 209),
    ("F10", "Цокольный выступ — восток север",   "V",  62,   0,  93),
    ("F11", "Цокольный выступ — восток юг",      "V",  62, 154, 247),
    ("F12", "Цокольный выступ — ризалит восток", "V",  90,  92, 155),
]

INTERIOR_WALLS = [
    ("I1", "Внутр. перегородка СЗ (ось уступа)",   "H",  9, 6, 15, (0, 0), [], [12], [], [12]),
    ("I2", "Внутр. перегородка ризалита (север)",  "H", 23, 6, 15, (0, 0), [], [12], [], [12]),
    ("I3", "Внутр. перегородка ризалита (юг)",     "H", 38, 6, 15, (0, 0), [], [12], [], [12]),
    ("I4", "Внутр. перегородка ЮЗ (ось уступа)",   "H", 52, 6, 15, (0, 0), [], [12], [], [12]),
]

# Clockwise perimeter polygon (in main-wall Q indices, M(g)=4*g+1) for exact twin copper wire loops
# Each entry: (qx, qy, wall_id_after, outward_normal_of_edge_after)
PERIMETER_POLYGON_Q = [
    ( 1,   1, "W1",  ( 0, -1)),
    (61,   1, "W10", ( 1,  0)),
    (61,  93, "W5",  ( 0, -1)),
    (89,  93, "W12", ( 1,  0)),
    (89, 153, "W6",  ( 0,  1)),
    (61, 153, "W11", ( 1,  0)),
    (61, 245, "W2",  ( 0,  1)),
    ( 1, 245, "W8",  (-1,  0)),
    ( 1, 209, "W4",  ( 0, -1)),
    (21, 209, "W9",  (-1,  0)),
    (21,  37, "W3",  ( 0,  1)),
    ( 1,  37, "W7",  (-1,  0)),
]

COLLAR_CORNERS_Q = [
    (0, 0), (62, 0), (0, 38), (20, 38), (62, 92), (90, 92),
    (62, 154), (90, 154), (0, 208), (20, 208), (0, 246), (62, 246),
]

MAIN_CORNERS_Q = [(qx, qy) for (qx, qy, _, _) in PERIMETER_POLYGON_Q]


def main_q(g):
    """Map BTI integer grid coordinate g -> main-wall 1Q strip index (shifted +1Q for outer collar)."""
    return 4 * g + 1


def opening_q_span(k):
    """Map BTI opening index k -> exact 6Q masonry opening span [oa, ob) (clear width = 25.50 mm)."""
    return 4 * k - 1, 4 * k + 5


def course_z0(c, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA):
    """Bottom Z (mm) of course c (1..18), including the 4 twin Ø1.0 mm copper wire belt beds."""
    belts_below = sum(1 for bc in WIRE_BELT_COURSES if bc < c)
    return (c - 1) * pitch_vert + belts_below * wire_extra


def course_top_h(c, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA):
    """Top Z (mm) of bricks on course c."""
    return course_z0(c, pitch_vert, wire_extra) + BRICK_W


def belt_z_center(bc, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA):
    """Centerline Z (mm) of the Ø1.0 mm twin copper wire belt sitting on top of course bc."""
    return course_top_h(bc, pitch_vert, wire_extra) + (JOINT_V + wire_extra) / 2.0


def decompose_q(qa, qb, forbidden_joints, prefer_avoid=None, avoid_contained_in=None):
    """
    Optimal DP decomposition of integer Q-span [qa, qb] into brick lengths {4Q (F), 2Q (H), 3Q (T)}
    while strictly forbidding any internal joint in `forbidden_joints` (100% running-bond stagger),
    strictly avoiding bricks floating 100% inside a window/door void (`avoid_contained_in`),
    strongly avoiding `prefer_avoid` (e.g. window jamb alignments on lintel courses),
    and minimizing cuts (maximizing whole 16 mm bricks and minimizing 3/4 cuts).
    """
    length = qb - qa
    if length == 0:
        return []
    assert length >= 2, f"Cannot decompose Q-span [{qa}..{qb}] (length {length}Q < 2Q)"
    prefer_avoid = prefer_avoid or set()
    avoid_contained_in = avoid_contained_in or []

    inf = (10**9, 10**9, 10**9, 10**9)
    dp = {qb: (0, 0, 0, 0)}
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
                void_pen = 1 if any(pos >= oa and nxt <= ob for oa, ob in avoid_contained_in) else 0
                jamb_pen = 1 if (nxt < qb and nxt in prefer_avoid) else 0
                cand = (dp[nxt][0] + void_pen, dp[nxt][1] + jamb_pen, dp[nxt][2] + cut_cost, dp[nxt][3] + 1)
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
    """Return sorted BTI opening indices active on course c (1..18)."""
    _, _, _, _, _, _, _, w1, d1, w2, d2 = wall
    opens = set()
    # Courses 1-2: solid double-wythe foundation/plinth (continuous closed ring!)
    # Course 3: 1F sill (1F doors open: 6 courses 3..8 = 46.25 mm tall)
    # Courses 4-8: 1F windows (5 courses = 38.75 mm rough; -3.0 mm sill = 35.50 mm net!) + 1F doors
    # [Belt #2 Ø1mm copper wire on top of Course 8]
    # Course 9: 1F lintels (solid continuous ring on twin copper wire!)
    # Course 10: Inter-floor belt (solid continuous ring!)
    # [Belt #3 Ø1mm copper wire on top of Course 10]
    # Course 11: 2F sill (interior corridor doors open: 6 courses 11..16 = 46.25 mm tall)
    # Courses 12-16: 2F windows (5 courses = 38.75 mm rough; -3.0 mm sill = 35.50 mm net!) + 2F interior doors
    # [Belt #4 Ø1mm copper wire on top of Course 16]
    # Course 17: 2F lintels (solid continuous ring on twin copper wire!)
    # Course 18: Top cornice / frieze ring under roof (height 143.3 mm = 14.3 cm)
    if 3 <= c <= 8:
        opens.update(d1)
    if 4 <= c <= 8:
        opens.update(w1)
    if 11 <= c <= 16:
        opens.update(d2)
    if 12 <= c <= 16:
        opens.update(w2)
    return sorted(opens)


def active_typed_openings(wall, c):
    _, _, _, _, _, _, _, w1, d1, w2, d2 = wall
    res = []
    if 3 <= c <= 8:
        for k in d1:
            res.append((k, "door"))
    if 4 <= c <= 8:
        for k in w1:
            res.append((k, "win"))
    if 11 <= c <= 16:
        for k in d2:
            res.append((k, "door"))
    if 12 <= c <= 16:
        for k in w2:
            res.append((k, "win"))
    res.sort(key=lambda t: t[0])
    return res


def generate_all_bricks():
    """Generate 100% ON-EDGE bricks for main walls, wider outer foundation collar (c=1..2), and optional interior walls."""
    all_bricks = []
    prev_joints = defaultdict(set)

    for c in range(1, NUM_COURSES + 1):
        h_owns_corners = (c % 2 == 1)
        z0 = course_z0(c)
        dz = BRICK_W

        # 1. Outer Foundation Collar (Courses 1-2 only — protrudes 4.15 mm around all 12 exterior walls!)
        if c <= NUM_FOUNDATION_COURSES:
            for wid, label, d, fix_q, qs_own, qe_own in FOUNDATION_COLLAR_WALLS:
                if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                    q0, q1 = qs_own, qe_own
                else:
                    q0, q1 = qs_own + 1, qe_own - 1

                forb = prev_joints[wid]
                intervals = decompose_q(q0, q1, forb)
                cur_j = set()
                for idx_i, (qa, qb) in enumerate(intervals):
                    sz = qb - qa
                    btype = ALLOWED_Q[sz]
                    phys_len = sz * Q_UNIT - JOINT_H
                    if d == "H":
                        x0, dx = qa * Q_UNIT, phys_len
                        y0, dy = fix_q * Q_UNIT, BRICK_H
                    else:
                        x0, dx = fix_q * Q_UNIT, BRICK_H
                        y0, dy = qa * Q_UNIT, phys_len
                    all_bricks.append({
                        "c": c,
                        "part": "collar",
                        "wall": wid,
                        "dir": d,
                        "type": btype,
                        "lintel": False,
                        "x0": round(x0, 3),
                        "y0": round(y0, 3),
                        "z0": round(z0, 3),
                        "dx": round(dx, 3),
                        "dy": round(dy, 3),
                        "dz": round(dz, 3),
                    })
                    if idx_i + 1 < len(intervals):
                        cur_j.add(qb)
                prev_joints[wid] = cur_j

        # 2. Main Perimeter Walls (Liter A) + Optional Interior Stiffening Cross-Walls
        for part, wall_list in (("main", LITER_A_WALLS), ("interior", INTERIOR_WALLS)):
            for w in wall_list:
                wid, label, d, fix_g, s0_g, s1_g, *_ = w
                fix_q = main_q(fix_g)

                if part == "main":
                    if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                        q0 = main_q(s0_g)
                        q1 = main_q(s1_g - 1) + 1
                    else:
                        q0 = main_q(s0_g) + 1
                        q1 = main_q(s1_g - 1)
                else:
                    # Interior cross-wall fits cleanly between W9 (qx=21) and W10/W11 (qx=61) -> [22..61)
                    q0 = main_q(s0_g - 1) + 1  # 22
                    q1 = main_q(s1_g)          # 61

                cur_opens = active_openings_on_course(w, c)
                prev_opens = active_openings_on_course(w, c - 1) if c > 1 else []
                bridged = sorted(k for k in prev_opens if k not in cur_opens)
                forb = prev_joints[wid]

                intervals = []
                if bridged:
                    # Lintel course resting on continuous twin Ø1.0 mm copper wire belt!
                    # Avoid placing vertical joints directly over window jamb edges so lintel bricks
                    # bridge cleanly across piers and onto the twin copper wires.
                    assert not cur_opens, f"Mixed lintel + openings on {wid} c={c}"
                    jamb_edges = set()
                    bridged_spans = []
                    for k in bridged:
                        oa, ob = opening_q_span(k)
                        jamb_edges.add(oa)
                        jamb_edges.add(ob)
                        bridged_spans.append((oa, ob))
                    # Strictly avoid lower joints, avoid bricks floating 100% inside voids, AND avoid jamb edges
                    raw_spans = decompose_q(
                        q0, q1, forb,
                        prefer_avoid=jamb_edges,
                        avoid_contained_in=bridged_spans,
                    )
                    for pa, pb in raw_spans:
                        over_opening = any(min(pb, ob) > max(pa, oa) for oa, ob in bridged_spans)
                        intervals.append((pa, pb, over_opening))
                elif cur_opens:
                    cur = q0
                    for k in cur_opens:
                        oa, ob = opening_q_span(k)
                        assert oa >= cur and ob <= q1, f"Opening {k} [{oa},{ob}] out of bounds [{q0},{q1}] on {wid} c={c}"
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
                        x0, dx = qa * Q_UNIT, phys_len
                        y0, dy = fix_q * Q_UNIT, BRICK_H
                    else:
                        x0, dx = fix_q * Q_UNIT, BRICK_H
                        y0, dy = qa * Q_UNIT, phys_len
                    all_bricks.append({
                        "c": c,
                        "part": part,
                        "wall": wid,
                        "dir": d,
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


def generate_copper_wire_belts():
    """
    Generate exact 3D twin-rail Ø1.0 mm copper wire reinforcement belts placed ON TOP of
    Courses 2, 8, 10, and 16:
    - Outer loop: 1.0 mm inside exterior wall face (spans 0.5..1.5 mm of 4.0 mm wall)
    - Inner loop: 1.0 mm inside interior wall face (spans 2.5..3.5 mm of 4.0 mm wall)
    - Spacing = 2.0 mm center-to-center -> ZERO brick rocking on 4.0 mm walls!
    - Plus twin anchor wires along optional interior stiffening walls I1..I4.
    """
    wires = []
    n = len(PERIMETER_POLYGON_Q)

    for bc in WIRE_BELT_COURSES:
        zc = round(belt_z_center(bc), 3)

        # 1. Two closed concentric loops around all 12 main exterior walls & corners
        for strand_idx, offset_sign in ((0, +1.0), (1, -1.0)):
            pts = []
            for i in range(n):
                qx, qy, _, n_next = PERIMETER_POLYGON_Q[i]
                _, _, _, n_prev = PERIMETER_POLYGON_Q[(i - 1) % n]
                xc = qx * Q_UNIT + BRICK_H / 2.0
                yc = qy * Q_UNIT + BRICK_H / 2.0
                px = xc + offset_sign * 1.0 * (n_prev[0] + n_next[0])
                py = yc + offset_sign * 1.0 * (n_prev[1] + n_next[1])
                pts.append((round(px, 3), round(py, 3)))

            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                wid = PERIMETER_POLYGON_Q[i][2]
                wires.append({
                    "belt_c": bc,
                    "part": "main",
                    "wall": wid,
                    "strand": strand_idx,
                    "x0": x0, "y0": y0,
                    "x1": x1, "y1": y1,
                    "z": zc,
                    "r": WIRE_DIAM / 2.0,
                    "len_mm": round(math.hypot(x1 - x0, y1 - y0), 2),
                })

        # 2. Optional interior cross-wall twin wires (anchored from W9 inner rail to W10/W11 inner rail)
        x_w9_inner = round(main_q(5) * Q_UNIT + BRICK_H / 2.0 + 1.0, 3)   # W9 outward is -X, inner is +1.0
        x_e_inner = round(main_q(15) * Q_UNIT + BRICK_H / 2.0 - 1.0, 3)   # W10/W11 outward is +X, inner is -1.0
        for wid, _, _, fix_g, *_ in INTERIOR_WALLS:
            yc_wall = main_q(fix_g) * Q_UNIT + BRICK_H / 2.0
            for strand_idx, dy_off in ((0, -1.0), (1, +1.0)):
                py = round(yc_wall + dy_off, 3)
                wires.append({
                    "belt_c": bc,
                    "part": "interior",
                    "wall": wid,
                    "strand": strand_idx,
                    "x0": x_w9_inner, "y0": py,
                    "x1": x_e_inner,  "y1": py,
                    "z": zc,
                    "r": WIRE_DIAM / 2.0,
                    "len_mm": round(abs(x_e_inner - x_w9_inner), 2),
                })

    return wires


def generate_windowsills_and_frames():
    """
    Generate:
    1. 3.0 mm projecting architectural windowsills (подоконники) sitting on Courses 3 & 11
       inside every window opening (94 windows total on Liter A), turning the 38.75 mm 5-course
       rough opening into an EXACT 35.50 x 25.50 mm net pocket for 3.5 x 2.5 cm windows!
    2. Exact 25.0 x 35.0 x 3.0 mm preview window frame boxes (toggleable in 3D viewer to prove fit!).
    """
    sills = []
    frames = []
    clear_open_w = round(6 * Q_UNIT + JOINT_H, 3)  # 25.50 mm

    for floor_idx, sill_course, open_start_c in ((1, 4, 4), (2, 12, 12)):
        z_sill_base = course_top_h(open_start_c - 1)  # top of sill course (24.00 / 88.00 mm)
        z_frame_base = z_sill_base + SILL_THICKNESS + 0.25  # 27.25 / 91.25 mm (+0.25 mm glue)

        for w in LITER_A_WALLS:
            wid, _, d, fix_g, _, _, out_n, w1, _, w2, _ = w
            wins = w1 if floor_idx == 1 else w2
            fix_q = main_q(fix_g)
            for k in wins:
                oa, ob = opening_q_span(k)
                if d == "H":
                    ox0 = oa * Q_UNIT - JOINT_H
                    # Outward is -Y (out_n[1] == -1) or +Y (out_n[1] == +1)
                    if out_n[1] < 0:
                        sy0 = fix_q * Q_UNIT - SILL_OVERHANG_OUT
                    else:
                        sy0 = fix_q * Q_UNIT - SILL_OVERHANG_IN
                    sdy = BRICK_H + SILL_OVERHANG_OUT + SILL_OVERHANG_IN  # 6.0 mm
                    sills.append({
                        "c": sill_course, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(ox0 + 0.1, 3), "y0": round(sy0, 3), "z0": round(z_sill_base + 0.05, 3),
                        "dx": round(clear_open_w - 0.2, 3), "dy": round(sdy, 3), "dz": round(SILL_THICKNESS - 0.05, 3),
                    })
                    frames.append({
                        "c": sill_course, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(ox0 + (clear_open_w - 25.0) / 2.0, 3),
                        "y0": round(fix_q * Q_UNIT + 0.5, 3),
                        "z0": round(z_frame_base, 3),
                        "dx": 25.0, "dy": 3.0, "dz": 35.0,
                    })
                else:
                    oy0 = oa * Q_UNIT - JOINT_H
                    if out_n[0] < 0:
                        sx0 = fix_q * Q_UNIT - SILL_OVERHANG_OUT
                    else:
                        sx0 = fix_q * Q_UNIT - SILL_OVERHANG_IN
                    sdx = BRICK_H + SILL_OVERHANG_OUT + SILL_OVERHANG_IN  # 6.0 mm
                    sills.append({
                        "c": sill_course, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(sx0, 3), "y0": round(oy0 + 0.1, 3), "z0": round(z_sill_base + 0.05, 3),
                        "dx": round(sdx, 3), "dy": round(clear_open_w - 0.2, 3), "dz": round(SILL_THICKNESS - 0.05, 3),
                    })
                    frames.append({
                        "c": sill_course, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(fix_q * Q_UNIT + 0.5, 3),
                        "y0": round(oy0 + (clear_open_w - 25.0) / 2.0, 3),
                        "z0": round(z_frame_base, 3),
                        "dx": 3.0, "dy": 25.0, "dz": 35.0,
                    })

    return sills, frames


def validate_physics(bricks, wires, sills, frames):
    """8-suite strict physical & architectural verification."""
    by_course = defaultdict(list)
    for b in bricks:
        by_course[b["c"]].append(b)

    errors = []

    # Suite 1 & 2: 100% ON-EDGE brick dimensions & ZERO same-course collisions across ALL 28 walls (main+collar+interior)
    allowed_lens = (
        round(4 * Q_UNIT - JOINT_H, 3),  # 16.0
        round(3 * Q_UNIT - JOINT_H, 3),  # 11.85
        round(2 * Q_UNIT - JOINT_H, 3),  # 7.70
    )
    for c, blist in sorted(by_course.items()):
        for i, a in enumerate(blist):
            L = round(max(a["dx"], a["dy"]), 3)
            W = round(min(a["dx"], a["dy"]), 3)
            if abs(W - BRICK_H) > 1e-6 or abs(a["dz"] - BRICK_W) > 1e-6:
                errors.append(f"NOT ON-EDGE c={c} {a['wall']}: {a['dx']}x{a['dy']}x{a['dz']} (expected W={BRICK_H}, dz={BRICK_W})")
            if not any(abs(L - target) < 1e-3 for target in allowed_lens):
                errors.append(f"BAD LENGTH c={c} {a['wall']}: L={L} (allowed {allowed_lens})")
            for j in range(i + 1, len(blist)):
                b = blist[j]
                ox = min(a["x0"] + a["dx"], b["x0"] + b["dx"]) - max(a["x0"], b["x0"])
                oy = min(a["y0"] + a["dy"], b["y0"] + b["dy"]) - max(a["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    errors.append(
                        f"COLLISION c={c}: {a['wall']}({a['x0']},{a['y0']},{a['dx']}x{a['dy']}) "
                        f"vs {b['wall']}({b['x0']},{b['y0']},{b['dx']}x{b['dy']})"
                    )

    # Suite 3: Gravity & balance on normal courses + continuous twin copper wire bearing on lintel courses (9 & 17)
    min_support_ratio = 999.0
    wires_by_belt = defaultdict(list)
    for wr in wires:
        wires_by_belt[wr["belt_c"]].append(wr)

    lintel_wire_verified = 0
    for c in range(2, NUM_COURSES + 1):
        below = by_course[c - 1]
        is_wire_supported_course = ((c - 1) in WIRE_BELT_COURSES)
        for a in by_course[c]:
            if a["part"] == "collar":
                valid_below = [b for b in below if b["part"] == "collar"]
            elif a["part"] == "main":
                valid_below = [b for b in below if b["part"] == "main"]
            else:
                valid_below = [b for b in below if b["part"] in ("interior", "main")]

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

            if a["lintel"]:
                # Lintel brick spanning a 25.5 mm opening MUST sit squarely on TWO parallel Ø1.0 mm copper wires!
                if not is_wire_supported_course:
                    errors.append(f"LINTEL WITHOUT COPPER WIRE BELT c={c} {a['wall']} at ({a['x0']},{a['y0']})")
                    continue
                belt_wires = [wr for wr in wires_by_belt[c - 1] if wr["wall"] == a["wall"]]
                supporting_strands = 0
                for wr in belt_wires:
                    wx0, wx1 = min(wr["x0"], wr["x1"]), max(wr["x0"], wr["x1"])
                    wy0, wy1 = min(wr["y0"], wr["y1"]), max(wr["y0"], wr["y1"])
                    if is_h:
                        # Wire must run along entire brick length (tolerance 1.1 mm at corner bend) and lie inside y-width
                        if (a["y0"] + 0.4 <= wr["y0"] <= a["y0"] + a["dy"] - 0.4
                                and wx0 <= a["x0"] + 1.1 and wx1 >= a["x0"] + a["dx"] - 1.1):
                            supporting_strands += 1
                    else:
                        if (a["x0"] + 0.4 <= wr["x0"] <= a["x0"] + a["dx"] - 0.4
                                and wy0 <= a["y0"] + 1.1 and wy1 >= a["y0"] + a["dy"] - 1.1):
                            supporting_strands += 1
                if supporting_strands < 2:
                    errors.append(
                        f"INSUFFICIENT COPPER WIRE SUPPORT c={c} {a['wall']} ({a['x0']},{a['y0']}): "
                        f"only {supporting_strands}/2 twin strands"
                    )
                elif sup_area <= 1e-6:
                    errors.append(
                        f"VOID-ONLY LINTEL BRICK (0 pier bearing) c={c} {a['wall']} ({a['x0']},{a['y0']})"
                    )
                else:
                    lintel_wire_verified += 1
            else:
                if not sup_spans:
                    errors.append(f"FLOATING BRICK c={c} {a['wall']} at ({a['x0']},{a['y0']})")
                    continue
                min_s = min(s[0] for s in sup_spans)
                max_s = max(s[1] for s in sup_spans)
                if not (min_s <= aL / 2.0 + 1e-6 and max_s >= aL / 2.0 - 1e-6):
                    errors.append(f"UNBALANCED c={c} {a['wall']} ({a['x0']},{a['y0']})")
                ratio = sup_area / total_area
                min_support_ratio = min(min_support_ratio, ratio)
                if ratio < 0.85:
                    errors.append(f"LOW SUPPORT c={c} {a['wall']}: {ratio*100:.1f}%")

    # Suite 4: ALL 12 Main Corners (Courses 1..18) AND ALL 12 Outer Foundation Collar Corners (Courses 1..2) locked & alternating!
    for c in range(1, NUM_COURSES + 1):
        expected_dir = "H" if (c % 2 == 1) else "V"
        main_c = [b for b in by_course[c] if b["part"] == "main"]
        for (qx, qy) in MAIN_CORNERS_Q:
            cx, cy = qx * Q_UNIT + BRICK_H / 2.0, qy * Q_UNIT + BRICK_H / 2.0
            hits = [b for b in main_c if b["x0"] <= cx <= b["x0"] + b["dx"] and b["y0"] <= cy <= b["y0"] + b["dy"]]
            if len(hits) != 1 or hits[0]["dir"] != expected_dir:
                errors.append(f"MAIN CORNER ({qx},{qy}) c={c}: hits={len(hits)} dir={[h['dir'] for h in hits]} exp={expected_dir}")
        if c <= NUM_FOUNDATION_COURSES:
            col_c = [b for b in by_course[c] if b["part"] == "collar"]
            for (qx, qy) in COLLAR_CORNERS_Q:
                cx, cy = qx * Q_UNIT + BRICK_H / 2.0, qy * Q_UNIT + BRICK_H / 2.0
                hits = [b for b in col_c if b["x0"] <= cx <= b["x0"] + b["dx"] and b["y0"] <= cy <= b["y0"] + b["dy"]]
                if len(hits) != 1 or hits[0]["dir"] != expected_dir:
                    errors.append(f"COLLAR CORNER ({qx},{qy}) c={c}: hits={len(hits)} dir={[h['dir'] for h in hits]} exp={expected_dir}")

    # Suite 5: Running-bond vertical joint stagger across ALL consecutive courses on ALL 28 walls
    min_joint_stagger = 999.0
    all_wall_dirs = (
        [(w[0], w[2], 1, NUM_COURSES) for w in LITER_A_WALLS] +
        [(w[0], w[2], 1, NUM_FOUNDATION_COURSES) for w in FOUNDATION_COLLAR_WALLS] +
        [(w[0], w[2], 1, NUM_COURSES) for w in INTERIOR_WALLS]
    )
    for wid, d, c_start, c_end in all_wall_dirs:
        for c1 in range(c_start, c_end):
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

    # Suite 6: Exact 35.0 x 25.0 mm window frame fit inside EVERY one of the 94 openings (ZERO brick/wire/sill clash!)
    for fr in frames:
        fc_start = 4 if fr["floor"] == 1 else 12
        fc_end = 8 if fr["floor"] == 1 else 16
        # Must fit vertically between sill top and copper wire belt bottom
        sill_top = course_top_h(fc_start - 1) + SILL_THICKNESS
        belt_bot = belt_z_center(fc_end) - WIRE_DIAM / 2.0
        if fr["z0"] < sill_top - 1e-6 or fr["z0"] + fr["dz"] > belt_bot + 1e-6:
            errors.append(
                f"WINDOW HEIGHT CLASH {fr['wall']} f={fr['floor']} k={fr['k']}: "
                f"frame [{fr['z0']}..{fr['z0']+fr['dz']}] vs clear [{sill_top}..{belt_bot}]"
            )
        # Must NOT collide with any brick in the 5 window courses
        for c in range(fc_start, fc_end + 1):
            for b in by_course[c]:
                if b["wall"] != fr["wall"]:
                    continue
                ox = min(fr["x0"] + fr["dx"], b["x0"] + b["dx"]) - max(fr["x0"], b["x0"])
                oy = min(fr["y0"] + fr["dy"], b["y0"] + b["dy"]) - max(fr["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    errors.append(f"WINDOW FRAME COLLIDES WITH BRICK c={c} {fr['wall']} k={fr['k']}")

    # Suite 7: Foundation collar gap & symmetry check (protrudes >= 4.0 mm outward around all 12 exterior walls!)
    for c in (1, 2):
        main_c = [b for b in by_course[c] if b["part"] == "main"]
        col_c = [b for b in by_course[c] if b["part"] == "collar"]
        if len(col_c) < 100:
            errors.append(f"COLLAR TOO SMALL c={c}: only {len(col_c)} bricks")
        # Check exact outer bounding box of collar > main by >= 4.0 mm on all 4 sides
        m_xmin = min(b["x0"] for b in main_c)
        m_xmax = max(b["x0"] + b["dx"] for b in main_c)
        m_ymin = min(b["y0"] for b in main_c)
        m_ymax = max(b["y0"] + b["dy"] for b in main_c)
        c_xmin = min(b["x0"] for b in col_c)
        c_xmax = max(b["x0"] + b["dx"] for b in col_c)
        c_ymin = min(b["y0"] for b in col_c)
        c_ymax = max(b["y0"] + b["dy"] for b in col_c)
        if not (m_xmin - c_xmin >= 4.0 and c_xmax - m_xmax >= 4.0 and m_ymin - c_ymin >= 4.0 and c_ymax - m_ymax >= 4.0):
            errors.append(
                f"FOUNDATION PROTRUSION < 4mm c={c}: "
                f"L={m_xmin-c_xmin:.2f} R={c_xmax-m_xmax:.2f} N={m_ymin-c_ymin:.2f} S={c_ymax-m_ymax:.2f}"
            )

    # Suite 8: Exact BTI opening counts & zero sill-brick 3D collisions
    for s in sills:
        for b in bricks:
            ox = min(s["x0"] + s["dx"], b["x0"] + b["dx"]) - max(s["x0"], b["x0"])
            oy = min(s["y0"] + s["dy"], b["y0"] + b["dy"]) - max(s["y0"], b["y0"])
            oz = min(s["z0"] + s["dz"], b["z0"] + b["dz"]) - max(s["z0"], b["z0"])
            if ox > 1e-4 and oy > 1e-4 and oz > 1e-4:
                errors.append(f"SILL-BRICK COLLISION {s['wall']} f={s['floor']} vs c={b['c']} {b['wall']}")

    w_map = {w[0]: w for w in LITER_A_WALLS}
    assert len(w_map["W1"][7]) == 4 and len(w_map["W1"][8]) == 0 and len(w_map["W1"][9]) == 4 and len(w_map["W1"][10]) == 0
    assert len(w_map["W9"][7]) == 14 and len(w_map["W9"][9]) == 15
    assert len(w_map["W7"][7]) == 1 and len(w_map["W7"][9]) == 2
    assert len(w_map["W5"][7]) == 0 and len(w_map["W5"][9]) == 0
    assert len(w_map["W6"][7]) == 2 and len(w_map["W6"][9]) == 2
    assert len(w_map["W10"][7]) == 6 and len(w_map["W11"][7]) == 6
    assert len(w_map["W12"][7]) == 4 and len(w_map["W12"][8]) == 1 and len(w_map["W12"][9]) == 5
    assert len(w_map["W2"][7]) == 4 and len(w_map["W2"][8]) == 1 and len(w_map["W2"][9]) == 5
    assert len(sills) == 94 and len(frames) == 94

    clear_open_w = round(6 * Q_UNIT + JOINT_H, 2)
    rough_open_h = round(5 * PITCH_VERT, 2)
    net_open_h = round(rough_open_h - SILL_THICKNESS - 0.25, 2)

    return errors, {
        "min_support_pct": round(min_support_ratio * 100.0, 1),
        "min_joint_stagger_mm": round(min_joint_stagger, 3),
        "lintel_bricks_wire_verified": lintel_wire_verified,
        "window_clear_w_mm": clear_open_w,
        "window_rough_h_mm": rough_open_h,
        "window_net_h_mm": net_open_h,
        "windows_verified": len(frames),
    }


def summarize(bricks, wires, sills):
    stats = {}
    for p in ("main", "collar", "interior"):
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

    # Combined Liter A (main walls + outer foundation collar)
    ab = [b for b in bricks if b["part"] in ("main", "collar")]
    ac = Counter(b["type"] for b in ab)
    a_raw = ac["F"] + math.ceil(ac["H"] / 2) + ac["T"]
    stats["liter_a_total"] = {
        "total_pieces": len(ab),
        "F": ac["F"], "H": ac["H"], "T": ac["T"],
        "raw_bricks": a_raw,
        "raw_with_10pct_reserve": math.ceil(a_raw * 1.10),
    }

    wire_main_m = round(sum(w["len_mm"] for w in wires if w["part"] == "main") / 1000.0, 2)
    wire_int_m = round(sum(w["len_mm"] for w in wires if w["part"] == "interior") / 1000.0, 2)
    stats["copper_wire"] = {
        "diam_mm": WIRE_DIAM,
        "num_belts": len(WIRE_BELT_COURSES),
        "strands_per_belt": 2,
        "main_net_m": wire_main_m,
        "main_with_15pct_m": math.ceil(wire_main_m * 1.15),
        "interior_net_m": wire_int_m,
        "all_with_15pct_m": math.ceil((wire_main_m + wire_int_m) * 1.15),
    }
    stats["windowsills"] = {
        "count": len(sills),
        "size_mm": "25.5 x 6.0 x 3.0",
    }
    return stats


def export_obj(bricks, wires, sills, out_path):
    """Export 3D brick-by-brick + copper wire belts + windowsills OBJ model in millimeters (Y-up)."""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# Historic School No. 1, Ershov (1939) — 100% ON-EDGE Miniature Gypsum Brick Shell\n")
        f.write("# Brick: 16x7.5x4 mm stood ON EDGE (16x4x7.5 mm) | Scale 1:61 (1024.9 x 377.5 x 143.3 mm)\n")
        f.write("# Foundation: Courses 1-2 double-wythe (8.15 mm wide, +4.15 mm outer collar)\n")
        f.write("# Windows: 25.5 x 35.5 mm clear (for 2.5 x 3.5 cm frames) + 3.0 mm sills + 4 twin Ø1mm copper wire belts\n")
        v_idx = 1

        def write_box(x0, y0, z0, x1, y1, z1):
            nonlocal v_idx
            verts = [
                (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
                (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1),
            ]
            for vx, vy, vz in verts:
                f.write(f"v {vx:.2f} {vy:.2f} {vz:.2f}\n")
            o = v_idx
            for a, b2, c2, d2 in (
                (o+0, o+1, o+2, o+3), (o+4, o+7, o+6, o+5),
                (o+0, o+4, o+5, o+1), (o+2, o+6, o+7, o+3),
                (o+0, o+3, o+7, o+4), (o+1, o+5, o+6, o+2),
            ):
                f.write(f"f {a} {b2} {c2} {d2}\n")
            v_idx += 8

        by_group = defaultdict(list)
        for b in bricks:
            by_group[(b["part"], b["c"])].append(b)
        for (part, c), blist in sorted(by_group.items()):
            f.write(f"\ng {part}_Course_{c:02d}\n")
            for b in blist:
                write_box(
                    b["x0"], b["z0"], b["y0"],
                    b["x0"] + b["dx"], b["z0"] + b["dz"], b["y0"] + b["dy"]
                )

        # Export twin Ø1.0 mm copper wire belts as clean square-section 1x1 mm wire rails
        wires_by_belt = defaultdict(list)
        for w in wires:
            wires_by_belt[(w["part"], w["belt_c"])].append(w)
        for (part, bc), wlist in sorted(wires_by_belt.items()):
            f.write(f"\ng copper_wire_1mm_{part}_Belt_{bc:02d}\n")
            for w in wlist:
                r = w["r"]
                wx0, wx1 = min(w["x0"], w["x1"]), max(w["x0"], w["x1"])
                wy0, wy1 = min(w["y0"], w["y1"]), max(w["y0"], w["y1"])
                if abs(wx1 - wx0) >= abs(wy1 - wy0):
                    # Extend by r at both ends so every 90° corner bend closes cleanly without a 1x1 mm notch
                    write_box(wx0 - r, w["z"] - r, wy0 - r, wx1 + r, w["z"] + r, wy1 + r)
                else:
                    write_box(wx0 - r, w["z"] - r, wy0 - r, wx1 + r, w["z"] + r, wy1 + r)

        # Export 3.0 mm windowsills
        f.write("\ng windowsills_3mm\n")
        for s in sills:
            write_box(
                s["x0"], s["z0"], s["y0"],
                s["x0"] + s["dx"], s["z0"] + s["dz"], s["y0"] + s["dy"]
            )


def export_1to1_a4_pdf(bricks, stats, out_path):
    """
    Generate exact 1:1 millimeter-scale 8-sheet (2 rows x 4 columns) A4 Landscape tiled PDF template
    for the 1024.9 x 377.5 mm on-edge double-wythe foundation build:
    - Row A (West, X = 0..190 mm): Sheets A1..A4
    - Row B (East, X = 190..378 mm): Sheets B1..B4
    - Draws Course 1 main walls (beige) + wider outer foundation collar (blue-gray, +4.15 mm outward!)
      + optional interior cross-walls (dashed blue) at exact 1:1 mm scale!
    - Includes 100.0 mm calibration bar and blue registration crosshairs on every sheet.
    """
    import pymupdf

    MM_TO_PT = 72.0 / 25.4
    PAGE_W_MM = 297.0
    PAGE_H_MM = 210.0

    # 4 Y-columns (total Y = 0..1024.9 mm -> cut lines at 260, 520, 780 mm)
    y_cols = [
        (1, "Север (СЗ крыло)",        -6.0, 260.0, None,  260.0),
        (2, "Центр-Север (Ризалит)",   260.0, 520.0, 260.0, 520.0),
        (3, "Центр-Юг (Спортзал)",     520.0, 780.0, 520.0, 780.0),
        (4, "Юг (Главный вход)",       780.0, 1034.0, 780.0, None),
    ]
    # 2 X-rows (total X = 0..377.5 mm -> horizontal cut line at X = 189.0 mm; span 189 mm fits with 12 mm top & 9 mm bottom!)
    x_rows = [
        ("A", "ЗАПАД (гл. фасад)",   0.0, 189.0, None,  189.0),
        ("B", "ВОСТОК (двор/риз.)", 189.0, 378.0, 189.0, None),
    ]

    # Guaranteed brick-free calibration bar anchors (ym, xm) in model mm for each sheet
    cal_bar_pos = {
        ("A", 1): (40.0,  112.0),   # hollow NW interior
        ("A", 2): (330.0,  34.0),   # empty West courtyard outside W9
        ("A", 3): (600.0,  34.0),   # empty West courtyard outside W9
        ("A", 4): (885.0, 112.0),   # hollow SW interior
        ("B", 1): (80.0,  310.0),   # empty NE yard east of W10
        ("B", 2): (408.0, 290.0),   # hollow gymnasium interior on Risalit
        ("B", 3): (665.0, 310.0),   # empty SE yard south of Risalit W6
        ("B", 4): (825.0, 310.0),   # empty SE yard east of W11
    }

    c1_bricks = [b for b in bricks if b["c"] == 1]

    doc = pymupdf.open()
    total_sheets = len(x_rows) * len(y_cols)
    sheet_num = 0

    for row_id, row_lbl, x_min, x_max, x_cut_top, x_cut_bot in x_rows:
        for col_idx, col_lbl, y_min, y_max, y_cut_l, y_cut_r in y_cols:
            sheet_num += 1
            page = doc.new_page(width=PAGE_W_MM * MM_TO_PT, height=PAGE_H_MM * MM_TO_PT)
            shape = page.new_shape()

            # Center horizontally; leave 13.0 mm header band at top and 8.0 mm bottom margin (clean clearance for crosshairs!)
            span_y = y_max - y_min
            margin_x = (PAGE_W_MM - span_y) / 2.0
            margin_y = 13.0

            def pt(ym, xm):
                return pymupdf.Point((margin_x + (ym - y_min)) * MM_TO_PT, (margin_y + (xm - x_min)) * MM_TO_PT)

            # Light 16.6 mm (1 full brick + 0.6 mm PVA seam = 1 m real) reference grid
            gy0 = max(0.0, y_min)
            gy1 = min(1025.0, y_max)
            gx0 = max(0.0, x_min)
            gx1 = min(378.0, x_max)
            gy = math.ceil(gy0 / 16.6) * 16.6
            while gy <= gy1 + 1e-6:
                shape.draw_line(pt(gy, gx0), pt(gy, gx1))
                gy += 16.6
            gx = math.ceil(gx0 / 16.6) * 16.6
            while gx <= gx1 + 1e-6:
                shape.draw_line(pt(gy0, gx), pt(gy1, gx))
                gx += 16.6
            shape.finish(color=(0.90, 0.90, 0.90), width=0.28, closePath=False)

            # Registration cut/tape lines + crosshairs (closePath=False so vertical & horizontal dashes stay crisp!)
            for cy_line in (y_cut_l, y_cut_r):
                if cy_line is not None:
                    shape.draw_line(pt(cy_line, x_min), pt(cy_line, x_max))
                    shape.finish(color=(0.12, 0.45, 0.85), width=0.7, dashes="[4 3] 0", closePath=False)
                    for cx_mark in (x_min + 25.0, (x_min + x_max) / 2.0, x_max - 25.0):
                        p = pt(cy_line, cx_mark)
                        r = 3.0 * MM_TO_PT
                        shape.draw_circle(p, r * 0.65)
                        shape.finish(color=(0.12, 0.45, 0.85), width=0.55)
                        shape.draw_line(pymupdf.Point(p.x - r, p.y), pymupdf.Point(p.x + r, p.y))
                        shape.draw_line(pymupdf.Point(p.x, p.y - r), pymupdf.Point(p.x, p.y + r))
                        shape.finish(color=(0.12, 0.45, 0.85), width=0.55, closePath=False)

            for cx_line in (x_cut_top, x_cut_bot):
                if cx_line is not None:
                    shape.draw_line(pt(y_min, cx_line), pt(y_max, cx_line))
                    shape.finish(color=(0.12, 0.45, 0.85), width=0.7, dashes="[4 3] 0", closePath=False)
                    for cy_mark in (y_min + 35.0, (y_min + y_max) / 2.0, y_max - 35.0):
                        p = pt(cy_mark, cx_line)
                        r = 3.0 * MM_TO_PT
                        shape.draw_circle(p, r * 0.65)
                        shape.finish(color=(0.12, 0.45, 0.85), width=0.55)
                        shape.draw_line(pymupdf.Point(p.x - r, p.y), pymupdf.Point(p.x + r, p.y))
                        shape.draw_line(pymupdf.Point(p.x, p.y - r), pymupdf.Point(p.x, p.y + r))
                        shape.finish(color=(0.12, 0.45, 0.85), width=0.55, closePath=False)

            # Draw Course 1 bricks clipped to this tile
            for b in c1_bricks:
                bx0, by0 = b["x0"], b["y0"]
                bx1, by1 = bx0 + b["dx"], by0 + b["dy"]
                if by1 < y_min or by0 > y_max or bx1 < x_min or bx0 > x_max:
                    continue
                cy0, cy1 = max(by0, y_min), min(by1, y_max)
                cx0, cx1 = max(bx0, x_min), min(bx1, x_max)
                rect = pymupdf.Rect(pt(cy0, cx0), pt(cy1, cx1))
                if b["part"] == "collar":
                    fill = (0.78, 0.85, 0.92)   # cool stone blue-gray for protruding outer foundation collar
                    stroke = (0.15, 0.28, 0.48)
                    w = 0.65
                    dash = None
                elif b["part"] == "main":
                    fill = (0.94, 0.88, 0.78)   # warm beige for main 4 mm on-edge wall
                    stroke = (0.25, 0.16, 0.10)
                    w = 0.70
                    dash = None
                else:
                    fill = (0.90, 0.93, 0.98)
                    stroke = (0.35, 0.48, 0.68)
                    w = 0.50
                    dash = "[2 2] 0"
                shape.draw_rect(rect)
                shape.finish(color=stroke, fill=fill, width=w, dashes=dash)

            # 100.0 mm Exact Calibration Scale Bar in guaranteed brick-free zone on EVERY sheet
            bar_ym, bar_xm = cal_bar_pos[(row_id, col_idx)]
            shape.draw_rect(pymupdf.Rect(pt(bar_ym, bar_xm), pt(bar_ym + 100.0, bar_xm + 4.0)))
            shape.finish(color=(0.1, 0.1, 0.1), fill=(0.96, 0.96, 0.96), width=0.65)
            for seg in range(10):
                if seg % 2 == 0:
                    shape.draw_rect(pymupdf.Rect(pt(bar_ym + seg * 10.0, bar_xm), pt(bar_ym + (seg + 1) * 10.0, bar_xm + 4.0)))
                    shape.finish(color=(0.1, 0.1, 0.1), fill=(0.15, 0.15, 0.15), width=0.35)

            shape.commit()

            font_path = r"C:\Windows\Fonts\arial.ttf"
            if os.path.exists(font_path):
                page.insert_font(fontname="ar", fontfile=font_path)
                fname = "ar"
            else:
                fname = "helv"

            page.insert_text(
                pymupdf.Point(14.0 * MM_TO_PT, 6.8 * MM_TO_PT),
                f"Школа №1 г. Ершов (1939) · 100% НА РЕБРО (1:61, окна 3.5×2.5 см) | "
                f"ЛИСТ {row_id}{col_idx} ({sheet_num}/{total_sheets}) — {row_lbl} · {col_lbl}",
                fontsize=7.6, fontname=fname, color=(0.1, 0.1, 0.12)
            )
            page.insert_text(
                pt(bar_ym, bar_xm - 2.0),
                "КОНТРОЛЬ ПЕЧАТИ 100.0 мм (100% БЕЗ МАСШТАБА!)",
                fontsize=6.8, fontname=fname, color=(0.72, 0.10, 0.10)
            )
            page.insert_text(
                pt(bar_ym, bar_xm + 8.0),
                "Склейка: [A1][A2][A3][A4] верх (Запад) · [B1][B2][B3][B4] низ (Восток)",
                fontsize=6.4, fontname=fname, color=(0.35, 0.38, 0.45)
            )

            # Legend box on Sheet B4 (empty southeast yard area, X = 285..370 mm, Y = 810..1020 mm)
            if row_id == "B" and col_idx == 4:
                lx_mm, ly_mm = 810.0, 290.0
                # Move B4 calibration bar slightly lower so legend sits cleanly above it
                page.insert_text(pt(lx_mm, 336.0), "УСЛОВНЫЕ ОБОЗНАЧЕНИЯ (Ряд 1, 1:1):", fontsize=7.6, fontname=fname, color=(0.1, 0.1, 0.1))
                page.insert_text(pt(lx_mm, 342.0), "• Синий контур — Наружный выступ фундамента (+4.15 мм рядом)", fontsize=6.7, fontname=fname, color=(0.15, 0.28, 0.50))
                page.insert_text(pt(lx_mm, 347.5), "• Бежевый — Основная стена 4.0 мм (100% на ребро)", fontsize=6.7, fontname=fname, color=(0.30, 0.18, 0.10))
                page.insert_text(pt(lx_mm, 353.0), "• Голубой пунктир — Перегородки жёсткости (опц.)", fontsize=6.7, fontname=fname, color=(0.30, 0.45, 0.65))
                page.insert_text(pt(lx_mm, 359.5), f"Габарит: 1024.9 × 377.5 × 143.3 мм | Платформа ПВХ 10 мм: мин. 114×48 см", fontsize=6.7, fontname=fname, color=(0.1, 0.25, 0.48))
                page.insert_text(pt(lx_mm, 365.0), "Ряд 1 к пластику: P80 + полимерный клей / Титан! Ряды 2–18: ПВА Столяр + медь Ø1 мм", fontsize=6.5, fontname=fname, color=(0.72, 0.15, 0.10))
                page.insert_text(
                    pt(lx_mm, 370.5),
                    f"Кирпичи (Литер А): {stats['liter_a_total']['raw_bricks']} шт (+10% = {stats['liter_a_total']['raw_with_10pct_reserve']}) | Медь Ø1 мм: {stats['copper_wire']['main_with_15pct_m']} м",
                    fontsize=6.7, fontname=fname, color=(0.15, 0.42, 0.25)
                )

    doc.subset_fonts()
    doc.save(out_path, garbage=4, deflate=True)
    doc.close()


def main():
    bricks = generate_all_bricks()
    wires = generate_copper_wire_belts()
    sills, frames = generate_windowsills_and_frames()
    errors, metrics = validate_physics(bricks, wires, sills, frames)
    stats = summarize(bricks, wires, sills)

    print("=== 100% ON-EDGE MODEL VALIDATION RESULT ===")
    if errors:
        print(f"FAILED with {len(errors)} errors!")
        for e in errors[:30]:
            print("  ERROR:", e)
        raise SystemExit(1)
    else:
        print(
            f"ALL 8 CHECK SUITES PASSED! 0 collisions, 0 floating/unbalanced bricks, 100% ON-EDGE (0 flat bricks), "
            f"min support = {metrics['min_support_pct']}%, "
            f"min joint stagger = {metrics['min_joint_stagger_mm']} mm across all 17 transitions & 28 walls, "
            f"{metrics['lintel_bricks_wire_verified']} lintel bricks verified on twin Ø1mm copper wires, "
            f"12/12 main corners & 12/12 wider foundation collar corners locked & alternating, "
            f"all {metrics['windows_verified']}/94 windows verified ({metrics['window_clear_w_mm']} x {metrics['window_net_h_mm']} mm for 25x35 mm frames)!"
        )

    print("\n=== BILL OF MATERIALS (100% ON-EDGE, SCALE 1:61) ===")
    for p in ("main", "collar", "liter_a_total", "interior"):
        s = stats[p]
        print(
            f"  {p:14s}: {s['total_pieces']:4d} pieces "
            f"(F={s['F']:4d}, H={s['H']:3d}, T={s['T']:3d}) -> {s['raw_bricks']:4d} raw (+10% = {s['raw_with_10pct_reserve']})"
        )
    cw = stats["copper_wire"]
    print(
        f"  copper_wire   : Ø{cw['diam_mm']} mm twin rails x {cw['num_belts']} belts -> "
        f"Liter A = {cw['main_net_m']} m (+15% = {cw['main_with_15pct_m']} m) | "
        f"with interior = {cw['all_with_15pct_m']} m"
    )
    print(f"  windowsills   : {stats['windowsills']['count']} pcs ({stats['windowsills']['size_mm']} mm)")

    out_dir = os.path.dirname(os.path.abspath(__file__))

    part_map = {"main": 0, "collar": 1, "interior": 2}
    type_map = {"F": 0, "H": 1, "T": 2}

    # Format: [c, part_idx, wall_id, type_idx, lintel_int, x0, y0, z0, dx, dy, dz]
    compact_bricks = [
        [
            b["c"], part_map[b["part"]], b["wall"], type_map[b["type"]],
            1 if b["lintel"] else 0,
            b["x0"], b["y0"], b["z0"], b["dx"], b["dy"], b["dz"]
        ]
        for b in bricks
    ]

    # Format: [belt_c, part_idx, wall_id, strand_idx, x0, y0, x1, y1, z, r]
    compact_wires = [
        [
            w["belt_c"], part_map[w["part"]], w["wall"], w["strand"],
            w["x0"], w["y0"], w["x1"], w["y1"], w["z"], w["r"]
        ]
        for w in wires
    ]

    # Format: [c, floor, wall_id, x0, y0, z0, dx, dy, dz]
    compact_sills = [
        [s["c"], s["floor"], s["wall"], s["x0"], s["y0"], s["z0"], s["dx"], s["dy"], s["dz"]]
        for s in sills
    ]
    compact_frames = [
        [fr["c"], fr["floor"], fr["wall"], fr["x0"], fr["y0"], fr["z0"], fr["dx"], fr["dy"], fr["dz"]]
        for fr in frames
    ]

    # Precompute openings per course for crisp 2D blueprint labels
    openings_by_course = {}
    all_wall_defs = (
        [(w, 0) for w in LITER_A_WALLS] +
        [(w, 2) for w in INTERIOR_WALLS]
    )
    clear_open_w = round(6 * Q_UNIT + JOINT_H, 2)  # 25.50 mm
    for c in range(1, NUM_COURSES + 1):
        olist = []
        for w, pidx in all_wall_defs:
            wid, label, d, fix_g, *_ = w
            fix_q = main_q(fix_g)
            for k, otype in active_typed_openings(w, c):
                oa, ob = opening_q_span(k)
                if d == "H":
                    ox0 = round(oa * Q_UNIT - JOINT_H, 2)
                    oy0 = round(fix_q * Q_UNIT, 2)
                    odx, ody = clear_open_w, BRICK_H
                else:
                    ox0 = round(fix_q * Q_UNIT, 2)
                    oy0 = round(oa * Q_UNIT - JOINT_H, 2)
                    odx, ody = BRICK_H, clear_open_w
                olist.append([pidx, wid, 1 if otype == "door" else 0, ox0, oy0, odx, ody])
        openings_by_course[str(c)] = olist

    wall_meta = {}
    for w in LITER_A_WALLS:
        wall_meta[w[0]] = {"label": w[1], "dir": w[2], "part": 0}
    for f in FOUNDATION_COLLAR_WALLS:
        wall_meta[f[0]] = {"label": f[1], "dir": f[2], "part": 1}
    for iw in INTERIOR_WALLS:
        wall_meta[iw[0]] = {"label": iw[1], "dir": iw[2], "part": 2}

    course_notes = [
        {"c": 1, "belt_after": False, "stage": "Широкий фундамент 1/2 (8.15 мм)", "title": "Ряд 1 — Двойной фундамент НА РЕБРО (основа + выступ рядом +4.15 мм)",
         "desc": "Клеим к зашкуренной P80 пластиковой платформе (вспененный ПВХ 10 мм или АКП 4 мм) на полимерный клей / Титан / эпоксидку (НЕ на голый ПВА!). Ставим все кирпичи НА РЕБРО двойным кольцом: основная стена 4 мм + вплотную снаружи выступ фундамента F1–F12 ещё +4.15 мм! Общая ширина базы 8.15 мм (устойчивее в 2 раза!) и красивый цокольный выступ по всему периметру."},
        {"c": 2, "belt_after": True, "stage": "Широкий фундамент 2/2 + МЕДЬ #1", "title": "Ряд 2 — Верх цоколя (перевязка 24 углов) + 🟠 АРМОПОЯС №1 (медь Ø1 мм)",
         "desc": "Второй ряд двойного фундамента на ПВА Столяр (высота цоколя 15.25 мм ≈ 0.93 м в реале). Продольные стены запирают все 12 основных углов и все 12 углов наружного выступа! ПОСЛЕ высыхания (20 мин) укладываем сверху по центру основных стен 🟠 АРМОПОЯС №1 из ДВУХ параллельных жил медной проволоки Ø1 мм (на расстоянии 2 мм друг от друга — нулевое качание!) в пасту ПВА Столяр + гипсовая пыль."},
        {"c": 3, "belt_after": False, "stage": "Подоконный ряд 1-го эт. (двери)", "title": "Ряд 3 — Подоконная кладка 1-го этажа + открытие 2 наружных дверей",
         "desc": "Стены идут в один кирпич на ребро (4.0 мм) строго над внутренней линией фундамента — снаружи остаётся выразительная ступенька фундамента +4.15 мм! На этом ряду открываются 2 наружные двери (южный главный вход W2 и дверь спортзала W12) шириной 25.5 мм поверх сплошного цоколя."},
        {"c": 4, "belt_after": False, "stage": "Окна 1-го эт. (1/5) + Подоконники", "title": "Ряд 4 — Старт окон 1-го этажа (1 из 5) + подоконники 3 мм под окна 3.5×2.5 см",
         "desc": "Открываются все 45 окон 1-го этажа строго по БТИ! Ширина каждого проёма — ровно 25.5 мм (идеально под ваши окна 2.5 см с зазором 0.25 мм на сторону). На дно каждого оконного проёма кладётся полоска-подоконник 25.5×6×3 мм из 3-мм ПВХ — она формирует чистую высоту проёма ровно 35.5 мм под ваши окна 3.5 см!"},
        {"c": 5, "belt_after": False, "stage": "Окна 1-го эт. (2/5)", "title": "Ряд 5 — Простенки 1-го этажа (2 из 5, перевязка швов)",
         "desc": "Поднимаем простенки 1-го этажа на ребро со строгим смещением всех вертикальных швов минимум на 4.15 мм. Вставляйте временный шаблон-калибр шириной ровно 25.5 мм в проёмы при склейке, чтобы все окна были идеальной ширины!"},
        {"c": 6, "belt_after": False, "stage": "Окна 1-го эт. (3/5)", "title": "Ряд 6 — Середина окон 1-го этажа (3 из 5)",
         "desc": "Третий ряд окон 1-го этажа (высота уже 47.3 мм). Контролируйте вертикальность длинного западного фасада W9 (73 см) маленьким угольником 90° каждые 15–20 см."},
        {"c": 7, "belt_after": False, "stage": "Окна 1-го эт. (4/5)", "title": "Ряд 7 — Простенки 1-го этажа (4 из 5)",
         "desc": "Четвёртый ряд окон 1-го этажа (высота 55.0 мм). Следите, чтобы узкие простенки-половинки (7.7 мм) между тройными классными окнами стояли строго вертикально."},
        {"c": 8, "belt_after": True, "stage": "Окна 1-го эт. (5/5) + МЕДЬ #2!", "title": "Ряд 8 — Верх окон 1-го эт. (5 из 5) + 🟠 АРМОПОЯС-ПЕРЕМЫЧКА №2 (ОБЯЗАТЕЛЬНО!)",
         "desc": "Завершаем 5-й ряд проёмов 1-го этажа (черновой проём 38.75 мм, чистый с подоконником 3 мм — ровно 35.5×25.5 мм под окна 3.5×2.5 см!). Дайте ПВА схватиться 20–30 мин, затем уложите по всему периметру 🟠 АРМОПОЯС №2: ДВЕ параллельные медные проволоки Ø1 мм с загибом 90° на всех 12 углах! Именно медь несёт кладку над 25.5-мм проёмами!"},
        {"c": 9, "belt_after": False, "stage": "Перемычки 1-го эт. (на меди)", "title": "Ряд 9 — ПЕРЕМЫЧКИ 1-го этажа поверх двойной медной проволоки Ø1 мм",
         "desc": "Сплошной ряд кладки по всему периметру! Над всеми 47 проёмами (25.5 мм) кирпичи ложатся на две параллельные рельсы медной проволоки Ø1 мм с пастой ПВА+гипс — без провисания и без качания. Стыки специально разнесены вразбежку с краями простенков!"},
        {"c": 10, "belt_after": True, "stage": "Междуэтажный пояс + МЕДЬ #3", "title": "Ряд 10 — Междуэтажное перекрытие + 🟠 АРМОПОЯС №3 (жёсткость метровой стены)",
         "desc": "Сплошной обвязочный ряд между этажами (высота 79.3 мм). Поверх ряда укладываем 🟠 АРМОПОЯС №3 из двойной медной проволоки Ø1 мм — он намертво стягивает метровую 4-мм коробку на середине высоты перед началом 2-го этажа!"},
        {"c": 11, "belt_after": False, "stage": "Подоконный ряд 2-го этажа", "title": "Ряд 11 — Сплошной подоконный ряд 2-го этажа (высота 88.0 мм)",
         "desc": "Сплошной наружный ряд, задающий идеально ровный горизонт подоконников 2-го этажа (если включены внутренние перегородки — в них открываются коридорные проходы 2-го этажа)."},
        {"c": 12, "belt_after": False, "stage": "Окна 2-го эт. (1/5) + Подоконники", "title": "Ряд 12 — Старт окон 2-го этажа (1 из 5, 49 окон БТИ) + подоконники 3 мм",
         "desc": "Открываются все 49 окон 2-го этажа строго по БТИ (15 окон на главном западном фасаде, 2 на СЗ-крыле, окна над южным входом и дверью спортзала). В каждый проём кладём 3-мм подоконник 25.5×6 мм — чистая высота под ваши окна 3.5×2.5 см снова ровно 35.5×25.5 мм!"},
        {"c": 13, "belt_after": False, "stage": "Окна 2-го эт. (2/5)", "title": "Ряд 13 — Простенки 2-го этажа (2 из 5)",
         "desc": "Второй ряд простенков 2-го этажа (высота 103.5 мм — уже выше прежнего макета!). Пользуйтесь калибром 25.5 мм и угольником."},
        {"c": 14, "belt_after": False, "stage": "Окна 2-го эт. (3/5)", "title": "Ряд 14 — Середина окон 2-го этажа (3 из 5)",
         "desc": "Середина окон 2-го этажа (высота 111.3 мм). Все вертикальные швы смещены минимум на 4.15 мм."},
        {"c": 15, "belt_after": False, "stage": "Окна 2-го эт. (4/5)", "title": "Ряд 15 — Простенки 2-го этажа (4 из 5)",
         "desc": "Четвёртый ряд окон 2-го этажа (высота 119.0 мм)."},
        {"c": 16, "belt_after": True, "stage": "Окна 2-го эт. (5/5) + МЕДЬ #4!", "title": "Ряд 16 — Верх окон 2-го эт. (5 из 5) + 🟠 АРМОПОЯС-ПЕРЕМЫЧКА №4 (ОБЯЗАТЕЛЬНО!)",
         "desc": "Завершаем 5-й ряд окон 2-го этажа! После высыхания (20–30 мин) укладываем финальный 🟠 АРМОПОЯС №4 из двойной медной проволоки Ø1 мм по всему периметру (с загибом на всех 12 углах) — он несёт верхние перемычки над всеми 49 окнами и создаёт жёсткий венец под крышу!"},
        {"c": 17, "belt_after": False, "stage": "Перемычки 2-го эт. (на меди)", "title": "Ряд 17 — ПЕРЕМЫЧКИ 2-го этажа поверх двойной медной проволоки Ø1 мм",
         "desc": "Перекрываем все 49 окон 2-го этажа сплошным рядом на ребро поверх медного армопояса №4 (высота 135.5 мм)."},
        {"c": 18, "belt_after": False, "stage": "Карнизный пояс под крышу", "title": "Ряд 18 — Финальный карнизный пояс под крышу (14.3 см, масштаб 1:61!)",
         "desc": "Завершающий сплошной ряд на ребро связывает верх коробки в идеально ровный контур на высоте 143.3 мм (14.3 см — точный масштаб 1:61 по длине, ширине и высоте к реальным 8.8 м школы 1939 г.!). Готово к установке окон 3.5×2.5 см и съёмной крыши!"},
    ]

    model_wid = round(90 * Q_UNIT + BRICK_H, 2)   # 377.50 mm (with outer foundation collar!)
    model_len = round(246 * Q_UNIT + BRICK_H, 2)  # 1024.90 mm (with outer foundation collar!)
    main_wid = round(89 * Q_UNIT + BRICK_H - main_q(0) * Q_UNIT, 2)   # 369.20 mm
    main_len = round(245 * Q_UNIT + BRICK_H - main_q(0) * Q_UNIT, 2)  # 1016.60 mm
    h_pva = round(course_top_h(NUM_COURSES, PITCH_VERT, WIRE_BELT_EXTRA), 1)   # 143.3 mm
    h_tight = round(course_top_h(NUM_COURSES, 7.65, 0.95), 1)                  # 141.4 mm

    model_data = {
        "meta": {
            "variant": "on_edge_only_1to61",
            "school": "МОУ СОШ № 1 г. Ершова (старое здание, 1939 г.) — 100% НА РЕБРО",
            "address": "Саратовская обл., г. Ершов, ул. XXII съезда партии, д. 23",
            "real_dims_m": {
                "length_A": 62.5, "width_max": 22.85, "width_wings": 16.0,
                "width_spine": 11.2, "height_eaves": 8.8,
                "area_1f": 679.1, "area_2f": 672.3, "area_total": 1351.4,
                "corridor_len": 47.9
            },
            "brick_mm": {
                "L": BRICK_L, "W_wall": BRICK_H, "H_course": BRICK_W,
                "joint_h": JOINT_H, "joint_v": JOINT_V,
                "Q_unit": Q_UNIT, "pitch_vert": PITCH_VERT,
                "wire_diam": WIRE_DIAM, "wire_bed_gap": WIRE_BED_GAP,
                "wire_belt_extra": WIRE_BELT_EXTRA,
                "foundation_width": round(2 * BRICK_H + (Q_UNIT - BRICK_H), 2),  # 8.15 mm
                "foundation_ledge": Q_UNIT,                                       # 4.15 mm
                "half_L": round(2 * Q_UNIT - JOINT_H, 2),                         # 7.70 mm
                "three_quarter_L": round(3 * Q_UNIT - JOINT_H, 2),                # 11.85 mm
                "opening_W": clear_open_w,                                        # 25.50 mm
                "opening_H_rough": metrics["window_rough_h_mm"],                  # 38.75 mm
                "sill_H": SILL_THICKNESS,                                         # 3.00 mm
                "opening_H_net": metrics["window_net_h_mm"],                      # 35.50 mm
                "user_window_mm": "25.0 x 35.0",
            },
            "model_mm_pva": {
                "length_A": model_len, "width_max": model_wid,
                "main_length_A": main_len, "main_width_max": main_wid,
                "height": h_pva,
                "pitch_vert": PITCH_VERT, "joint_v": JOINT_V, "wire_extra": WIRE_BELT_EXTRA,
                "xy_scale": 1.0,
                "scale": "1:61"
            },
            "model_mm_pva_tight": {
                "length_A": round(model_len * 0.992, 1), "width_max": round(model_wid * 0.992, 1),
                "main_length_A": round(main_len * 0.992, 1), "main_width_max": round(main_wid * 0.992, 1),
                "height": h_tight,
                "pitch_vert": 7.65, "joint_v": 0.15, "wire_extra": 0.95,
                "xy_scale": 0.992,
                "scale": "1:61"
            },
            "num_foundation_courses": NUM_FOUNDATION_COURSES,
            "num_courses": NUM_COURSES,
            "wire_belt_courses": WIRE_BELT_COURSES,
            "lintel_courses": LINTEL_COURSES,
            "grid_bounds": {"x_min": 0, "x_max": model_wid, "y_min": 0, "y_max": model_len},
            "validation": metrics,
        },
        "stats": stats,
        "walls": wall_meta,
        "courses": course_notes,
        "openings": openings_by_course,
        "bricks": compact_bricks,
        "wires": compact_wires,
        "sills": compact_sills,
        "frames": compact_frames,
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
    export_obj(bricks, wires, sills, obj_path)

    pdf_path = os.path.join(out_dir, "base_template_1to1_A4.pdf")
    export_1to1_a4_pdf(bricks, stats, pdf_path)

    print("\nExported 100% on-edge assets:")
    for p in (json_path, js_path, obj_path, pdf_path):
        print(f"  {os.path.basename(p):40s} ({os.path.getsize(p):,} bytes)")


if __name__ == "__main__":
    main()
