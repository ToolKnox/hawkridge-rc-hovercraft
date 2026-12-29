"""Renders (no paid tools): own z-buffer rasteriser on the CadQuery tessellation, flat + Lambert shading (same
rasteriser as the O9 tic-tac-toe-robot and O10 led-button-game-table, our own code). No text overlay.

Run from cad/:  ../../../.tools/cq-venv/bin/python render.py [job ...]
Writes ../renders/cover.png, exploded.png, detail-*.png.
"""
import math
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from params import *  # noqa
import assembly  # noqa

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "renders")
W, H, SS = 1600, 1200, 2


def tess(shape, tol=0.15):
    vs, ts = shape.tessellate(tol, 0.3)
    V = np.array([(v.x, v.y, v.z) for v in vs], dtype=np.float64)
    T = np.array(ts, dtype=np.int64)
    return V, T


def look_at(eye, target, up=(0, 0, 1)):
    eye, target, up = map(lambda a: np.array(a, float), (eye, target, up))
    f = target - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return eye, r, u, f


def render(meshes, eye, target, fov=30.0, fname="x.png", bg_top=(0.97, 0.97, 0.98), bg_bot=(0.80, 0.82, 0.85),
           light=(-0.4, -0.6, 1.0), up=(0, 0, 1)):
    w, h = W * SS, H * SS
    eye, r, u, f = look_at(eye, target, up)
    L = np.array(light, float); L /= np.linalg.norm(L)
    zbuf = np.full((h, w), np.inf)
    img = np.zeros((h, w, 3))
    t = np.linspace(0, 1, h)[:, None]
    img[:] = (np.array(bg_top) * (1 - t) + np.array(bg_bot) * t)[:, None, :]
    fl = 0.5 * h / math.tan(math.radians(fov) / 2)
    for V, T, col in meshes:
        rel = V - eye
        xc, yc, zc = rel @ r, rel @ u, rel @ f
        sx = w / 2 + fl * xc / np.where(zc > 1e-6, zc, 1e-6)
        sy = h / 2 - fl * yc / np.where(zc > 1e-6, zc, 1e-6)
        P = V[T]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        nn = np.linalg.norm(n, axis=1); nn[nn == 0] = 1
        n /= nn[:, None]
        view = P.mean(axis=1) - eye
        facing = np.einsum("ij,ij->i", n, view) < 0
        n[~facing] *= -1
        shade = 0.35 + 0.65 * np.clip(n @ L, 0, 1) + 0.12 * np.clip(n @ np.array([0.5, 0.3, 0.2]), 0, 1)
        cols = np.clip(np.array(col)[None, :] * shade[:, None], 0, 1)
        for k in range(len(T)):
            i0, i1, i2 = T[k]
            zs = np.array([zc[i0], zc[i1], zc[i2]])
            if (zs <= 1).any():
                continue
            xs = np.array([sx[i0], sx[i1], sx[i2]]); ys = np.array([sy[i0], sy[i1], sy[i2]])
            x0, x1 = max(int(xs.min()), 0), min(int(xs.max()) + 1, w - 1)
            y0, y1 = max(int(ys.min()), 0), min(int(ys.max()) + 1, h - 1)
            if x0 > x1 or y0 > y1:
                continue
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
            b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
            c = 1 - a - b
            m = (a >= -1e-6) & (b >= -1e-6) & (c >= -1e-6)
            if not m.any():
                continue
            zinv = a / zs[0] + b / zs[1] + c / zs[2]
            z = 1.0 / np.where(zinv > 0, zinv, 1e-9)
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            upd = m & (z < sub)
            sub[upd] = z[upd]
            img[y0:y1 + 1, x0:x1 + 1][upd] = cols[k]
    zf = np.where(np.isinf(zbuf), 1e6, zbuf)
    edge = np.zeros_like(zf, bool)
    rel = 0.015
    edge[1:, :] |= np.abs(zf[1:, :] - zf[:-1, :]) > rel * np.minimum(zf[1:, :], zf[:-1, :])
    edge[:, 1:] |= np.abs(zf[:, 1:] - zf[:, :-1]) > rel * np.minimum(zf[:, 1:], zf[:, :-1])
    img[edge] *= 0.35
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, fname)
    im.save(p, optimize=True)
    print("wrote", p, flush=True)


def explode_offset(name):
    o = np.zeros(3)
    if name == "hull_front" or name.startswith(("nut_joint",)):
        o += (45, 0, 0)
    if name == "hull_rear" or name.startswith("bolt_joint"):
        o += (-45, 0, 0)
    if name.startswith(("lift_duct", "motor_lift", "prop_lift", "scr_motor_lift", "ins_ear", "ins_grille_lift")):
        o += (45, 0, 90)
    if name.startswith(("grille_lift", "scr_grille_lift")):
        o += (45, 0, 160)
    if name.startswith(("scr_ear",)):
        o += (45, 0, -40)
    if name.startswith(("thrust_duct", "motor_thrust", "prop_thrust", "scr_motor_thrust", "ins_rail", "ins_grille_thrust")):
        o += (-45, 0, 90)
    if name.startswith(("grille_thrust", "scr_grille_thrust")):
        o += (-45 + 70, 0, 90)
    if name.startswith("scr_rail"):
        o += (-45, 0, -40)
    if name.startswith(("rudder", "horn", "scr_horn", "scr_spline")):
        o += (-45 - 40, 0, 70)
    if name.startswith(("servo", "scr_servo")):
        o += (-45 - 40, 0, 20)
    if name in ("esp32", "battery", "bms", "buck", "fuse", "esc_lift"):
        o += (45, 0, 45)
    if name == "esc_thrust":
        o += (-45, 0, 45)
    if name in ("skirt_disc", "scr_skirt", "ins_skirt", "skirt"):
        o += (45, 0, -70)
    return o


def main():
    only = sys.argv[1:]
    P = assembly.parts(12.0)
    mesh = {}
    for p in P:
        mesh[p["name"]] = (tess(p["shape"].val()), p["colour"])
    mesh["skirt"] = (tess(assembly.skirt().val(), 0.3), assembly.SKIRT_C)
    print("tessellated", len(mesh), flush=True)

    def sel(names=None, skip=(), explode=False):
        out = []
        for n, ((V, T), col) in mesh.items():
            if names is not None and not n.startswith(tuple(names)):
                continue
            if n.startswith(tuple(skip)):
                continue
            out.append((V + (explode_offset(n) if explode else 0), T, col))
        return out

    jobs = {
        "cover": lambda: render(sel(), eye=(520, -470, 380), target=(0, 0, 40), fov=34, fname="cover.png"),
        "exploded": lambda: render(sel(skip=("skirt",), explode=True), eye=(560, -560, 520), target=(-20, 0, 70),
                                   fov=38, fname="exploded.png"),
        "lift": lambda: render(sel(skip=("grille_lift", "scr_grille_lift", "skirt")), eye=(230, -170, 300),
                               target=(12, 0, 20), fov=34, fname="detail-lift-duct.png", light=(0.2, -0.5, 1.0)),
        "bays": lambda: render(sel(skip=("skirt", "grille_lift", "scr_grille_lift", "lift_duct", "motor_lift",
                                         "prop_lift")),
                               eye=(260, -300, 330), target=(50, 0, 10), fov=44, fname="detail-bow-and-side-bays.png",
                               light=(0.3, -0.4, 1.0)),
        "rudder": lambda: render(sel(skip=("skirt",)), eye=(-330, -210, 190), target=(-125, 0, 60), fov=34,
                                 fname="detail-rudder.png", light=(-0.6, -0.5, 0.8)),
    }
    for k, fn in jobs.items():
        if not only or k in only:
            fn()


if __name__ == "__main__":
    main()
