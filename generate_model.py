#!/usr/bin/env python3
"""
Brick-by-brick architectural masonry generator, 8-suite physics validator, OBJ exporter,
and 1:1 A4 tiled base-template PDF generator for the historic 1939 building of
School No. 1, Ershov (ul. XXII Syezda Partii, 23).

FLAT-LAID FOUNDATION ("плашмя") + ON-EDGE WALLS ("на ребро") engineered specifically for:
- Physical gypsum miniature bricks: 16.0 x 7.5 x 4.0 mm:
  * Courses 1-4 (Foundation / Plinth): LAID FLAT ("плашмя") — 16.0 mm long x 7.5 mm wide x 4.0 mm tall!
    Single-wythe monolithic plinth, height = 16.75 mm (~1.02 m real 1939 plinth at 1:61),
    with 4 crisp staggered running-bond courses and 12 corner-locked intersections (2 full H-V cycles).
  * Courses 5-20 (1st & 2nd Floor Walls): STOOD ON EDGE ("на ребро") — 16.0 mm long x 4.0 mm wide x 7.5 mm tall!
    Centered symmetrically on the 7.5 mm flat foundation -> authentic +1.75 mm exterior plinth step
    (~10.7 cm real) + +1.75 mm interior floor-slab ledge around all 12 walls!
- Exact user window frames: 3.5 cm tall x 2.5 cm wide (35.0 x 25.0 mm):
  * Horizontal Q-module = 4.15 mm (4Q = 16.60 mm = 16.0 mm brick + 0.60 mm PVA head seam)
  * 1 BTI grid unit (1.00 m real) = 4Q = 16.60 mm -> TRUE ISOTROPIC SCALE ~1:61 (X, Y, AND Z!)
  * Same physical cut lengths for BOTH flat foundation and on-edge walls:
    F = 16.00 mm (4Q), T = 11.85 mm (3Q), H = 7.70 mm (2Q)!
  * Window rough masonry opening = 6Q + 0.60 = 25.50 mm wide x 5 on-edge courses = 38.75 mm tall
  * With 3.0 mm projecting PVC/gypsum windowsill (подоконник) -> EXACT 25.5 x 35.5 mm clear pocket
    (+0.5 mm slip-fit glue clearance around 25.0 x 35.0 mm windows!).
- Structural reinforcement with Ø1.0 mm annealed copper wire (медная проволока Ø1 мм):
  * 4 continuous TWIN-RAIL horizontal armopoyas / lintel belts (top of Courses 4, 10, 12, 18)
    with two parallel Ø1.0 mm copper wires spaced 2.0 mm apart inside the 4.0 mm wall width
    (zero brick rocking, bent 90° around all 12 corners, carrying the 25.5 mm wide window & door lintels!).
- Authentic 2006 BTI floor plan (1st & 2nd floors, without Liter A1 toilet annex, without roof/windows).
"""

import json
import math
import os
from collections import Counter, defaultdict

# ==============================================================================
# PHYSICAL CONSTANTS (mm) — FLAT-LAID PLINTH (4 COURSES) + ON-EDGE WALLS (16 COURSES)
# ==============================================================================
BRICK_L = 16.0                    # brick length (mm)
BRICK_W = 7.5                     # brick width (foundation thickness when FLAT; course height when ON EDGE)
BRICK_H = 4.0                     # brick thickness (course height when FLAT; wall thickness when ON EDGE)

JOINT_H = 0.60                    # PVA Stolyar head seam (gives 25.50 mm window width for 25.0 mm frame!)
Q_UNIT = (BRICK_L + JOINT_H) / 4.0  # 4.15 mm quarter-brick module (4Q = 16.60 mm = 1 BTI meter -> 1:61 scale!)
JOINT_V = 0.25                    # normal gypsum-to-gypsum PVA Stolyar bed seam
PITCH_FLAT = BRICK_H + JOINT_V    # 4.25 mm per flat-laid foundation course (4.0 mm brick + 0.25 mm PVA)
PITCH_VERT = BRICK_W + JOINT_V    # 7.75 mm per on-edge wall course (7.5 mm brick + 0.25 mm PVA)

WIRE_DIAM = 1.00                  # Ø1.0 mm annealed copper wire (twin parallel rails!)
WIRE_BED_GAP = 1.25               # 1.00 mm copper wire + 0.25 mm PVA+gypsum paste bed
WIRE_BELT_EXTRA = WIRE_BED_GAP - JOINT_V  # +1.00 mm extra height at each wire belt

SILL_THICKNESS = 3.00             # 3.0 mm projecting PVC/gypsum windowsill (reduces 38.75 -> 35.50 mm net!)
SILL_OVERHANG_OUT = 1.50          # 1.5 mm exterior windowsill drip projection
SILL_OVERHANG_IN = 0.50           # 0.5 mm interior sill ledge

FOUNDATION_LEDGE = (BRICK_W - BRICK_H) / 2.0  # 1.75 mm symmetrical ledge (outward plinth + inward shelf!)

# Course schedule (20 courses total = 4 flat plinth + 16 on-edge walls -> 144.75 mm = 14.5 cm -> 1:60.8!)
NUM_FOUNDATION_COURSES = 4        # Courses 1-4: flat-laid ("плашмя") 7.5 mm wide foundation (16.75 mm tall)
C_1F_SILL = NUM_FOUNDATION_COURSES + 1        # 5  (1F sill + 1F doors open)
C_1F_WIN_START = C_1F_SILL + 1                # 6  (1F windows start + 3 mm sills)
C_1F_WIN_END = C_1F_WIN_START + 4             # 10 (1F windows & doors end; Belt #2 on top)
C_1F_LINTEL = C_1F_WIN_END + 1                # 11 (1F lintels on Belt #2)
C_INTERFLOOR = C_1F_LINTEL + 1                # 12 (Inter-floor belt; Belt #3 on top)
C_2F_SILL = C_INTERFLOOR + 1                  # 13 (2F sill + 2F interior doors open)
C_2F_WIN_START = C_2F_SILL + 1                # 14 (2F windows start + 3 mm sills)
C_2F_WIN_END = C_2F_WIN_START + 4             # 18 (2F windows & interior doors end; Belt #4 on top)
C_2F_LINTEL = C_2F_WIN_END + 1                # 19 (2F lintels on Belt #4)
C_CORNICE = C_2F_LINTEL + 1                   # 20 (Top cornice belt under roof)
NUM_COURSES = C_CORNICE                       # 20

WIRE_BELT_COURSES = [NUM_FOUNDATION_COURSES, C_1F_WIN_END, C_INTERFLOOR, C_2F_WIN_END]  # [4, 10, 12, 18]
LINTEL_COURSES = [C_1F_LINTEL, C_2F_LINTEL]                                             # [11, 19]

ALLOWED_Q = {4: "F", 3: "T", 2: "H"}

# Unified symmetrical coordinate origin:
# At g = 0, wall centerline is at GRID_ORIGIN_CENTER = 3.85 mm so that:
# - Outermost corner-owning flat foundation brick starts at exact 0.000 mm (3.85 - 4.15 + 0.30 = 0.000 mm).
# - 4.0 mm on-edge main wall at g = 0 spans [1.85, 5.85] (center = 3.85 mm!), giving an EXACT symmetrical
#   ±1.75 mm plinth ledge on all 12 walls while keeping window jambs flush with interior cross-walls I1..I4!
GRID_ORIGIN_CENTER = Q_UNIT - JOINT_H / 2.0            # 3.85 mm
MAIN_WALL_ORIGIN = GRID_ORIGIN_CENTER - BRICK_H / 2.0  # 1.85 mm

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

INTERIOR_WALLS = [
    ("I1", "Внутр. перегородка СЗ (ось уступа)",   "H",  9, 6, 15, (0, 0), [], [12], [], [12]),
    ("I2", "Внутр. перегородка ризалита (север)",  "H", 23, 6, 15, (0, 0), [], [12], [], [12]),
    ("I3", "Внутр. перегородка ризалита (юг)",     "H", 38, 6, 15, (0, 0), [], [12], [], [12]),
    ("I4", "Внутр. перегородка ЮЗ (ось уступа)",   "H", 52, 6, 15, (0, 0), [], [12], [], [12]),
]

# Clockwise perimeter polygon in BTI integer grid coordinates (gx, gy, wall_id_after, outward_normal_of_edge_after)
PERIMETER_POLYGON_G = [
    ( 0,  0, "W1",  ( 0, -1)),
    (15,  0, "W10", ( 1,  0)),
    (15, 23, "W5",  ( 0, -1)),
    (22, 23, "W12", ( 1,  0)),
    (22, 38, "W6",  ( 0,  1)),
    (15, 38, "W11", ( 1,  0)),
    (15, 61, "W2",  ( 0,  1)),
    ( 0, 61, "W8",  (-1,  0)),
    ( 0, 52, "W4",  ( 0, -1)),
    ( 5, 52, "W9",  (-1,  0)),
    ( 5,  9, "W3",  ( 0,  1)),
    ( 0,  9, "W7",  (-1,  0)),
]

MAIN_CORNERS_G = [(gx, gy) for (gx, gy, _, _) in PERIMETER_POLYGON_G]


def grid_center(g):
    """Exact wall centerline (mm) for BTI integer grid coordinate g (shared by flat plinth & on-edge wall!)."""
    return GRID_ORIGIN_CENTER + 4 * g * Q_UNIT


def u_to_mm(u):
    """Map flat-foundation Q-coordinate u (where wall center g is at u = 4*g + 1.5) to physical mm."""
    return GRID_ORIGIN_CENTER + (u - 1.5) * Q_UNIT


def onedge_q_to_mm(q):
    """Map on-edge integer Q-coordinate q (where wall g starts at main_q(g) = 4*g + 1) to physical mm."""
    return MAIN_WALL_ORIGIN + (q - 1) * Q_UNIT


def main_q(g):
    """Map BTI integer grid coordinate g -> lower integer u-edge of the 1Q wall cell [4g+1, 4g+2]."""
    return 4 * g + 1


def opening_q_span(k):
    """Map BTI opening index k -> exact 6Q masonry opening span [oa, ob) in u-coords (clear width = 25.50 mm)."""
    return 4 * k - 1, 4 * k + 5


def is_flat_course(c):
    """True for flat-laid ('плашмя') foundation courses 1..NUM_FOUNDATION_COURSES."""
    return c <= NUM_FOUNDATION_COURSES


def course_dz(c):
    """Physical brick height (mm) on course c: 4.0 mm when flat-laid, 7.5 mm when on-edge."""
    return BRICK_H if is_flat_course(c) else BRICK_W


def course_z0(c, pitch_flat=PITCH_FLAT, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA):
    """Bottom Z (mm) of course c (1..20), accounting for flat plinth courses, on-edge courses, and 4 wire belts."""
    n_flat_below = min(c - 1, NUM_FOUNDATION_COURSES)
    n_vert_below = max(0, c - 1 - NUM_FOUNDATION_COURSES)
    belts_below = sum(1 for bc in WIRE_BELT_COURSES if bc < c)
    return n_flat_below * pitch_flat + n_vert_below * pitch_vert + belts_below * wire_extra


def course_top_h(c, pitch_flat=PITCH_FLAT, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA):
    """Top Z (mm) of bricks on course c."""
    return course_z0(c, pitch_flat, pitch_vert, wire_extra) + course_dz(c)


def belt_z_center(bc, pitch_flat=PITCH_FLAT, pitch_vert=PITCH_VERT, wire_extra=WIRE_BELT_EXTRA, joint_v=JOINT_V):
    """Centerline Z (mm) of the Ø1.0 mm twin copper wire belt sitting on top of course bc."""
    return course_top_h(bc, pitch_flat, pitch_vert, wire_extra) + (joint_v + wire_extra) / 2.0


def decompose_q(qa, qb, forbidden_joints, prefer_avoid=None, avoid_contained_in=None):
    """
    Optimal DP decomposition of integer Q-span [qa, qb] into brick lengths {4Q (F), 2Q (H), 3Q (T)}
    while strictly forbidding any internal joint in `forbidden_joints` (100% running-bond stagger & corner lock),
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
    """Return sorted BTI opening indices active on course c (1..20)."""
    _, _, _, _, _, _, _, w1, d1, w2, d2 = wall
    opens = set()
    # Courses 1-4: solid flat-laid 7.5 mm foundation / plinth (continuous closed ring, NO openings!)
    # [Belt #1 Ø1mm twin copper wire on top of Course 4]
    # Course 5: 1F sill (1F exterior doors open: 6 courses 5..10 = 46.25 mm tall)
    # Courses 6-10: 1F windows (5 courses = 38.75 mm rough; -3.0 mm sill = 35.50 mm net!) + 1F doors
    # [Belt #2 Ø1mm twin copper wire on top of Course 10]
    # Course 11: 1F lintels (solid continuous ring on twin copper wire!)
    # Course 12: Inter-floor belt (solid continuous ring!)
    # [Belt #3 Ø1mm twin copper wire on top of Course 12]
    # Course 13: 2F sill (interior corridor doors open: 6 courses 13..18 = 46.25 mm tall)
    # Courses 14-18: 2F windows (5 courses = 38.75 mm rough; -3.0 mm sill = 35.50 mm net!) + 2F interior doors
    # [Belt #4 Ø1mm twin copper wire on top of Course 18]
    # Course 19: 2F lintels (solid continuous ring on twin copper wire!)
    # Course 20: Top cornice / frieze ring under roof (height 144.8 mm = 14.5 cm)
    if C_1F_SILL <= c <= C_1F_WIN_END:
        opens.update(d1)
    if C_1F_WIN_START <= c <= C_1F_WIN_END:
        opens.update(w1)
    if C_2F_SILL <= c <= C_2F_WIN_END:
        opens.update(d2)
    if C_2F_WIN_START <= c <= C_2F_WIN_END:
        opens.update(w2)
    return sorted(opens)


def active_typed_openings(wall, c):
    _, _, _, _, _, _, _, w1, d1, w2, d2 = wall
    res = []
    if C_1F_SILL <= c <= C_1F_WIN_END:
        for k in d1:
            res.append((k, "door"))
    if C_1F_WIN_START <= c <= C_1F_WIN_END:
        for k in w1:
            res.append((k, "win"))
    if C_2F_SILL <= c <= C_2F_WIN_END:
        for k in d2:
            res.append((k, "door"))
    if C_2F_WIN_START <= c <= C_2F_WIN_END:
        for k in w2:
            res.append((k, "win"))
    res.sort(key=lambda t: t[0])
    return res


def generate_all_bricks():
    """
    Generate all bricks:
    - Courses 1-4: FLAT-LAID ("плашмя") 7.5 mm wide x 4.0 mm tall foundation (exterior W1..W12 + interior I1..I4).
    - Courses 5-20: ON-EDGE ("на ребро") 4.0 mm wide x 7.5 mm tall walls (exterior W1..W12 + interior I1..I4).
    """
    all_bricks = []
    prev_joints = defaultdict(set)

    for c in range(1, NUM_COURSES + 1):
        flat = is_flat_course(c)
        h_owns_corners = (c % 2 == 1)
        z0 = course_z0(c)
        dz = course_dz(c)
        wall_thick = BRICK_W if flat else BRICK_H

        # At the Course 4 (flat, joint midpoint at 3.85 + (kf-1)*Q) -> Course 5 (on-edge, joint midpoint at 1.55 + (qb-1)*Q)
        # transition, |(3.85 + (kf-1)*Q) - (1.55 + (qb-1)*Q)| = |2.30 + (kf - qb)*4.15| is >= 2.30 mm whenever qb != kf + 1!
        # Map Course 4 joints kf -> {kf + 1} as forbidden on Course 5 so EVERY transition joint staggers >= 2.30 mm!
        if c == NUM_FOUNDATION_COURSES + 1:
            mapped = defaultdict(set)
            for k_wid, jset in prev_joints.items():
                mapped[k_wid] = {kf + 1 for kf in jset}
            prev_joints = mapped

        for group_name, wall_list in (("exterior", LITER_A_WALLS), ("interior", INTERIOR_WALLS)):
            for w in wall_list:
                wid, label, d, fix_g, s0_g, s1_g, *_ = w
                fix_center = grid_center(fix_g)
                fix_pos0 = fix_center - wall_thick / 2.0

                if flat:
                    # Half-integer u-grid: u = kf + 0.5 (wall center g is at u = 4*g + 1.5 -> kf_center = 4*g + 1)
                    part = "foundation" if group_name == "exterior" else "interior"
                    if group_name == "exterior":
                        owns = (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners)
                        if owns:
                            # Span [u_center(s0_g) - 1, u_center(s1_g - 1) + 1] -> kf in [4*s0_g, 4*(s1_g-1) + 2]
                            kf0 = 4 * s0_g
                            kf1 = 4 * (s1_g - 1) + 2
                            # Strictly forbid joints at kf0+2 and kf1-2 so NO unbonded 2Q (7.7 mm) block sits alone
                            # on a 7.5 x 7.5 mm corner square — every corner brick is >= 3Q (11.85/16 mm) and locks!
                            forb = prev_joints[wid] | {kf0 + 2, kf1 - 2}
                        else:
                            # Butt infill between perpendicular 7.5 mm walls: [4*s0_g + 2, 4*(s1_g-1)]
                            kf0 = 4 * s0_g + 2
                            kf1 = 4 * (s1_g - 1)
                            forb = prev_joints[wid]
                    else:
                        # Interior flat foundation fits cleanly between W9 (g=5) and W10/W11 (g=15): [22..60]
                        kf0 = 4 * (s0_g - 1) + 2   # 22
                        kf1 = 4 * s1_g             # 60
                        forb = prev_joints[wid]

                    spans = decompose_q(kf0, kf1, forb)
                    cur_j = set()
                    for idx_i, (ka, kb) in enumerate(spans):
                        sz = kb - ka
                        assert sz in ALLOWED_Q, f"Disallowed flat Q-size {sz} on {wid} c={c}"
                        btype = ALLOWED_Q[sz]
                        phys_len = sz * Q_UNIT - JOINT_H
                        ua = ka + 0.5
                        pos0 = u_to_mm(ua) + JOINT_H / 2.0
                        if d == "H":
                            x0, dx = pos0, phys_len
                            y0, dy = fix_pos0, wall_thick
                        else:
                            x0, dx = fix_pos0, wall_thick
                            y0, dy = pos0, phys_len
                        all_bricks.append({
                            "c": c,
                            "part": part,
                            "wall": wid,
                            "dir": d,
                            "flat": True,
                            "type": btype,
                            "lintel": False,
                            "x0": round(x0, 3),
                            "y0": round(y0, 3),
                            "z0": round(z0, 3),
                            "dx": round(dx, 3),
                            "dy": round(dy, 3),
                            "dz": round(dz, 3),
                        })
                        if idx_i + 1 < len(spans):
                            cur_j.add(kb)
                    prev_joints[wid] = cur_j
                else:
                    # On-edge wall courses (5..20) on integer u-grid
                    part = "main" if group_name == "exterior" else "interior"
                    if group_name == "exterior":
                        if (d == "H" and h_owns_corners) or (d == "V" and not h_owns_corners):
                            q0 = main_q(s0_g)
                            q1 = main_q(s1_g - 1) + 1
                        else:
                            q0 = main_q(s0_g) + 1
                            q1 = main_q(s1_g - 1)
                    else:
                        # Interior cross-wall fits cleanly between W9 (u_c=21.5) and W10/W11 (u_c=61.5) -> [22..61)
                        q0 = main_q(s0_g - 1) + 1  # 22
                        q1 = main_q(s1_g)          # 61

                    cur_opens = active_openings_on_course(w, c)
                    prev_opens = active_openings_on_course(w, c - 1) if c > 1 else []
                    bridged = sorted(k for k in prev_opens if k not in cur_opens)
                    forb = prev_joints[wid]

                    intervals = []
                    if bridged:
                        # Lintel course resting on continuous twin Ø1.0 mm copper wire belt!
                        assert not cur_opens, f"Mixed lintel + openings on {wid} c={c}"
                        jamb_edges = set()
                        bridged_spans = []
                        for k in bridged:
                            oa, ob = opening_q_span(k)
                            jamb_edges.add(oa)
                            jamb_edges.add(ob)
                            bridged_spans.append((oa, ob))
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
                        pos0 = onedge_q_to_mm(qa)
                        if d == "H":
                            x0, dx = pos0, phys_len
                            y0, dy = fix_pos0, wall_thick
                        else:
                            x0, dx = fix_pos0, wall_thick
                            y0, dy = pos0, phys_len
                        all_bricks.append({
                            "c": c,
                            "part": part,
                            "wall": wid,
                            "dir": d,
                            "flat": False,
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
    Courses 4 (top of flat plinth), 10 (1F lintels), 12 (inter-floor), and 18 (2F lintels):
    - Outer loop: 1.0 mm outside wall centerline (0.5..1.5 mm inside exterior 4.0 mm wall face)
    - Inner loop: 1.0 mm inside wall centerline (2.5..3.5 mm inside interior 4.0 mm wall face)
    - Spacing = 2.0 mm center-to-center -> ZERO brick rocking on 4.0 mm walls!
    - On top of Course 4 (7.5 mm flat foundation), both rails sit centered with 2.25 mm stone margin on each side!
    - Plus twin anchor wires along optional interior stiffening walls I1..I4.
    """
    wires = []
    n = len(PERIMETER_POLYGON_G)

    for bc in WIRE_BELT_COURSES:
        zc = round(belt_z_center(bc), 3)

        # 1. Two closed concentric loops around all 12 main exterior walls & corners
        for strand_idx, offset_sign in ((0, +1.0), (1, -1.0)):
            pts = []
            for i in range(n):
                gx, gy, _, n_next = PERIMETER_POLYGON_G[i]
                _, _, _, n_prev = PERIMETER_POLYGON_G[(i - 1) % n]
                xc = grid_center(gx)
                yc = grid_center(gy)
                px = xc + offset_sign * 1.0 * (n_prev[0] + n_next[0])
                py = yc + offset_sign * 1.0 * (n_prev[1] + n_next[1])
                pts.append((round(px, 3), round(py, 3)))

            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                wid = PERIMETER_POLYGON_G[i][2]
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
        x_w9_inner = round(grid_center(5) + 1.0, 3)    # W9 outward is -X, inner is +1.0
        x_e_inner = round(grid_center(15) - 1.0, 3)    # W10/W11 outward is +X, inner is -1.0
        for wid, _, _, fix_g, *_ in INTERIOR_WALLS:
            yc_wall = grid_center(fix_g)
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
    1. 3.0 mm projecting architectural windowsills (подоконники) sitting on Courses 5 & 13
       inside every window opening (94 windows total on Liter A), turning the 38.75 mm 5-course
       rough opening into an EXACT 35.50 x 25.50 mm net pocket for 3.5 x 2.5 cm windows!
    2. Exact 25.0 x 35.0 x 3.0 mm preview window frame boxes (toggleable in 3D viewer to prove fit!).
    """
    sills = []
    frames = []
    clear_open_w = round(6 * Q_UNIT + JOINT_H, 3)  # 25.50 mm

    for floor_idx, open_start_c in ((1, C_1F_WIN_START), (2, C_2F_WIN_START)):
        z_sill_base = course_top_h(open_start_c - 1)         # top of sill course (25.50 / 89.50 mm)
        z_frame_base = z_sill_base + SILL_THICKNESS + 0.25   # 28.75 / 92.75 mm (+0.25 mm glue)

        for w in LITER_A_WALLS:
            wid, _, d, fix_g, _, _, out_n, w1, _, w2, _ = w
            wins = w1 if floor_idx == 1 else w2
            c_fix = grid_center(fix_g)
            wall_min = c_fix - BRICK_H / 2.0
            for k in wins:
                oa, ob = opening_q_span(k)
                open_start_mm = onedge_q_to_mm(oa) - JOINT_H
                if d == "H":
                    if out_n[1] < 0:
                        sy0 = wall_min - SILL_OVERHANG_OUT
                    else:
                        sy0 = wall_min - SILL_OVERHANG_IN
                    sdy = BRICK_H + SILL_OVERHANG_OUT + SILL_OVERHANG_IN  # 6.0 mm
                    sills.append({
                        "c": open_start_c, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(open_start_mm + 0.1, 3), "y0": round(sy0, 3), "z0": round(z_sill_base + 0.05, 3),
                        "dx": round(clear_open_w - 0.2, 3), "dy": round(sdy, 3), "dz": round(SILL_THICKNESS - 0.05, 3),
                    })
                    frames.append({
                        "c": open_start_c, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(open_start_mm + (clear_open_w - 25.0) / 2.0, 3),
                        "y0": round(wall_min + 0.5, 3),
                        "z0": round(z_frame_base, 3),
                        "dx": 25.0, "dy": 3.0, "dz": 35.0,
                    })
                else:
                    if out_n[0] < 0:
                        sx0 = wall_min - SILL_OVERHANG_OUT
                    else:
                        sx0 = wall_min - SILL_OVERHANG_IN
                    sdx = BRICK_H + SILL_OVERHANG_OUT + SILL_OVERHANG_IN  # 6.0 mm
                    sills.append({
                        "c": open_start_c, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(sx0, 3), "y0": round(open_start_mm + 0.1, 3), "z0": round(z_sill_base + 0.05, 3),
                        "dx": round(sdx, 3), "dy": round(clear_open_w - 0.2, 3), "dz": round(SILL_THICKNESS - 0.05, 3),
                    })
                    frames.append({
                        "c": open_start_c, "floor": floor_idx, "wall": wid, "k": k,
                        "x0": round(wall_min + 0.5, 3),
                        "y0": round(open_start_mm + (clear_open_w - 25.0) / 2.0, 3),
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

    # Suite 1 & 2: Exact FLAT-LAID (c=1..4) / ON-EDGE (c=5..20) brick dimensions, positive vertical gaps,
    # and ZERO same-course collisions across ALL 16 walls (12 exterior + 4 interior)
    allowed_lens = (
        round(4 * Q_UNIT - JOINT_H, 3),  # 16.0
        round(3 * Q_UNIT - JOINT_H, 3),  # 11.85
        round(2 * Q_UNIT - JOINT_H, 3),  # 7.70
    )
    for c in range(2, NUM_COURSES + 1):
        gap = course_z0(c) - course_top_h(c - 1)
        expected_gap = WIRE_BED_GAP if ((c - 1) in WIRE_BELT_COURSES) else JOINT_V
        if abs(gap - expected_gap) > 1e-6:
            errors.append(f"BAD VERTICAL GAP c={c-1}->{c}: {gap:.3f} mm (expected {expected_gap:.3f})")

    for c, blist in sorted(by_course.items()):
        exp_w = BRICK_W if is_flat_course(c) else BRICK_H
        exp_dz = BRICK_H if is_flat_course(c) else BRICK_W
        for i, a in enumerate(blist):
            L = round(max(a["dx"], a["dy"]), 3)
            W = round(min(a["dx"], a["dy"]), 3)
            if abs(W - exp_w) > 1e-6 or abs(a["dz"] - exp_dz) > 1e-6:
                mode = "FLAT" if is_flat_course(c) else "ON-EDGE"
                errors.append(
                    f"NOT {mode} c={c} {a['wall']}: {a['dx']}x{a['dy']}x{a['dz']} "
                    f"(expected W={exp_w}, dz={exp_dz})"
                )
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

    # Suite 3: Gravity & balance on normal courses (including flat->on-edge transition c=4->5!)
    # + continuous twin copper wire bearing on lintel courses (11 & 19)
    min_support_ratio = 999.0
    min_transition_support = 999.0
    wires_by_belt = defaultdict(list)
    for wr in wires:
        wires_by_belt[wr["belt_c"]].append(wr)

    lintel_wire_verified = 0
    for c in range(2, NUM_COURSES + 1):
        below = by_course[c - 1]
        is_wire_supported_course = ((c - 1) in WIRE_BELT_COURSES)
        for a in by_course[c]:
            if a["part"] in ("foundation", "main"):
                valid_below = [b for b in below if b["part"] in ("foundation", "main")]
            else:
                valid_below = [b for b in below if b["part"] in ("interior", "foundation", "main")]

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
                if not is_wire_supported_course:
                    errors.append(f"LINTEL WITHOUT COPPER WIRE BELT c={c} {a['wall']} at ({a['x0']},{a['y0']})")
                    continue
                belt_wires = [wr for wr in wires_by_belt[c - 1] if wr["wall"] == a["wall"]]
                supporting_strands = 0
                for wr in belt_wires:
                    wx0, wx1 = min(wr["x0"], wr["x1"]), max(wr["x0"], wr["x1"])
                    wy0, wy1 = min(wr["y0"], wr["y1"]), max(wr["y0"], wr["y1"])
                    if is_h:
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
                if c == NUM_FOUNDATION_COURSES + 1:
                    min_transition_support = min(min_transition_support, ratio)
                if ratio < 0.85:
                    errors.append(f"LOW SUPPORT c={c} {a['wall']}: {ratio*100:.1f}%")

    # Suite 4: ALL 12 Perimeter Corners locked, alternating, AND truly bonded across ALL 20 Courses!
    # On flat foundation courses (1..4), verify every corner brick extends >= 3.0 mm PAST the 7.5x7.5 corner square!
    for c in range(1, NUM_COURSES + 1):
        expected_dir = "H" if (c % 2 == 1) else "V"
        ext_c = [b for b in by_course[c] if b["part"] in ("foundation", "main")]
        for (gx, gy) in MAIN_CORNERS_G:
            cx, cy = grid_center(gx), grid_center(gy)
            hits = [b for b in ext_c if b["x0"] <= cx <= b["x0"] + b["dx"] and b["y0"] <= cy <= b["y0"] + b["dy"]]
            if len(hits) != 1 or hits[0]["dir"] != expected_dir:
                errors.append(f"CORNER ({gx},{gy}) c={c}: hits={len(hits)} dir={[h['dir'] for h in hits]} exp={expected_dir}")
                continue
            if is_flat_course(c):
                hb = hits[0]
                if hb["dir"] == "H":
                    lap = max((hb["x0"] + hb["dx"]) - (cx + BRICK_W / 2.0), (cx - BRICK_W / 2.0) - hb["x0"])
                else:
                    lap = max((hb["y0"] + hb["dy"]) - (cy + BRICK_W / 2.0), (cy - BRICK_W / 2.0) - hb["y0"])
                if lap < 3.0:
                    errors.append(
                        f"UNBONDED FLAT CORNER ({gx},{gy}) c={c} {hb['wall']}: lap={lap:.2f} mm < 3.0 mm (type={hb['type']})"
                    )

    # Suite 5: Running-bond vertical joint stagger across ALL 19 transitions (incl. flat->on-edge 4->5!) & ALL 16 walls
    min_joint_stagger = 999.0
    all_wall_dirs = [(w[0], w[2]) for w in LITER_A_WALLS] + [(w[0], w[2]) for w in INTERIOR_WALLS]
    for wid, d in all_wall_dirs:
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
                        errors.append(
                            f"ALIGNED VERTICAL JOINTS {wid} c={c1}->{c2}: {p1:.2f} vs {p2:.2f} (dist={dist:.2f}mm)"
                        )

    # Suite 6: Exact 35.0 x 25.0 mm window frame fit inside EVERY one of the 94 openings (ZERO brick/wire/sill clash!)
    for fr in frames:
        fc_start = C_1F_WIN_START if fr["floor"] == 1 else C_2F_WIN_START
        fc_end = C_1F_WIN_END if fr["floor"] == 1 else C_2F_WIN_END
        sill_top = course_top_h(fc_start - 1) + SILL_THICKNESS
        belt_bot = belt_z_center(fc_end) - WIRE_DIAM / 2.0
        if fr["z0"] < sill_top - 1e-6 or fr["z0"] + fr["dz"] > belt_bot + 1e-6:
            errors.append(
                f"WINDOW HEIGHT CLASH {fr['wall']} f={fr['floor']} k={fr['k']}: "
                f"frame [{fr['z0']}..{fr['z0']+fr['dz']}] vs clear [{sill_top}..{belt_bot}]"
            )
        # Also verify tight PVA mode clearance >= 35.0 mm
        sill_top_tight = course_top_h(fc_start - 1, 4.15, 7.65, 0.95) + SILL_THICKNESS
        belt_bot_tight = belt_z_center(fc_end, 4.15, 7.65, 0.95, 0.15) - WIRE_DIAM / 2.0
        if belt_bot_tight - sill_top_tight < 35.0 + 0.15:
            errors.append(f"TIGHT-MODE WINDOW CLEARANCE TOO SMALL f={fr['floor']}: {belt_bot_tight - sill_top_tight:.2f} mm")
        for c in range(fc_start, fc_end + 1):
            for b in by_course[c]:
                if b["wall"] != fr["wall"]:
                    continue
                ox = min(fr["x0"] + fr["dx"], b["x0"] + b["dx"]) - max(fr["x0"], b["x0"])
                oy = min(fr["y0"] + fr["dy"], b["y0"] + b["dy"]) - max(fr["y0"], b["y0"])
                if ox > 1e-6 and oy > 1e-6:
                    errors.append(f"WINDOW FRAME COLLIDES WITH BRICK c={c} {fr['wall']} k={fr['k']}")

    # Suite 7: Flat-laid foundation symmetrical plinth ledge check (protrudes >= 1.65 mm outward on ALL 4 sides
    # vs 4.0 mm on-edge walls above, AND every Course 5 on-edge brick across ALL 12 walls sits symmetrically
    # inside Course 4 plinth with >= 1.74 mm transverse ledge on both sides!)
    c4_found = [b for b in by_course[NUM_FOUNDATION_COURSES] if b["part"] == "foundation"]
    c5_main = [b for b in by_course[NUM_FOUNDATION_COURSES + 1] if b["part"] == "main"]
    m_xmin = min(b["x0"] for b in c5_main)
    m_xmax = max(b["x0"] + b["dx"] for b in c5_main)
    m_ymin = min(b["y0"] for b in c5_main)
    m_ymax = max(b["y0"] + b["dy"] for b in c5_main)
    for c in range(1, NUM_FOUNDATION_COURSES + 1):
        fc = [b for b in by_course[c] if b["part"] == "foundation"]
        if len(fc) < 120:
            errors.append(f"FOUNDATION COURSE TOO SMALL c={c}: only {len(fc)} bricks")
        f_xmin = min(b["x0"] for b in fc)
        f_xmax = max(b["x0"] + b["dx"] for b in fc)
        f_ymin = min(b["y0"] for b in fc)
        f_ymax = max(b["y0"] + b["dy"] for b in fc)
        if not (m_xmin - f_xmin >= 1.65 and f_xmax - m_xmax >= 1.65 and m_ymin - f_ymin >= 1.65 and f_ymax - m_ymax >= 1.65):
            errors.append(
                f"FOUNDATION PLINTH PROTRUSION < 1.65mm c={c}: "
                f"W={m_xmin-f_xmin:.2f} E={f_xmax-m_xmax:.2f} N={m_ymin-f_ymin:.2f} S={f_ymax-m_ymax:.2f}"
            )
    for b5 in c5_main:
        under = [
            b4 for b4 in c4_found
            if b4["x0"] < b5["x0"] + b5["dx"] - 1e-6 and b4["x0"] + b4["dx"] > b5["x0"] + 1e-6
            and b4["y0"] < b5["y0"] + b5["dy"] - 1e-6 and b4["y0"] + b4["dy"] > b5["y0"] + 1e-6
        ]
        if not under:
            errors.append(f"C5 BRICK HAS NO C4 PLINTH SUPPORT {b5['wall']} ({b5['x0']},{b5['y0']})")
            continue
        if b5["dir"] == "H":
            l_a = b5["y0"] - min(b4["y0"] for b4 in under)
            l_b = max(b4["y0"] + b4["dy"] for b4 in under) - (b5["y0"] + b5["dy"])
        else:
            l_a = b5["x0"] - min(b4["x0"] for b4 in under)
            l_b = max(b4["x0"] + b4["dx"] for b4 in under) - (b5["x0"] + b5["dx"])
        if l_a < FOUNDATION_LEDGE - 0.01 or l_b < FOUNDATION_LEDGE - 0.01:
            errors.append(
                f"ASYMMETRIC/INSUFFICIENT PLINTH LEDGE c=5 {b5['wall']} ({b5['x0']},{b5['y0']}): "
                f"sideA={l_a:.2f}mm, sideB={l_b:.2f}mm (expected >= {FOUNDATION_LEDGE:.2f}mm)"
            )
    # Check Belt #1 wires sit well inside the 7.5 mm flat foundation top (Course 4)
    for wr in wires_by_belt[NUM_FOUNDATION_COURSES]:
        if wr["part"] != "main":
            continue
        wm = next(w for w in LITER_A_WALLS if w[0] == wr["wall"])
        c_fix = grid_center(wm[3])
        coord = wr["y0"] if wm[2] == "H" else wr["x0"]
        if abs(coord - c_fix) > BRICK_W / 2.0 - WIRE_DIAM / 2.0 - 1.5:
            errors.append(f"BELT #1 WIRE TOO CLOSE TO PLINTH EDGE {wr['wall']}: offset={abs(coord-c_fix):.2f} mm")

    # Check tight PVA mode (xy_scale=0.992, pitch_flat=4.15, pitch_vert=7.65, joint_v=0.15, wire_extra=0.95)
    # has ZERO brick-brick, sill-brick, and frame-brick 3D collisions!
    ext_all = [b for b in bricks if b["part"] in ("foundation", "main")]
    cx_mid = max(b["x0"] + b["dx"] for b in ext_all) * 0.5
    cy_mid = max(b["y0"] + b["dy"] for b in ext_all) * 0.5
    tight_xy = 0.992
    tight_z0_cache = {c: course_z0(c, 4.15, 7.65, 0.95) for c in range(1, NUM_COURSES + 1)}

    def tight_brick_box(b):
        bx_c = (b["x0"] + b["dx"] * 0.5 - cx_mid) * tight_xy + cx_mid
        by_c = (b["y0"] + b["dy"] * 0.5 - cy_mid) * tight_xy + cy_mid
        bz0 = tight_z0_cache[b["c"]]
        return (bx_c - b["dx"] * 0.5, by_c - b["dy"] * 0.5, bz0, bx_c + b["dx"] * 0.5, by_c + b["dy"] * 0.5, bz0 + b["dz"])

    tight_boxes_by_c = {c: [tight_brick_box(b) for b in by_course[c]] for c in range(1, NUM_COURSES + 1)}
    for c in range(1, NUM_COURSES + 1):
        tboxes = tight_boxes_by_c[c]
        blist = by_course[c]
        for i in range(len(tboxes)):
            a = tboxes[i]
            for j in range(i + 1, len(tboxes)):
                b = tboxes[j]
                if min(a[3], b[3]) - max(a[0], b[0]) > 1e-6 and min(a[4], b[4]) - max(a[1], b[1]) > 1e-6:
                    errors.append(f"TIGHT-MODE BRICK COLLISION c={c}: {blist[i]['wall']} vs {blist[j]['wall']}")
    for s in sills:
        sx_c = (s["x0"] + s["dx"] * 0.5 - cx_mid) * tight_xy + cx_mid
        sy_c = (s["y0"] + s["dy"] * 0.5 - cy_mid) * tight_xy + cy_mid
        sdx = s["dx"] * tight_xy if s["dx"] > s["dy"] else s["dx"]
        sdy = s["dy"] * tight_xy if s["dy"] > s["dx"] else s["dy"]
        sz0 = course_top_h(s["c"] - 1, 4.15, 7.65, 0.95) + 0.05
        sb = (sx_c - sdx * 0.5, sy_c - sdy * 0.5, sz0, sx_c + sdx * 0.5, sy_c + sdy * 0.5, sz0 + s["dz"])
        for c in (s["c"] - 1, s["c"], s["c"] + 1):
            for idx_b, bb in enumerate(tight_boxes_by_c.get(c, ())):
                if (min(sb[3], bb[3]) - max(sb[0], bb[0]) > 1e-4
                        and min(sb[4], bb[4]) - max(sb[1], bb[1]) > 1e-4
                        and min(sb[5], bb[5]) - max(sb[2], bb[2]) > 1e-4):
                    errors.append(f"TIGHT-MODE SILL COLLISION {s['wall']} c={s['c']} vs {by_course[c][idx_b]['wall']} c={c}")
    for fr in frames:
        fx_c = (fr["x0"] + fr["dx"] * 0.5 - cx_mid) * tight_xy + cx_mid
        fy_c = (fr["y0"] + fr["dy"] * 0.5 - cy_mid) * tight_xy + cy_mid
        fz0 = course_top_h(fr["c"] - 1, 4.15, 7.65, 0.95) + SILL_THICKNESS + 0.15
        fb = (fx_c - fr["dx"] * 0.5, fy_c - fr["dy"] * 0.5, fz0, fx_c + fr["dx"] * 0.5, fy_c + fr["dy"] * 0.5, fz0 + fr["dz"])
        for c in range(fr["c"], fr["c"] + 5):
            for idx_b, bb in enumerate(tight_boxes_by_c.get(c, ())):
                if by_course[c][idx_b]["wall"] != fr["wall"]:
                    continue
                if (min(fb[3], bb[3]) - max(fb[0], bb[0]) > 1e-4
                        and min(fb[4], bb[4]) - max(fb[1], bb[1]) > 1e-4
                        and min(fb[5], bb[5]) - max(fb[2], bb[2]) > 1e-4):
                    errors.append(f"TIGHT-MODE FRAME COLLISION {fr['wall']} c={c} k={fr['k']}")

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
        "min_transition_support_pct": round(min_transition_support * 100.0, 1),
        "min_joint_stagger_mm": round(min_joint_stagger, 3),
        "lintel_bricks_wire_verified": lintel_wire_verified,
        "window_clear_w_mm": clear_open_w,
        "window_rough_h_mm": rough_open_h,
        "window_net_h_mm": net_open_h,
        "windows_verified": len(frames),
        "foundation_height_mm": round(course_top_h(NUM_FOUNDATION_COURSES), 2),
        "foundation_ledge_mm": round(FOUNDATION_LEDGE, 2),
    }


def summarize(bricks, wires, sills):
    stats = {}
    for p in ("foundation", "main", "interior"):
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

    # Combined Liter A (4-course flat foundation + 16-course on-edge main walls)
    ab = [b for b in bricks if b["part"] in ("foundation", "main")]
    ac = Counter(b["type"] for b in ab)
    a_raw = ac["F"] + math.ceil(ac["H"] / 2) + ac["T"]
    stats["liter_a_total"] = {
        "total_pieces": len(ab),
        "F": ac["F"], "H": ac["H"], "T": ac["T"],
        "raw_bricks": a_raw,
        "raw_with_10pct_reserve": math.ceil(a_raw * 1.10),
    }

    # Combined All (Liter A + 4 interior stiffening cross-walls)
    allc = Counter(b["type"] for b in bricks)
    all_raw = allc["F"] + math.ceil(allc["H"] / 2) + allc["T"]
    stats["all_with_interior"] = {
        "total_pieces": len(bricks),
        "F": allc["F"], "H": allc["H"], "T": allc["T"],
        "raw_bricks": all_raw,
        "raw_with_10pct_reserve": math.ceil(all_raw * 1.10),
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


def export_obj(bricks, wires, sills, model_dims, out_path):
    """Export 3D brick-by-brick + copper wire belts + windowsills OBJ model in millimeters (Y-up)."""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("# Historic School No. 1, Ershov (1939) — Flat-Laid Foundation + On-Edge Walls Gypsum Brick Shell\n")
        f.write(
            f"# Brick: 16x7.5x4 mm | Scale 1:61 ({model_dims['length_A']} x {model_dims['width_max']} x {model_dims['height']} mm)\n"
        )
        f.write(
            f"# Foundation: Courses 1-{NUM_FOUNDATION_COURSES} FLAT-LAID (7.5 mm wide x 4.0 mm tall, "
            f"{course_top_h(NUM_FOUNDATION_COURSES):.2f} mm plinth, +1.75 mm exterior ledge)\n"
        )
        f.write(
            f"# Walls: Courses {NUM_FOUNDATION_COURSES+1}-{NUM_COURSES} ON-EDGE (4.0 mm wide x 7.5 mm tall) | "
            f"Windows: 25.5 x 35.5 mm clear + 3.0 mm sills + 4 twin Ø1mm copper wire belts\n"
        )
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
            orient = "flat" if b["flat"] else "onedge"
            by_group[(b["part"], orient, b["c"])].append(b)
        for (part, orient, c), blist in sorted(by_group.items(), key=lambda item: (item[0][2], item[0][0])):
            f.write(f"\ng {part}_{orient}_Course_{c:02d}\n")
            for b in blist:
                write_box(
                    b["x0"], b["z0"], b["y0"],
                    b["x0"] + b["dx"], b["z0"] + b["dz"], b["y0"] + b["dy"]
                )

        # Export twin Ø1.0 mm copper wire belts as clean square-section 1x1 mm wire rails
        wires_by_belt = defaultdict(list)
        for w in wires:
            wires_by_belt[(w["part"], w["belt_c"])].append(w)
        for (part, bc), wlist in sorted(wires_by_belt.items(), key=lambda item: (item[0][1], item[0][0])):
            f.write(f"\ng copper_wire_1mm_{part}_Belt_{bc:02d}\n")
            for w in wlist:
                r = w["r"]
                wx0, wx1 = min(w["x0"], w["x1"]), max(w["x0"], w["x1"])
                wy0, wy1 = min(w["y0"], w["y1"]), max(w["y0"], w["y1"])
                write_box(wx0 - r, w["z"] - r, wy0 - r, wx1 + r, w["z"] + r, wy1 + r)

        # Export 3.0 mm windowsills
        f.write("\ng windowsills_3mm\n")
        for s in sills:
            write_box(
                s["x0"], s["z0"], s["y0"],
                s["x0"] + s["dx"], s["z0"] + s["dz"], s["y0"] + s["dy"]
            )


def export_1to1_a4_pdf(bricks, stats, model_dims, out_path):
    """
    Generate exact 1:1 millimeter-scale 8-sheet (2 rows x 4 columns) A4 Landscape tiled PDF template
    for the flat-laid 7.5 mm foundation build (1020.3 x 372.9 mm):
    - Row A (West, X = 0..189 mm): Sheets A1..A4
    - Row B (East, X = 189..378 mm): Sheets B1..B4
    - Draws Course 1 flat-laid foundation bricks (7.5 mm wide, stone blue-gray)
      + centered dashed outline of the 4.0 mm on-edge walls rising above on Course 5+ (+1.75 mm ledge on each side!)
      + optional flat-laid interior cross-walls (dashed blue) at exact 1:1 mm scale!
    - Includes 100.0 mm calibration bar and blue registration crosshairs on every sheet.
    """
    import pymupdf

    MM_TO_PT = 72.0 / 25.4
    PAGE_W_MM = 297.0
    PAGE_H_MM = 210.0

    # 4 Y-columns (total Y = 0..1020.3 mm -> cut lines at 260, 520, 780 mm)
    y_cols = [
        (1, "Север (СЗ крыло)",        -6.0, 260.0, None,  260.0),
        (2, "Центр-Север (Ризалит)",   260.0, 520.0, 260.0, 520.0),
        (3, "Центр-Юг (Спортзал)",     520.0, 780.0, 520.0, 780.0),
        (4, "Юг (Главный вход)",       780.0, 1034.0, 780.0, None),
    ]
    # 2 X-rows (total X = 0..372.9 mm -> horizontal cut line at X = 189.0 mm)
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

    # Precompute 4.0 mm on-edge wall footprints (Course 5 reference overlay centered on 7.5 mm plinth)
    wall_overlay_rects = []
    for wid, _, d, fix_g, s0_g, s1_g, *_ in LITER_A_WALLS:
        c_fix = grid_center(fix_g)
        c_s0 = grid_center(s0_g)
        c_s1 = grid_center(s1_g - 1)
        if d == "H":
            wall_overlay_rects.append((c_s0 - BRICK_H / 2.0, c_fix - BRICK_H / 2.0, c_s1 + BRICK_H / 2.0, c_fix + BRICK_H / 2.0))
        else:
            wall_overlay_rects.append((c_fix - BRICK_H / 2.0, c_s0 - BRICK_H / 2.0, c_fix + BRICK_H / 2.0, c_s1 + BRICK_H / 2.0))

    doc = pymupdf.open()
    total_sheets = len(x_rows) * len(y_cols)
    sheet_num = 0

    for row_id, row_lbl, x_min, x_max, x_cut_top, x_cut_bot in x_rows:
        for col_idx, col_lbl, y_min, y_max, y_cut_l, y_cut_r in y_cols:
            sheet_num += 1
            page = doc.new_page(width=PAGE_W_MM * MM_TO_PT, height=PAGE_H_MM * MM_TO_PT)
            shape = page.new_shape()

            span_y = y_max - y_min
            margin_x = (PAGE_W_MM - span_y) / 2.0
            margin_y = 13.0

            def pt(ym, xm):
                return pymupdf.Point((margin_x + (ym - y_min)) * MM_TO_PT, (margin_y + (xm - x_min)) * MM_TO_PT)

            # Light 16.6 mm (1 full brick + 0.6 mm PVA seam = 1 m real) reference grid
            gy0 = max(0.0, y_min)
            gy1 = min(model_dims["length_A"], y_max)
            gx0 = max(0.0, x_min)
            gx1 = min(model_dims["width_max"], x_max)
            gy = math.ceil(gy0 / 16.6) * 16.6
            while gy <= gy1 + 1e-6:
                shape.draw_line(pt(gy, gx0), pt(gy, gx1))
                gy += 16.6
            gx = math.ceil(gx0 / 16.6) * 16.6
            while gx <= gx1 + 1e-6:
                shape.draw_line(pt(gy0, gx), pt(gy1, gx))
                gx += 16.6
            shape.finish(color=(0.90, 0.90, 0.90), width=0.28, closePath=False)

            # Registration cut/tape lines + crosshairs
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

            # 1. Draw Course 1 flat-laid foundation bricks (7.5 mm wide!) clipped to this tile
            for b in c1_bricks:
                bx0, by0 = b["x0"], b["y0"]
                bx1, by1 = bx0 + b["dx"], by0 + b["dy"]
                if by1 < y_min or by0 > y_max or bx1 < x_min or bx0 > x_max:
                    continue
                cy0, cy1 = max(by0, y_min), min(by1, y_max)
                cx0, cx1 = max(bx0, x_min), min(bx1, x_max)
                rect = pymupdf.Rect(pt(cy0, cx0), pt(cy1, cx1))
                if b["part"] == "foundation":
                    fill = (0.80, 0.87, 0.94)   # cool stone blue-gray for 7.5 mm flat-laid plinth
                    stroke = (0.14, 0.27, 0.46)
                    w = 0.72
                    dash = None
                else:
                    fill = (0.91, 0.94, 0.98)
                    stroke = (0.35, 0.48, 0.68)
                    w = 0.50
                    dash = "[2 2] 0"
                shape.draw_rect(rect)
                shape.finish(color=stroke, fill=fill, width=w, dashes=dash)

            # 2. Subtle warm dashed reference outline of the 4.0 mm on-edge walls rising above (Course 5+)
            for rx0, ry0, rx1, ry1 in wall_overlay_rects:
                if ry1 < y_min or ry0 > y_max or rx1 < x_min or rx0 > x_max:
                    continue
                cy0, cy1 = max(ry0, y_min), min(ry1, y_max)
                cx0, cx1 = max(rx0, x_min), min(rx1, x_max)
                shape.draw_rect(pymupdf.Rect(pt(cy0, cx0), pt(cy1, cx1)))
                shape.finish(color=(0.62, 0.32, 0.12), width=0.52, dashes="[3 2] 0")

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
                f"Школа №1 г. Ершов (1939) · Фундамент ПЛАШМЯ 4×4 мм (7.5 мм) + Стены НА РЕБРО (1:61) | "
                f"ЛИСТ {row_id}{col_idx} ({sheet_num}/{total_sheets}) — {row_lbl} · {col_lbl}",
                fontsize=7.3, fontname=fname, color=(0.1, 0.1, 0.12)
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

            # Legend box on Sheet B4 (empty southeast yard area, X = 330..375 mm, Y = 810..1020 mm)
            if row_id == "B" and col_idx == 4:
                lx_mm = 810.0
                page.insert_text(pt(lx_mm, 336.0), "УСЛОВНЫЕ ОБОЗНАЧЕНИЯ (Ряд 1, 1:1):", fontsize=7.6, fontname=fname, color=(0.1, 0.1, 0.1))
                page.insert_text(pt(lx_mm, 342.0), "• Синий контур — Фундамент ПЛАШМЯ 7.5 мм (Ряды 1–4, h=16.8 мм)", fontsize=6.6, fontname=fname, color=(0.14, 0.27, 0.46))
                page.insert_text(pt(lx_mm, 347.5), "• Оранж. пунктир — Ось стен НА РЕБРО 4.0 мм (Ряды 5–20, уступ ±1.75 мм)", fontsize=6.6, fontname=fname, color=(0.62, 0.32, 0.12))
                page.insert_text(pt(lx_mm, 353.0), "• Голубой пунктир — Внутр. перегородки плашмя (опц.)", fontsize=6.6, fontname=fname, color=(0.30, 0.45, 0.65))
                page.insert_text(
                    pt(lx_mm, 359.5),
                    f"Габарит: {model_dims['length_A']} × {model_dims['width_max']} × {model_dims['height']} мм | ПВХ 10 мм: мин. 114×48 см",
                    fontsize=6.6, fontname=fname, color=(0.1, 0.25, 0.48)
                )
                page.insert_text(pt(lx_mm, 365.0), "Ряд 1 к пластику: P80 + полимерный клей / Титан! Ряды 2–20: ПВА Столяр + медь Ø1 мм", fontsize=6.4, fontname=fname, color=(0.72, 0.15, 0.10))
                page.insert_text(
                    pt(lx_mm, 370.5),
                    f"Кирпичи (Литер А): {stats['liter_a_total']['raw_bricks']} шт (+10% = {stats['liter_a_total']['raw_with_10pct_reserve']}) | Медь Ø1 мм: {stats['copper_wire']['main_with_15pct_m']} м",
                    fontsize=6.6, fontname=fname, color=(0.15, 0.42, 0.25)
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

    print("=== FLAT FOUNDATION (4 COURSES) + ON-EDGE WALLS (16 COURSES) VALIDATION RESULT ===")
    if errors:
        print(f"FAILED with {len(errors)} errors!")
        for e in errors[:30]:
            print("  ERROR:", e)
        raise SystemExit(1)
    else:
        print(
            f"ALL 8 CHECK SUITES PASSED! 0 collisions, 0 floating/unbalanced bricks, "
            f"Courses 1-{NUM_FOUNDATION_COURSES} 100% FLAT (7.5x4.0 mm, plinth h={metrics['foundation_height_mm']} mm, ledge=±{metrics['foundation_ledge_mm']} mm), "
            f"Courses {NUM_FOUNDATION_COURSES+1}-{NUM_COURSES} 100% ON-EDGE (4.0x7.5 mm), "
            f"min support = {metrics['min_support_pct']}% (transition c4->c5 min = {metrics['min_transition_support_pct']}%), "
            f"min joint stagger = {metrics['min_joint_stagger_mm']} mm across all {NUM_COURSES-1} transitions & 16 walls, "
            f"{metrics['lintel_bricks_wire_verified']} lintel bricks verified on twin Ø1mm copper wires, "
            f"12/12 corners locked, alternating & flat-corner bonded (>=3mm lap), "
            f"all {metrics['windows_verified']}/94 windows verified ({metrics['window_clear_w_mm']} x {metrics['window_net_h_mm']} mm for 25x35 mm frames)!"
        )

    print("\n=== BILL OF MATERIALS (FLAT FOUNDATION + ON-EDGE WALLS, SCALE 1:61) ===")
    for p in ("foundation", "main", "liter_a_total", "interior", "all_with_interior"):
        s = stats[p]
        print(
            f"  {p:18s}: {s['total_pieces']:4d} pieces "
            f"(F={s['F']:4d}, H={s['H']:3d}, T={s['T']:3d}) -> {s['raw_bricks']:4d} raw (+10% = {s['raw_with_10pct_reserve']})"
        )
    cw = stats["copper_wire"]
    print(
        f"  copper_wire       : Ø{cw['diam_mm']} mm twin rails x {cw['num_belts']} belts -> "
        f"Liter A = {cw['main_net_m']} m (+15% = {cw['main_with_15pct_m']} m) | "
        f"with interior = {cw['all_with_15pct_m']} m"
    )
    print(f"  windowsills       : {stats['windowsills']['count']} pcs ({stats['windowsills']['size_mm']} mm)")

    out_dir = os.path.dirname(os.path.abspath(__file__))

    # part_idx: 0 = main on-edge wall, 1 = flat foundation (exterior), 2 = interior (flat c1-4 + on-edge c5-20)
    part_map = {"main": 0, "foundation": 1, "interior": 2}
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
            c_fix = grid_center(fix_g)
            wall_min = c_fix - BRICK_H / 2.0
            for k, otype in active_typed_openings(w, c):
                oa, ob = opening_q_span(k)
                open_start_mm = onedge_q_to_mm(oa) - JOINT_H
                if d == "H":
                    ox0 = round(open_start_mm, 2)
                    oy0 = round(wall_min, 2)
                    odx, ody = clear_open_w, BRICK_H
                else:
                    ox0 = round(wall_min, 2)
                    oy0 = round(open_start_mm, 2)
                    odx, ody = BRICK_H, clear_open_w
                olist.append([pidx, wid, 1 if otype == "door" else 0, ox0, oy0, odx, ody])
        openings_by_course[str(c)] = olist

    wall_meta = {}
    for w in LITER_A_WALLS:
        wall_meta[w[0]] = {"label": w[1], "dir": w[2], "part": 0}
    for iw in INTERIOR_WALLS:
        wall_meta[iw[0]] = {"label": iw[1], "dir": iw[2], "part": 2}

    course_notes = [
        {"c": 1, "flat": True, "belt_after": False, "stage": "Фундамент плашмя 1/4 (7.5 мм)",
         "title": "Ряд 1 — Старт фундамента ПЛАШМЯ (ширина 7.5 мм, высота 4.0 мм)",
         "desc": "Клеим к зашкуренной P80 пластиковой платформе (вспененный ПВХ 10 мм или АКП 4 мм) на полимерный клей / «Титан Wild» / эпоксидку (НЕ на голый ПВА!). Кирпичи кладём ПЛАШМЯ (16×7.5×4 мм): площадь контакта с платформой почти в 2 раза больше, чем на ребро, кирпич стоит намертво и не заваливается! Горизонтальные стены (W1–W6) запирают все 12 углов."},
        {"c": 2, "flat": True, "belt_after": False, "stage": "Фундамент плашмя 2/4 (перевязка)",
         "title": "Ряд 2 — Фундамент ПЛАШМЯ (высота 8.3 мм, замок всех 12 углов)",
         "desc": "Со 2-го ряда переходим на любимый ПВА Столяр (чистый контакт гипс–гипс!). Вертикальные стены (W7–W12) перевязывают все 12 углов с нахлёстом не менее 3.6–7.7 мм, а все вертикальные швы смещены минимум на 4.15 мм."},
        {"c": 3, "flat": True, "belt_after": False, "stage": "Фундамент плашмя 3/4 (цоколь)",
         "title": "Ряд 3 — Фундамент ПЛАШМЯ (высота 12.5 мм, второй цикл перевязки)",
         "desc": "Третий плоский ряд цоколя (снова горизонтальные стены запирают углы). Вырисовывается классическая горизонтальная расшивка кирпичного цоколя сталинской школы 1939 года!"},
        {"c": 4, "flat": True, "belt_after": True, "stage": "Верх фундамента 4/4 + МЕДЬ #1",
         "title": "Ряд 4 — Верх плоского фундамента (16.8 мм ≈ 1.0 м в реале) + 🟠 АРМОПОЯС №1 (медь Ø1 мм)",
         "desc": "Завершаем монолитный 4-рядный фундамент плашмя (ширина 7.5 мм, высота 16.75 мм — идеальная пропорция 1-метрового цоколя в масштабе 1:61!). Дайте ПВА схватиться 20 мин, затем строго по центру 7.5-мм цоколя уложите 🟠 АРМОПОЯС №1 из ДВУХ параллельных жил медной проволоки Ø1 мм (на расстоянии 2 мм друг от друга) в пасту ПВА+гипс — на широкой 7.5-мм полке делать это максимально удобно!"},
        {"c": 5, "flat": False, "belt_after": False, "stage": "Подоконный ряд 1-го эт. (двери)",
         "title": "Ряд 5 — Переход на кладку НА РЕБРО (4.0 мм) + открытие 2 наружных дверей",
         "desc": "Ставим кирпичи НА РЕБРО (толщина стены 4.0 мм, высота 7.5 мм) строго по центру плоского фундамента поверх медного пояса №1! Снаружи по всему периметру образуется аккуратный классический цокольный уступ +1.75 мм (≈ 11 см в реале!), а внутри — такая же полка +1.75 мм! Открываются 2 наружные двери (главный южный вход W2 и вход спортзала W12) шириной 25.5 мм."},
        {"c": 6, "flat": False, "belt_after": False, "stage": "Окна 1-го эт. (1/5) + Подоконники",
         "title": "Ряд 6 — Старт окон 1-го этажа (1 из 5) + подоконники 3 мм под окна 3.5×2.5 см",
         "desc": "Открываются все 45 окон 1-го этажа строго по БТИ! Ширина каждого проёма — ровно 25.5 мм (под ваши окна 2.5 см с зазором 0.25 мм на сторону). На дно каждого оконного проёма кладётся полоска-подоконник 25.5×6×3 мм из 3-мм ПВХ — она формирует чистую высоту проёма ровно 35.5 мм под ваши окна 3.5 см!"},
        {"c": 7, "flat": False, "belt_after": False, "stage": "Окна 1-го эт. (2/5)",
         "title": "Ряд 7 — Простенки 1-го этажа (2 из 5, перевязка швов)",
         "desc": "Поднимаем простенки 1-го этажа на ребро со строгим смещением всех вертикальных швов минимум на 4.15 мм. Вставляйте временный шаблон-калибр шириной ровно 25.5 мм в проёмы при склейке!"},
        {"c": 8, "flat": False, "belt_after": False, "stage": "Окна 1-го эт. (3/5)",
         "title": "Ряд 8 — Середина окон 1-го этажа (3 из 5)",
         "desc": "Третий ряд окон 1-го этажа (высота 48.8 мм). Контролируйте вертикальность длинного западного фасада W9 (73 см) маленьким угольником 90° каждые 15–20 см."},
        {"c": 9, "flat": False, "belt_after": False, "stage": "Окна 1-го эт. (4/5)",
         "title": "Ряд 9 — Простенки 1-го этажа (4 из 5)",
         "desc": "Четвёртый ряд окон 1-го этажа (высота 56.5 мм). Следите, чтобы узкие простенки-половинки (7.7 мм) между тройными классными окнами стояли строго вертикально."},
        {"c": 10, "flat": False, "belt_after": True, "stage": "Окна 1-го эт. (5/5) + МЕДЬ #2!",
         "title": "Ряд 10 — Верх окон 1-го эт. (5 из 5) + 🟠 АРМОПОЯС-ПЕРЕМЫЧКА №2 (ОБЯЗАТЕЛЬНО!)",
         "desc": "Завершаем 5-й ряд проёмов 1-го этажа (черновой проём 38.75 мм, чистый с подоконником 3 мм — ровно 35.5×25.5 мм под окна 3.5×2.5 см!). Дайте ПВА схватиться 20–30 мин, затем уложите по всему периметру 🟠 АРМОПОЯС №2: ДВЕ параллельные медные проволоки Ø1 мм с загибом 90° на всех 12 углах! Именно медь несёт кладку над 25.5-мм проёмами!"},
        {"c": 11, "flat": False, "belt_after": False, "stage": "Перемычки 1-го эт. (на меди)",
         "title": "Ряд 11 — ПЕРЕМЫЧКИ 1-го этажа поверх двойной медной проволоки Ø1 мм",
         "desc": "Сплошной ряд кладки на ребро по всему периметру! Над всеми 47 проёмами (25.5 мм) кирпичи ложатся на две параллельные рельсы медной проволоки Ø1 мм с пастой ПВА+гипс — без провисания и без качания. Стыки специально разнесены вразбежку с краями простенков!"},
        {"c": 12, "flat": False, "belt_after": True, "stage": "Междуэтажный пояс + МЕДЬ #3",
         "title": "Ряд 12 — Междуэтажное перекрытие + 🟠 АРМОПОЯС №3 (жёсткость метровой стены)",
         "desc": "Сплошной обвязочный ряд между этажами (высота 80.8 мм). Поверх ряда укладываем 🟠 АРМОПОЯС №3 из двойной медной проволоки Ø1 мм — он намертво стягивает метровую 4-мм коробку на середине высоты перед началом 2-го этажа!"},
        {"c": 13, "flat": False, "belt_after": False, "stage": "Подоконный ряд 2-го этажа",
         "title": "Ряд 13 — Сплошной подоконный ряд 2-го этажа (высота 89.5 мм)",
         "desc": "Сплошной наружный ряд, задающий идеально ровный горизонт подоконников 2-го этажа (если включены внутренние перегородки — в них открываются коридорные проходы 2-го этажа)."},
        {"c": 14, "flat": False, "belt_after": False, "stage": "Окна 2-го эт. (1/5) + Подоконники",
         "title": "Ряд 14 — Старт окон 2-го этажа (1 из 5, 49 окон БТИ) + подоконники 3 мм",
         "desc": "Открываются все 49 окон 2-го этажа строго по БТИ (15 окон на главном западном фасаде, 2 на СЗ-крыле, окна над южным входом и дверью спортзала). В каждый проём кладём 3-мм подоконник 25.5×6 мм — чистая высота под ваши окна 3.5×2.5 см снова ровно 35.5×25.5 мм!"},
        {"c": 15, "flat": False, "belt_after": False, "stage": "Окна 2-го эт. (2/5)",
         "title": "Ряд 15 — Простенки 2-го этажа (2 из 5)",
         "desc": "Второй ряд простенков 2-го этажа (высота 105.0 мм). Пользуйтесь калибром 25.5 мм и угольником."},
        {"c": 16, "flat": False, "belt_after": False, "stage": "Окна 2-го эт. (3/5)",
         "title": "Ряд 16 — Середина окон 2-го этажа (3 из 5)",
         "desc": "Середина окон 2-го этажа (высота 112.8 мм). Все вертикальные швы смещены минимум на 4.15 мм."},
        {"c": 17, "flat": False, "belt_after": False, "stage": "Окна 2-го эт. (4/5)",
         "title": "Ряд 17 — Простенки 2-го этажа (4 из 5)",
         "desc": "Четвёртый ряд окон 2-го этажа (высота 120.5 мм)."},
        {"c": 18, "flat": False, "belt_after": True, "stage": "Окна 2-го эт. (5/5) + МЕДЬ #4!",
         "title": "Ряд 18 — Верх окон 2-го эт. (5 из 5) + 🟠 АРМОПОЯС-ПЕРЕМЫЧКА №4 (ОБЯЗАТЕЛЬНО!)",
         "desc": "Завершаем 5-й ряд окон 2-го этажа! После высыхания (20–30 мин) укладываем финальный 🟠 АРМОПОЯС №4 из двойной медной проволоки Ø1 мм по всему периметру (с загибом на всех 12 углах) — он несёт верхние перемычки над всеми 49 окнами и создаёт жёсткий венец под крышу!"},
        {"c": 19, "flat": False, "belt_after": False, "stage": "Перемычки 2-го эт. (на меди)",
         "title": "Ряд 19 — ПЕРЕМЫЧКИ 2-го этажа поверх двойной медной проволоки Ø1 мм",
         "desc": "Перекрываем все 49 окон 2-го этажа сплошным рядом на ребро поверх медного армопояса №4 (высота 137.0 мм)."},
        {"c": 20, "flat": False, "belt_after": False, "stage": "Карнизный пояс под крышу",
         "title": "Ряд 20 — Финальный карнизный пояс под крышу (14.5 см, точный масштаб 1:61!)",
         "desc": "Завершающий сплошной ряд на ребро связывает верх коробки в идеально ровный контур на высоте 144.8 мм (14.5 см — точный масштаб 1:61 по длине, ширине и высоте к реальным 8.8 м школы 1939 г.!). Готово к установке окон 3.5×2.5 см и съёмной крыши!"},
    ]

    ext_bricks = [b for b in bricks if b["part"] in ("foundation", "main")]
    main_bricks = [b for b in bricks if b["part"] == "main"]
    model_wid = round(max(b["x0"] + b["dx"] for b in ext_bricks), 2)          # 372.90 mm (with flat plinth!)
    model_len = round(max(b["y0"] + b["dy"] for b in ext_bricks), 2)          # 1020.30 mm (with flat plinth!)
    main_wid = round(max(b["x0"] + b["dx"] for b in main_bricks) - min(b["x0"] for b in main_bricks), 2)   # 369.20 mm
    main_len = round(max(b["y0"] + b["dy"] for b in main_bricks) - min(b["y0"] for b in main_bricks), 2)   # 1016.60 mm
    h_pva = round(course_top_h(NUM_COURSES, PITCH_FLAT, PITCH_VERT, WIRE_BELT_EXTRA), 1)   # 144.8 mm
    h_tight = round(course_top_h(NUM_COURSES, 4.15, 7.65, 0.95), 1)                        # 142.7 mm

    model_mm_pva = {
        "length_A": model_len, "width_max": model_wid,
        "main_length_A": main_len, "main_width_max": main_wid,
        "height": h_pva,
        "foundation_height": round(course_top_h(NUM_FOUNDATION_COURSES, PITCH_FLAT, PITCH_VERT, WIRE_BELT_EXTRA), 2),
        "pitch_flat": PITCH_FLAT, "pitch_vert": PITCH_VERT, "joint_v": JOINT_V, "wire_extra": WIRE_BELT_EXTRA,
        "xy_scale": 1.0,
        "scale": "1:61"
    }
    model_mm_pva_tight = {
        "length_A": round(model_len * 0.992, 1), "width_max": round(model_wid * 0.992, 1),
        "main_length_A": round(main_len * 0.992, 1), "main_width_max": round(main_wid * 0.992, 1),
        "height": h_tight,
        "foundation_height": round(course_top_h(NUM_FOUNDATION_COURSES, 4.15, 7.65, 0.95), 2),
        "pitch_flat": 4.15, "pitch_vert": 7.65, "joint_v": 0.15, "wire_extra": 0.95,
        "xy_scale": 0.992,
        "scale": "1:61"
    }

    model_data = {
        "meta": {
            "variant": "flat_plinth_onedge_walls_1to61",
            "school": "МОУ СОШ № 1 г. Ершова (старое здание, 1939 г.) — Фундамент плашмя + Стены на ребро",
            "address": "Саратовская обл., г. Ершов, ул. XXII съезда партии, д. 23",
            "real_dims_m": {
                "length_A": 62.5, "width_max": 22.85, "width_wings": 16.0,
                "width_spine": 11.2, "height_eaves": 8.8,
                "area_1f": 679.1, "area_2f": 672.3, "area_total": 1351.4,
                "corridor_len": 47.9
            },
            "brick_mm": {
                "L": BRICK_L, "W_wall": BRICK_H, "H_course": BRICK_W,
                "W_found": BRICK_W, "H_found_course": BRICK_H,
                "joint_h": JOINT_H, "joint_v": JOINT_V,
                "Q_unit": Q_UNIT, "pitch_flat": PITCH_FLAT, "pitch_vert": PITCH_VERT,
                "wire_diam": WIRE_DIAM, "wire_bed_gap": WIRE_BED_GAP,
                "wire_belt_extra": WIRE_BELT_EXTRA,
                "foundation_width": BRICK_W,                                      # 7.50 mm
                "foundation_ledge": FOUNDATION_LEDGE,                             # 1.75 mm (symmetrical!)
                "foundation_height": metrics["foundation_height_mm"],             # 16.75 mm
                "half_L": round(2 * Q_UNIT - JOINT_H, 2),                         # 7.70 mm
                "three_quarter_L": round(3 * Q_UNIT - JOINT_H, 2),                # 11.85 mm
                "opening_W": clear_open_w,                                        # 25.50 mm
                "opening_H_rough": metrics["window_rough_h_mm"],                  # 38.75 mm
                "sill_H": SILL_THICKNESS,                                         # 3.00 mm
                "opening_H_net": metrics["window_net_h_mm"],                      # 35.50 mm
                "user_window_mm": "25.0 x 35.0",
            },
            "model_mm_pva": model_mm_pva,
            "model_mm_pva_tight": model_mm_pva_tight,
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
    export_obj(bricks, wires, sills, model_mm_pva, obj_path)

    pdf_path = os.path.join(out_dir, "base_template_1to1_A4.pdf")
    export_1to1_a4_pdf(bricks, stats, model_mm_pva, pdf_path)

    print("\nExported flat-foundation + on-edge assets:")
    for p in (json_path, js_path, obj_path, pdf_path):
        print(f"  {os.path.basename(p):40s} ({os.path.getsize(p):,} bytes)")


if __name__ == "__main__":
    main()
