#!/usr/bin/env python3
"""Build the Krastorio 2 models with Zenith's plain Python tools.

    python generate.py --zenith <path to Zenith> [names...]

Needs NumPy and Pillow. The models are shaped by hand in the modules beside this file, in tile
units, x east, y north and z up; all surface detail is calculated in common.py and shapes.py.
"""
import argparse
import importlib
from pathlib import Path

import numpy as np

import common as c
import shapes as s

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "models"
# Each has PALETTE (material: sRGB hex, or a shapes.paints row), SKINS and CLEAN of its own materials, and
# MODELS: name -> (function giving the parts, picture size)
# FAMILIES: any name -> (function, picture size, {model name: role colour}, names whose parts don't move), built once and coloured
# COPIES: name -> the model it is the same as
MODULES = ("wreck", "shelter", "buildings", "stores")  # (no name of a file in Zenith's tools/models)


# Krastorio 2 stands invisible helpers in the turbine and the shelter. Without a model Zenith shows their icons there:
# these are two triangles the size of a crumb, on the ground under the building.
HELPERS = ("kr-wind-turbine-collision", "kr-shelter", "kr-shelter-light")


def crumb():
    corners = np.array([(-.01, 0, .01), (.01, 0, .01), (.01, 0, -.01), (-.01, 0, -.01)], "<f4")
    binary = corners.tobytes() + np.tile(np.array((0, 1, 0), "<f4"), 4).tobytes() + np.array((0, 1, 2, 0, 2, 3), "<u2").tobytes()
    return {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "body", "mesh": 0}],
            "meshes": [{"name": "body", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2, "material": 0}]}],
            "materials": [{"name": "pit", "pbrMetallicRoughness": {"baseColorFactor": [.01, .01, .01, 1], "metallicFactor": 0, "roughnessFactor": 1}}],
            "accessors": [{"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": [float(v) for v in corners.min(0)], "max": [float(v) for v in corners.max(0)]},
                          {"bufferView": 1, "componentType": 5126, "count": 4, "type": "VEC3"}, {"bufferView": 2, "componentType": 5123, "count": 6, "type": "SCALAR"}],
            "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 48}, {"buffer": 0, "byteOffset": 48, "byteLength": 48}, {"buffer": 0, "byteOffset": 96, "byteLength": 12}],
            "buffers": [{"byteLength": 108}]}, binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zenith", required=True)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    s.install(args.zenith)
    wanted = {n.replace(chr(92), "/").removeprefix("models/").removesuffix(".glb") for n in args.names}
    known = set()

    def asked(name):
        known.add(name)
        return not wanted or name in wanted

    for module in MODULES:
        if not (ROOT / (module + ".py")).is_file():
            continue
        m = importlib.import_module(module)
        own = getattr(m, "PALETTE", {})
        s.paints({k: v if isinstance(v, (tuple, list)) else (v, .76, .3) for k, v in {**c.PALETTE, **own}.items()})
        skins = {**c.SKINS, **getattr(m, "SKINS", {})}
        clean = c.CLEAN | set(getattr(m, "CLEAN", own))
        for name, (build, size) in getattr(m, "MODELS", {}).items():
            same = [name] + [k for k, v in getattr(m, "COPIES", {}).items() if v == name]
            same = [n for n in same if asked(n)]
            if same:
                doc, binary = c.bake(build(), size, skins, clean)
                for n in same:
                    c.save(OUT / (n + ".glb"), doc, binary)
        for build, size, colours, *still in getattr(m, "FAMILIES", {}).values():
            ask = [n for n in colours if asked(n)]
            if ask:
                doc, binary = c.bake(build(), size, skins, clean)
                for n in ask:
                    out = c.coloured(doc, colours[n])
                    if still and n in still[0]:
                        for part in out["nodes"] + out["meshes"]:
                            part["name"] = part["name"].replace("anim_hatch_", "fixed_lid_")
                    c.save(OUT / (n + ".glb"), out, binary)
    for name in filter(asked, HELPERS):
        c.save(OUT / (name + ".glb"), *crumb())
    if wanted - known:
        parser.error("unknown models " + ", ".join(sorted(wanted - known)))


if __name__ == "__main__":
    main()
