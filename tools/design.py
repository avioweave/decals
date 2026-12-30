"""Emit a parameterized single catalog item and its transparent SVG."""
from argparse import ArgumentParser
import json
import pathlib
import subprocess
import build_catalog as b


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("kind", choices=["rose", "dial", "pad", "shield"])
    p.add_argument("out", type=pathlib.Path, help="output file prefix")
    p.add_argument("--points", type=int, choices=[4,8,12,16,24,32], default=16)
    p.add_argument("--ticks", type=int, choices=[0,36,72,180,360], default=72)
    p.add_argument("--single-color", action="store_true")
    p.add_argument("--feet", type=float, help="rose outside diameter, pad solid perimeter or shield length")
    p.add_argument("--bearing", type=float, default=0, help="clockwise rotation in degrees")
    for toggle in ["hospital","square","no-circle","no-dashes","interstate"]:
        p.add_argument("--"+toggle,action="store_true")
    p.add_argument("--route", default="495")
    o=p.parse_args()
    if o.feet is not None and not 5<=o.feet<=300:
        p.error("--feet must be in the range 5..300")
    if o.kind=="shield":
        layers=list(zip(b.route_shield(o.route,h_ft=o.feet or 20,interstate=o.interstate),
                        ["mutcd_blue",b.RED,b.WHITE],["thermoplastic"]*3))
    elif o.kind=="pad":
        layers=b.pad_design(o.hospital,o.square,o.feet or 36,not o.no_dashes,not o.no_circle)
    else:
        layers=b.rose_design(o.points,o.feet or 56,o.kind=="dial",not o.single_color,o.ticks)
    layers,size=b.normalize([(b.affinity.rotate(g,-o.bearing,origin=(0,0)),c,m) for g,c,m in layers])
    if max(size)>20:
        p.error("Catalog geometry exceeds 20 m. Generate at a smaller size and use placement scale.")
    item=dict(id="custom-"+o.kind,name="Custom "+o.kind,category="marking" if o.kind=="shield" else "airport",
              approximate=True,source=b.src("AvioWeave simulator","Custom design",""),tags=[o.kind],
              dims_note="Visual design for simulation.",variants=[],symmetry=1,
              size_m=list(size),default_color=layers[0][1],material=layers[0][2],
              layers=[b.layer_entry(*layer) for layer in layers])
    o.out.parent.mkdir(exist_ok=True,parents=True)
    o.out.with_suffix(".json").write_text(json.dumps(item,indent=2)+"\n")
    js="import {decalSVG} from './src/svg.js'; import fs from 'node:fs';"+\
        "const [colors,item]=JSON.parse(fs.readFileSync(0));process.stdout.write(decalSVG({colors},item));"
    o.out.with_suffix(".svg").write_bytes(subprocess.check_output(
        ["node","--input-type=module","-e",js],cwd=b.ROOT,input=json.dumps([b.colors(),item]).encode()))


if __name__=="__main__":
    main()
