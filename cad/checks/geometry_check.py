"""Geometry acceptance for rc-hovercraft (Hawkridge design rules, docs/design-rules.md). Re-runnable:

    cd cad && ../../../.tools/cq-venv/bin/python export.py && ../../../.tools/cq-venv/bin/python checks/geometry_check.py

Checks
 1. every STL in out/stl is manifold (vertices welded by exact position, every edge shared by exactly two
    triangles, consistent orientation, no degenerate triangles), its bbox equals the CAD part's (0.01 mm), it fits
    the 220 x 220 mm bed
 1b print pose: per STL the bed contact is the intended face and every downward facet above z 0.05 is a bridge
    <= 15 mm or a ledge <= 2 mm off a supported edge (rule 4)
 2. assembly interference (rudder centred): pairwise intersection volume of every part pair whose boxes touch;
    overlaps only where declared (inserts, threads, props on shafts, self-tappers)
 3. every screw has a hole on each listed part whose axis lies <= 0.05 mm from the screw axis
 4. travel: the rudder group sampled over the firmware range (+-RUD_RANGE, 1 deg) keeps >= MOVE_CLR from every
    static part; each prop envelope at PROP_D_MAX keeps >= TIP_CLR_MIN from its duct and grille
 5. port access and plug room: USB-C plug bodies and Dupont housings touch no other part (rule 3)
 6. tool access: every screw head has a straight driver/key path >= 40 mm against the parts present at its guide
    step (rule 2)
 7. layout: footprint, all-up mass, centre of mass vs cushion centroid, cushion pressure and lift margin from the
    maker's thrust table, current at the throttle caps vs the fuse and BMS, servo window, grille openings
Writes checks/results.json (or results-mutation-<m>.json). Exit code 1 on any failure.
MUTATE=hole|overlap|prop|rudder|order|port|pose|lift breaks the design on purpose; the check must then FAIL.
"""
import itertools
import json
import math
import os
import struct
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.dirname(HERE)
sys.path.insert(0, CAD)
os.chdir(CAD)

import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
import cadquery as cq  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Surface  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
import params  # noqa: E402

MUT = os.environ.get("MUTATE", "")
if MUT == "hole":           # lift-duct ear inserts 0.1 mm off their hull holes
    params.DUCT_EAR_DX = 0.1
if MUT == "overlap":        # battery pushed 0.5 mm into its ribs
    params.BATT_DROP = 0.5
if MUT == "prop":           # a 132 mm prop: tip clearance 0.5 mm
    params.PROP_D_MAX = 132.0
if MUT == "rudder":         # rudder axis 7 mm forward: servo and foot run into the thrust duct
    params.RUD_X = params.RUD_X + 7.0
if MUT == "order":          # seam bolts driven after the electronics are in (tool access)
    params.TOOL_ORDER = "late"
if MUT == "port":           # ESP32 10 mm aft: the USB-C plug path runs into the seam flange and nut
    params.ESP_USB_X = params.ESP_USB_X - 10.0
if MUT == "pose":           # lift-duct ears lifted 2 mm off the bed: unsupported downward faces
    params.EAR_Z0 = 2.0
if MUT == "lift":           # a 160 g pack: over the mass limit, lift margin gone
    params.MASS = dict(params.MASS, battery=160.0)
from params import *  # noqa: E402,F401
import assembly  # noqa: E402
import export  # noqa: E402
import bought as B  # noqa: E402
import parts as PT  # noqa: E402

TOL_BBOX, TOL_AXIS, VOL_EPS = 0.01, 0.05, 1e-3
TOOL_FREE = 40.0
T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


# ---------------------------------------------------------------- STL (same reader as the O6/O10 checks, our own code)
def read_stl(path):
    data = open(path, "rb").read()
    if data[:5] == b"solid" and b"facet" in data[:400]:
        verts = [tuple(float(v) for v in l.split()[1:4]) for l in data.decode().splitlines() if l.split()[:1] == ["vertex"]]
        return [verts[i:i + 3] for i in range(0, len(verts), 3)]
    n = struct.unpack("<I", data[80:84])[0]
    tris = []
    for i in range(n):
        v = struct.unpack("<12f", data[84 + 50 * i:84 + 50 * i + 48])
        tris.append([v[3:6], v[6:9], v[9:12]])
    return tris


def stl_check(path):
    idx, faces = {}, []
    for t in read_stl(path):
        faces.append([idx.setdefault(v, len(idx)) for v in t])
    degenerate = sum(1 for f in faces if len(set(f)) < 3)
    edges = {}
    for f in faces:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            edges.setdefault((min(a, b), max(a, b)), []).append((a, b))
    bad = sum(1 for e in edges.values() if len(e) != 2)
    mis = sum(1 for e in edges.values() if len(e) == 2 and e[0] == e[1])
    xs, ys, zs = zip(*idx.keys())
    bb = [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]
    return dict(triangles=len(faces), non_manifold_edges=bad, misoriented_edges=mis, degenerate=degenerate,
                bbox=[round(v, 4) for v in bb])


# ---- print pose (same classifier as the O6 led-pov-spinning-display check, our own code)
OVERHANG_NZ = -0.72       # a facet is "downward" when its normal points more than ~44 deg below the horizon plane
BED_Z = 0.05
BRIDGE_MAX = 15.0
LEDGE_MAX = 2.0
PRINT_BAD_AREA = 1.0      # mm2 of unsupported downward facets tolerated (tessellation slivers)


def print_check(path):
    tris = np.array(read_stl(path), dtype=float)
    P0, P1, P2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(P1 - P0, P2 - P0)
    A2 = np.linalg.norm(n, axis=1)
    nz = np.where(A2 > 1e-12, n[:, 2] / np.where(A2 > 1e-12, A2, 1.0), 0.0)
    zmax = tris[:, :, 2].max(axis=1)
    area = A2 / 2.0
    bed = (zmax < BED_Z) & (nz < -0.999)
    down = (nz < OVERHANG_NZ) & (zmax >= BED_Z) & (A2 > 1e-12)
    V, inv = np.unique(tris.reshape(-1, 3), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    edges = {}
    for t, f in enumerate(F):
        for a, b, c in ((f[0], f[1], f[2]), (f[1], f[2], f[0]), (f[2], f[0], f[1])):
            edges.setdefault((min(a, b), max(a, b)), []).append((t, c))
    parent = {t: t for t in np.nonzero(down)[0]}

    def find(t):
        while parent[t] != t:
            parent[t] = parent[parent[t]]
            t = parent[t]
        return t
    for e, lst in edges.items():
        ds = [t for t, _ in lst if down[t]]
        for t in ds[1:]:
            ra, rb = find(ds[0]), find(t)
            if ra != rb:
                parent[ra] = rb
    comps = {}
    for t in parent:
        comps.setdefault(find(t), []).append(t)
    regions, bad_total = [], 0.0
    for root, ts in comps.items():
        tset = set(ts)
        sup = []
        for t in ts:
            f = F[t]
            for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
                lst = edges[(min(a, b), max(a, b))]
                if any(o in tset for o, _ in lst if o != t):
                    continue
                ez = (V[a, 2] + V[b, 2]) / 2.0
                others = [c for o, c in lst if o != t]
                if others and min(V[c, 2] for c in others) < ez - 0.01:
                    L = np.linalg.norm(V[b, :2] - V[a, :2])
                    k = max(int(math.ceil(L / 0.25)), 1)
                    s = np.linspace(0.0, 1.0, k + 1)[:, None]
                    sup.append(V[a, :2] * (1 - s) + V[b, :2] * s)
        pts, wts = [], []
        for t in ts:
            a, b, c = tris[t]
            e = [np.linalg.norm(b - c), np.linalg.norm(c - a), np.linalg.norm(a - b)]
            k_ = int(np.argmin(e))
            a, b, c = ((b, a, c), (c, b, a), (a, c, b))[k_]
            m1 = max(int(math.ceil(np.linalg.norm(b - a) / 0.5)), 1)
            m2 = max(int(math.ceil(np.linalg.norm(c - a) / 0.5)), 1)
            uu, ww = np.meshgrid(np.arange(m1 + 1) / m1, np.arange(m2 + 1) / m2)
            msk = (uu + ww) <= 1 + 1e-9
            q = a[None, :2] + uu[msk][:, None] * (b - a)[None, :2] + ww[msk][:, None] * (c - a)[None, :2]
            pts.append(q)
            wts.append(np.full(len(q), area[t] / len(q)))
        Q = np.vstack(pts)
        W = np.concatenate(wts)
        if sup:
            S = np.vstack(sup)
            tree = cKDTree(S)
            d1, i1 = tree.query(Q)
            ok = d1 <= LEDGE_MAX
            for j in np.nonzero(~ok)[0]:
                p = Q[j]
                v1 = S[i1[j]] - p
                cand = tree.query_ball_point(p, BRIDGE_MAX)
                if not cand:
                    continue
                vv = S[cand] - p
                dd = np.linalg.norm(vv, axis=1)
                cosv = (vv @ v1) / np.maximum(dd * d1[j], 1e-9)
                opp = dd[cosv < -0.5]
                if len(opp) and d1[j] + opp.min() <= BRIDGE_MAX:
                    ok[j] = True
            span = float(d1.max())
        else:
            ok = np.zeros(len(Q), bool)
            span = float("inf")
        bad = float(W[~ok].sum())
        bad_total += bad
        zr = tris[ts][:, :, 2]
        regions.append(dict(z=round(float(zr.min()), 2), area_mm2=round(float(area[ts].sum()), 2),
                            x=[round(float(tris[ts][:, :, 0].min()), 1), round(float(tris[ts][:, :, 0].max()), 1)],
                            y=[round(float(tris[ts][:, :, 1].min()), 1), round(float(tris[ts][:, :, 1].max()), 1)],
                            farthest_from_support_mm=round(span, 2) if span != float("inf") else None,
                            unsupported_mm2=round(bad, 2)))
    regions.sort(key=lambda r: (-r["unsupported_mm2"], -r["area_mm2"]))
    return dict(bed_contact_mm2=round(float(area[bed].sum()), 1), downward_mm2=round(float(area[down].sum()), 1),
                regions=len(regions), unsupported_mm2=round(bad_total, 2), worst=regions[:6],
                ok=bool(bad_total <= PRINT_BAD_AREA and area[bed].sum() > 20.0))


# ---------------------------------------------------------------- geometry helpers
def cyl_axes(shape):
    out = []
    for f in shape.Faces():
        if f.geomType() != "CYLINDER":
            continue
        c = BRepAdaptor_Surface(f.wrapped).Cylinder()
        loc, d = c.Location(), c.Axis().Direction()
        out.append(dict(p=(loc.X(), loc.Y(), loc.Z()), d=(d.X(), d.Y(), d.Z()), r=c.Radius()))
    return out


def axis_distance(p0, d0, p1):
    v = [p1[i] - p0[i] for i in range(3)]
    t = sum(v[i] * d0[i] for i in range(3))
    return math.sqrt(sum((v[i] - t * d0[i]) ** 2 for i in range(3)))


def bb_overlap(a, b, m=0.0):
    return not (a.xmax < b.xmin - m or b.xmax < a.xmin - m or a.ymax < b.ymin - m or b.ymax < a.ymin - m or
                a.zmax < b.zmin - m or b.zmax < a.zmin - m)


def inter_vol(a, b):
    try:
        return a.intersect(b).Volume()
    except Exception:  # pragma: no cover
        return float("nan")


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()


def best_hole(axes, p, d, dia):
    cands = [c for c in axes if abs(abs(sum(c["d"][i] * d[i] for i in range(3))) - 1) < 1e-6 and abs(2 * c["r"] - dia) < 1e-3]
    return min((axis_distance(p, d, c["p"]) for c in cands), default=None)


def free_len(top, d, r, bodies, maxlen=60.0, step=0.5):
    """Straight tool shaft of radius r from top along d: free length before it meets one of the bodies."""
    top, d = cq.Vector(*top), cq.Vector(*d)
    for k in range(int(maxlen / step)):
        disc = cq.Solid.makeCylinder(r, step, top + d * (k * step), d)
        db = disc.BoundingBox()
        for nme, s in bodies.items():
            if not bb_overlap(db, s.BoundingBox()):
                continue
            if inter_vol(s, disc) > 1e-4:
                return k * step, nme
    return maxlen, None


def estimate(shape):
    vol, area = shape.Volume(), shape.Area()
    skin = min(vol, area * SKIN_MM)
    v = skin + (vol - skin) * INFILL
    return dict(solid_cm3=round(vol / 1000, 1), est_g=round(v / 1000 * PLA_DENSITY, 1),
                est_min=round(v / FLOW_MM3_S / 60, 0))


PRINT_OF = {"hull_front": "hull-front", "hull_rear": "hull-rear", "lift_duct": "lift-duct",
            "thrust_duct": "thrust-duct", "grille_lift": "intake-grille", "grille_thrust": "intake-grille",
            "rudder": "rudder", "skirt_disc": "skirt-disc"}


def main():
    res, fail = dict(ok=True, mutation=MUT), []
    # ------------------------------------------------------------ 1. STL + 1b print pose
    shapes = export.printed_shapes()
    st, pr = {}, {}
    tmpd = tempfile.mkdtemp(prefix="hover-stl-") if MUT else None
    for fname, r in shapes.items():
        cad_bb = [round(v, 4) for v in export.tight_bbox(r["shape"])]
        path = os.path.join(CAD, "out", "stl", f"{fname}.stl")
        if MUT:      # a self-test checks the mutated parts, never the shipped files
            path = os.path.join(tmpd, f"{fname}.stl")
            export.write_stl(r["shape"], path)
        s = stl_check(path)
        s["cad_bbox"] = cad_bb
        s["bbox_max_dev"] = round(max(abs(a - b) for a, b in zip(s["bbox"], cad_bb)), 5)
        s["fits_bed"] = (cad_bb[3] - cad_bb[0]) <= BED and (cad_bb[4] - cad_bb[1]) <= BED
        s["qty"] = r["qty"]
        s.update(estimate(r["shape"]))
        st[fname] = s
        if s["non_manifold_edges"] or s["misoriented_edges"] or s["degenerate"]:
            fail.append(f"stl {fname} not manifold")
        if s["bbox_max_dev"] > TOL_BBOX:
            fail.append(f"stl {fname} bbox differs from CAD by {s['bbox_max_dev']}")
        if not s["fits_bed"]:
            fail.append(f"stl {fname} does not fit the bed")
        pr[fname] = print_check(path)
        if not pr[fname]["ok"]:
            fail.append(f"print pose {fname}: {pr[fname]['unsupported_mm2']} mm2 unsupported downward facets, "
                        f"bed contact {pr[fname]['bed_contact_mm2']} mm2")
        log("stl", fname, s["non_manifold_edges"], s["bbox_max_dev"], "print", pr[fname]["unsupported_mm2"],
            pr[fname]["bed_contact_mm2"])
    res["stl"] = st
    res["print_pose"] = dict(rule=f"downward facets (nz < {OVERHANG_NZ}) above z {BED_Z} must be bridges <= "
                                  f"{BRIDGE_MAX} mm or ledges <= {LEDGE_MAX} mm; tolerance {PRINT_BAD_AREA} mm2",
                             parts=pr)
    tot_g = sum(v["est_g"] * v["qty"] for v in st.values())
    tot_min = sum(v["est_min"] * v["qty"] for v in st.values())
    res["print_total"] = dict(est_g=round(tot_g, 0), est_h=round(tot_min / 60, 1), prints=sum(v["qty"] for v in st.values()))

    # ------------------------------------------------------------ 2. interference
    P = assembly.parts(0.0)
    res["parts"] = len(P)
    solids = {p["name"]: p["shape"].val() for p in P}
    boxes = {n: s.BoundingBox() for n, s in solids.items()}
    inter, pairs = [], 0
    for a, b in itertools.combinations(sorted(solids), 2):
        if not bb_overlap(boxes[a], boxes[b]):
            continue
        pairs += 1
        v = inter_vol(solids[a], solids[b])
        if v > VOL_EPS or v != v:
            why = assembly.declared(a, b)
            inter.append(dict(a=a, b=b, volume_mm3=round(v, 4), declared=why))
            if not why:
                fail.append(f"interference {a}/{b} {v:.4f}")
    res["interference"] = dict(pairs_checked=pairs, overlaps=inter,
                               undeclared=[f for f in fail if f.startswith("interference")])
    log("interference done", pairs, len(inter))

    # ------------------------------------------------------------ 3. holes
    cache, rows = {}, []
    for s in assembly.screws():
        row = dict(item=s["name"], parts=[])
        for part, dia in s["holes"]:
            if part not in cache:
                cache[part] = cyl_axes(solids[part])
            o = best_hole(cache[part], s["p"], s["d"], dia)
            ok = o is not None and o <= TOL_AXIS
            row["parts"].append(dict(part=part, hole_d=dia, axis_offset=None if o is None else round(o, 5), ok=ok))
            if not ok:
                fail.append(f"hole {s['name']} on {part} d{dia} (offset {o})")
        rows.append(row)
    res["holes"] = rows
    worst = max((p["axis_offset"] if p["axis_offset"] is not None else 99) for r in rows for p in r["parts"])
    res["holes_worst_offset"] = worst
    log("holes done", len(rows), worst)

    # ------------------------------------------------------------ 4. travel: rudder sweep, prop tips
    import fnmatch
    rot_names = [n for n in solids if any(fnmatch.fnmatch(n, p) for p in assembly.ROTATING)]
    static = {n: s for n, s in solids.items() if n not in rot_names}
    sweep = dict(steps=0, min_clear=1e9, worst=None, range_deg=[-RUD_RANGE, RUD_RANGE])
    zone = cq.Workplane("XY").add(cq.Solid.makeCylinder(40.0, 120.0, cq.Vector(RUD_X, 0, 30.0), cq.Vector(0, 0, 1))).val()
    near = [n for n in static if bb_overlap(zone.BoundingBox(), boxes[n], 2.0)]
    sweep["near"] = near
    deg = -RUD_RANGE
    while deg <= RUD_RANGE + 1e-9:
        Pk = {n: s.val() for n, s in assembly.rot_parts(deg).items()}
        sweep["steps"] += 1
        for rn, rs in Pk.items():
            for n in near:
                if assembly.declared(rn, n):
                    continue
                d = dist(rs, static[n])
                if d < sweep["min_clear"]:
                    sweep["min_clear"], sweep["worst"] = round(d, 4), (round(deg, 1), rn, n)
        deg += 1.0
    if sweep["min_clear"] < MOVE_CLR:
        fail.append(f"travel: rudder clearance {sweep['min_clear']} < {MOVE_CLR} at {sweep['worst']}")
    res["rudder_sweep"] = sweep
    log("rudder sweep done", sweep["min_clear"], sweep["worst"])
    tips = {}
    for tag, tf in (("lift", assembly.lift_tf), ("thrust", assembly.thrust_tf)):
        pe = tf(B.prop_envelope(PROP_D_MAX).translate((0, 0, HUB_T))).val()
        tips[tag] = dict(duct=round(dist(pe, solids[f"{tag}_duct"]), 4), grille=round(dist(pe, solids[f"grille_{tag}"]), 4))
        for k, v in tips[tag].items():
            if v < TIP_CLR_MIN:
                fail.append(f"travel: prop {tag} at {PROP_D_MAX} mm is {v} from the {k} (< {TIP_CLR_MIN})")
    res["prop_tips"] = dict(prop_d_max=PROP_D_MAX, clearances=tips)
    log("prop tips", tips)

    # ------------------------------------------------------------ 5. port access / keep-outs
    ko = []
    for name, shape, owners in assembly.keepouts():
        k = shape.val()
        kb = k.BoundingBox()
        hits = []
        for n, s in solids.items():
            if n in owners or not bb_overlap(kb, boxes[n], KEEP_CLR):
                continue
            v = inter_vol(k, s)
            if v > VOL_EPS:
                hits.append((n, round(v, 3)))
        ko.append(dict(name=name, hits=hits))
        if hits:
            fail.append(f"port/keep-out {name} hit by {hits}")
    res["keepouts"] = dict(count=len(ko), blocked=[k for k in ko if k["hits"]], rows=ko)
    log("keep-outs done", len(ko))

    # ------------------------------------------------------------ 6. tool access per guide step
    acc = []
    for scr, step, top, d, r in assembly.tools():
        names = [n for n in assembly.present(step, list(solids)) if n != scr]
        L, hit = free_len(top, d, r, {n: solids[n] for n in names})
        acc.append(dict(screw=scr, step=step, free_mm=L, first_hit=hit))
        if L < TOOL_FREE:
            fail.append(f"tool access {scr} at step '{step}': {L} mm free (hits {hit})")
    res["tool_access"] = dict(rule=f">= {TOOL_FREE} mm straight shaft (r 1.5) from the head", rows=acc,
                              tool_order=params.TOOL_ORDER)
    log("tool access done", min(a["free_mm"] for a in acc))

    # ------------------------------------------------------------ 7. layout and physics
    lay = {}

    def note(key, val, ok, why=""):
        lay[key] = dict(value=val, ok=bool(ok))
        if not ok:
            fail.append(f"layout {key}: {val} {why}")

    allb = cq.Workplane("XY").add([s for s in solids.values()]).val().BoundingBox() if False else None
    xs0 = min(b.xmin for b in boxes.values()); xs1 = max(b.xmax for b in boxes.values())
    ys0 = min(b.ymin for b in boxes.values()); ys1 = max(b.ymax for b in boxes.values())
    fx = max(xs1, HULL_X1 + SKIRT_BULGE) - min(xs0, HULL_X0 - SKIRT_BULGE)
    fy = max(ys1, HULL_W / 2 + SKIRT_BULGE) - min(ys0, -HULL_W / 2 - SKIRT_BULGE)
    note("footprint_mm (x, y) incl. inflated skirt", [round(fx, 1), round(fy, 1)],
         fx <= FOOTPRINT_MAX[0] + 1e-6 and fy <= FOOTPRINT_MAX[1] + 1e-6, f"> {FOOTPRINT_MAX}")
    # mass and centre of mass
    items = []
    for p in P:
        s = solids[p["name"]]
        c = s.Center()
        if p["kind"] == "printed":
            m = st[PRINT_OF[p["name"]]]["est_g"]
        else:
            m = MASS[p["mass"]] if p["mass"] else 0.0
        items.append((p["name"], m, (c.x, c.y, c.z)))
    hull_c = (0.0, 0.0, 5.0)
    items += [("wiring", MASS["wiring"], (-30.0, 0.0, 10.0)), ("skirt", MASS["skirt"], (0.0, 0.0, -5.0)),
              ("strap", MASS["strap"], (BATT_X, 0.0, 15.0))]
    M = sum(m for _, m, _ in items)
    cog = [sum(m * c[i] for _, m, c in items) / M for i in range(3)]
    printed_g = sum(m for n, m, _ in items if n in PRINT_OF)
    note("all_up_mass_g (printed estimate + bought)", [round(M, 1), round(printed_g, 1), round(M - printed_g, 1)],
         M <= MASS_MAX, f"> {MASS_MAX}")
    outline = PT.hull_outline(0, 1).faces("<Z").val()
    A_c = outline.Area() * 1e-6
    oc = outline.Center()
    note("cog_vs_cushion_centroid_mm (dx, dy)", [round(cog[0] - oc.x, 1), round(cog[1] - oc.y, 1)],
         abs(cog[0] - oc.x) <= COG_TOL and abs(cog[1] - oc.y) <= COG_TOL, f"> {COG_TOL}")
    lay["cog_mm"] = dict(value=[round(v, 1) for v in cog], ok=True)
    W = M / 1000 * G
    p_c = W / A_c
    A_disk = math.pi / 4 * (PROP_D / 1000) ** 2
    T_req_g = p_c * A_disk / G * 1000
    v8, prop8, i8, t8, w8 = MT2204_ROWS[0]
    v12, prop12, i12, t12, w12 = MT2204_ROWS[1]
    T_pm8 = t8 * (PROP_D / 152.4) ** (2.0 / 3.0)          # same power, smaller disc: T ~ (P^2 A)^(1/3)
    T_pm = T_pm8 * (V_NOM / v8) ** 2                       # fixed prop: thrust ~ V^2
    T_low = t12 * (V_NOM / v12) ** 2                       # 5x3 two-blade row scaled down: lower bound
    T_cap = T_pm * LIFT_CAP ** 2
    margin = T_cap / T_req_g
    lift = dict(cushion_area_m2=round(A_c, 5), cushion_pressure_pa=round(p_c, 1), prop_disc_m2=round(A_disk, 5),
                thrust_needed_g=round(T_req_g, 1), thrust_power_matched_8v_g=round(T_pm8, 1),
                thrust_power_matched_nominal_g=round(T_pm, 1), thrust_lower_bound_nominal_g=round(T_low, 1),
                lift_cap=LIFT_CAP, margin_at_cap=round(margin, 3), margin_lower_bound=round(T_low / T_req_g, 3),
                rule=f"lift fan pressure T/A_disc >= {LIFT_MARGIN_MIN} x cushion pressure W/A_cushion at {V_NOM} V")
    note("lift_margin (power-matched maker row, nominal V, at the lift cap)", round(margin, 3),
         margin >= LIFT_MARGIN_MIN, f"< {LIFT_MARGIN_MIN}")
    res["lift"] = lift
    i_full = i8 * (V_FULL / v8) ** 2                       # fixed prop: P ~ V^3, I ~ V^2
    i_caps = i_full * (LIFT_CAP ** 3 + THRUST_CAP ** 3)    # ESC input current ~ throttle^3
    i_5v = (0.7 + 0.25) * 5.0 / (V_NOM * 0.85)             # servo stall + ESP32 on the 5 V buck (85 %)
    i_tot = i_caps + i_5v
    note("current_at_caps_A (motors, 5 V rail, total) vs fuse", [round(i_caps, 2), round(i_5v, 2), round(i_tot, 2), FUSE_A],
         FUSE_A >= 1.25 * i_tot and FUSE_A <= 20.0, "fuse must be >= 1.25 x load and <= the 20 A BMS")
    note("current_both_full_A (no caps) <= fuse", round(2 * i_full + i_5v, 2), 2 * i_full + i_5v <= FUSE_A)
    us = [SERVO_CENTRE_US - RUD_RANGE * SERVO_US_PER_DEG, SERVO_CENTRE_US + RUD_RANGE * SERVO_US_PER_DEG]
    note("servo_pulse_us at the rudder limits", [round(u) for u in us], 1000 <= us[0] and us[1] <= 2000)
    rings = sorted(GRILLE_RINGS)
    gaps = [rings[0] - 6.0 - GRID_BAR / 2] + [b - a - GRID_BAR for a, b in zip(rings, rings[1:])] + \
           [(DUCT_ID / 2 - 1.6) - rings[-1] - GRID_BAR / 2]
    og = sorted(GRID_RINGS)
    ogaps = [og[0] - HUB_D / 2 - GRID_BAR / 2] + [b - a - GRID_BAR for a, b in zip(og, og[1:])] + \
            [DUCT_ID / 2 - og[-1] - GRID_BAR / 2]
    note("grille_radial_gaps_mm (intake, outlet) <= finger limit", [round(max(gaps), 2), round(max(ogaps), 2)],
         max(gaps) <= FINGER_GAP_MAX and max(ogaps) <= FINGER_GAP_MAX)
    res["layout"] = lay

    res["ok"] = not fail
    res["failures"] = fail
    name = "results.json" if not MUT else f"results-mutation-{MUT}.json"
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(dict(ok=res["ok"], mutation=MUT, parts=res["parts"], failures=fail[:30], holes_worst=worst,
                          rudder=sweep["min_clear"], tips=tips, print_total=res["print_total"],
                          lift=lift, layout={k: v["value"] for k, v in lay.items()}), indent=1, default=str))
    sys.exit(0 if not fail else 1)


if __name__ == "__main__":
    main()
