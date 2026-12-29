"""Export STL + STEP per printed part (print orientation, mm) and the assembly STEP (assembly frame, rudder centred).

Run: ../../../.tools/cq-venv/bin/python export.py   (from cad/)
Writes out/stl/*.stl, out/step/*.step, out/step/rc-hovercraft-assembly.step, out/manifest.json
"""
import json
import os
import cadquery as cq
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from params import *
import assembly
import parts

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# printed file -> (maker, print orientation, quantity, material)
PRINTED = {
    "hull-front": (lambda: parts.hull_half(True), "floor on the bed (rim, pedestals, ribs and boss up)", 1, "PLA or PETG, bright colour"),
    "hull-rear": (lambda: parts.hull_half(False), "floor on the bed (rim, rail pads and servo posts up)", 1,
                  "PLA or PETG, bright colour"),
    "lift-duct": (lambda: parts.duct("lift"), "outlet grille and ears on the bed (inlet rim up)", 1, "PETG or PLA"),
    "thrust-duct": (lambda: parts.duct("thrust"), "outlet grille on the bed, rails standing (inlet rim up)", 1,
                    "PETG or PLA"),
    "intake-grille": (parts.grille, "flat on the bed", 2, "PETG or PLA"),
    "rudder": (parts.rudder, "foot on the bed (blade up)", 1, "PLA or PETG, bright colour"),
    "skirt-disc": (parts.skirt_disc, "flat on the bed", 1, "PLA or PETG"),
}


def tight_bbox(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, b, False, False)
    return list(b.Get())  # xmin, ymin, zmin, xmax, ymax, zmax


def to_print(shape):
    bb = tight_bbox(shape)
    return shape.translate(cq.Vector(-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))


def printed_shapes():
    res = {}
    for fname, (fn, orient, qty, mat) in PRINTED.items():
        res[fname] = dict(shape=to_print(fn().val()), orient=orient, qty=qty, material=mat)
    return res


def write_stl(shape, path):
    cq.exporters.export(shape, path, tolerance=0.01, angularTolerance=0.1)


def main():
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
    res = printed_shapes()
    man = {}
    for fname, r in res.items():
        s = r["shape"]
        stl = os.path.join(OUT, "stl", f"{fname}.stl")
        stp = os.path.join(OUT, "step", f"{fname}.step")
        write_stl(s, stl)
        cq.exporters.export(s, stp)
        bb = tight_bbox(s)
        man[fname] = dict(stl=os.path.relpath(stl, HERE), step=os.path.relpath(stp, HERE), orientation=r["orient"],
                          qty=r["qty"], material=r["material"], bbox=[round(v, 4) for v in bb],
                          volume_mm3=round(s.Volume(), 2), area_mm2=round(s.Area(), 2))
        print(fname, man[fname]["bbox"], man[fname]["volume_mm3"], flush=True)
    P = assembly.parts()
    asm = cq.Assembly(name="rc-hovercraft")
    for p in P:
        asm.add(p["shape"], name=p["name"], color=cq.Color(*p["colour"]))
    asm.save(os.path.join(OUT, "step", "rc-hovercraft-assembly.step"))
    man["_assembly"] = dict(step="out/step/rc-hovercraft-assembly.step", parts=len(P), pose="rudder centred")
    with open(os.path.join(OUT, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
