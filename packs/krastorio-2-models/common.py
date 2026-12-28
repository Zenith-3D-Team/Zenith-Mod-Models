"""What every model of this pack shares: its paints, how they wear, and the baking.

Coordinates: x east, y north, z up, in tiles. A skin is called with every texel's place on the
model and returns what lies on the paint there (see `_paint` in shapes.py).
"""
import copy
import json
import tempfile
from pathlib import Path

import numpy as np

import shapes as s
from shapes import groove, near, dots

PAINT = "role_paint"  # the one material whose colour differs between the models of a family
# name: sRGB. Names of a model's own begin with its own word ("dome_strut").
PALETTE = {
    "yellow": "bf961d", "yellow_deep": "a87f18", "casting": "3b3733", "rim": "262422", "iron": "4c4844",
    "pipe": "6a625b", "steel": "74716c", "bright": "96938d", "bolt": "85817a", "pit": "111010",
    "red": "8c2f24", "blue": "2c4a96", "green": "3f7a44", "copper": "9c5a3c", PAINT: "fafafa",
}
RUST = np.array([0.40, 0.235, 0.15])
PRIMER = np.array([0.37, 0.265, 0.195])


def noise(x, y, z, scale=1.0):
    return s.bake_pbr.fbm3(np.column_stack((x, y, z)).astype(np.float32) * scale)


def ramp(v, low, high):
    a = np.clip((v - low) / (high - low), 0, 1)
    return a * a * (3 - 2 * a)


def rgb(name):
    h = PALETTE[name]
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0


def upright(nz):
    """How much of a wall a face is: rain runs down walls, not over roofs."""
    return ramp(np.abs(nz), 0.75, 0.35)


def worn(name, chips=0.5, soot=0.5):
    """A skin of thick old paint: broad fading, small chips with a crisp edge down to brown primer
    and bare rust, thin rain streaks on walls, dirt near the ground. `chips` 0..1: how much has come off."""
    def skin(x, y, z, nx, ny, nz):
        broad, fine = noise(x + 7, y, z, 1.3), noise(x, y, z, 7.0)
        runs = noise(x * 14, y * 14, z * 1.1)
        v = 0.50 * noise(x, y + 3, z, 2.4) + 0.32 * noise(x + 5, y, z, 6.0) + 0.18 * noise(x, y, z + 9, 17.0)
        edge = 0.665 - 0.11 * chips
        chip = ramp(v, edge, edge + 0.008)
        halo = ramp(v, edge - 0.03, edge) * (1 - chip)
        col = rgb(name) * (1 + 0.26 * (broad - 0.5) + 0.12 * (fine - 0.5))[:, None]
        rust = ramp(noise(x, y, z, 10), 0.38, 0.58)
        under = PRIMER * (0.75 + 0.7 * fine)[:, None] + (RUST - PRIMER) * rust[:, None]
        col = col * (1 - 0.28 * halo[:, None] * np.array([0.5, 0.9, 1.0]))
        col = col * (1 - chip)[:, None] + under * chip[:, None]
        low = ramp(z, 0.30, 0.0)
        wall = upright(nz)
        return {"colour": np.clip(col, 0, 1), "tone": np.ones_like(x), "lift": -0.006 * chip,
                "dark": soot * (0.35 * low + 0.22 * wall * ramp(runs, 0.55, 0.75)), "rust": 0.45 * wall * ramp(runs + 0.25 * fine, 0.72, 0.86)}
    return skin


def bare(name, rust=0.5):
    """A skin of unpainted metal: cast or rolled, uneven, rust blooming in patches and streaks."""
    def skin(x, y, z, nx, ny, nz):
        a, b, g = noise(x, y, z, 3.2), noise(x, y, z, 9.0), noise(x, y, z, 26.0)
        runs = noise(x * 13, y * 13, z * 1.2)
        low, wall = ramp(z, 0.35, 0.0), upright(nz)
        return {"tone": 1 + 0.30 * (a - 0.5) + 0.26 * (b - 0.5) + 0.22 * (g - 0.5) + 0.14 * wall * (runs - 0.5),
                "dark": 0.2 * low + 0.16 * wall * ramp(runs, 0.56, 0.8), "rust": rust * 1.6 * ramp(0.55 * a + 0.33 * b + 0.12 * g + 0.08 * low, 0.55, 0.64), "lift": 0.003 * b}
    return skin


def role(x, y, z, nx, ny, nz):
    """Paint baked nearly white: the model's `baseColorFactor` gives it its colour. Chips are dark metal."""
    n, runs = noise(x, y, z, 4.0), noise(x * 12, y * 12, z * 1.6)
    chip = ramp(0.6 * noise(x + 3, y, z, 5.0) + 0.4 * noise(x, y, z, 15.0), 0.635, 0.65)
    grey = 0.82 + 0.16 * (n - 0.5) + 0.1 * upright(nz) * (runs - 0.5)
    return {"colour": np.repeat(np.clip(grey * (1 - 0.72 * chip), 0, 1)[:, None], 3, axis=1), "dark": 0.2 * ramp(n, 0.62, 0.74), "lift": -0.004 * chip}


SKINS = {"yellow": worn("yellow"), "yellow_deep": worn("yellow_deep"), "red": worn("red", 0.4), "blue": worn("blue", 0.45), "green": worn("green", 0.4),
         "casting": bare("casting", 0.45), "rim": bare("rim", 0.4), "iron": bare("iron", 0.6), "pipe": bare("pipe", 0.7), "steel": bare("steel", 0.4),
         "bright": bare("bright", 0.2), "copper": bare("copper", 0.1), PAINT: role}
# Every paint takes only its skin's wear: the baker's own scratches and dust would lie over it.
CLEAN = set(PALETTE)


def bake(parts, size, skins, clean):
    """One model's parts to (glTF document, binary), all pictures WebP."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "model.glb"  # always the same name: the baker's noise starts from it
        s.write(parts, str(path), size, skins, clean, (PAINT,))
        doc, binary = s.compress_pack.read_glb(path.read_bytes())
    for im in doc.get("images", ()):
        if im["mimeType"] == "image/webp":
            continue
        view = doc["bufferViews"][im["bufferView"]]
        start = view.get("byteOffset", 0)
        webp, _ = s.compress_pack.encode_webp(binary[start:start + view["byteLength"]], "colour", 90)
        view.update(byteOffset=len(binary), byteLength=len(webp))
        binary += webp + b"\0" * (-len(webp) % 4)
        im["mimeType"] = "image/webp"
        for tex in doc["textures"]:
            if tex.get("source") is not None and doc["images"][tex["source"]] is im:
                tex["extensions"] = {"EXT_texture_webp": {"source": tex.pop("source")}}
    if any("EXT_texture_webp" in t.get("extensions", {}) for t in doc.get("textures", ())):
        for key in ("extensionsUsed", "extensionsRequired"):
            if "EXT_texture_webp" not in doc.setdefault(key, []):
                doc[key].append("EXT_texture_webp")
    return packed(doc, binary)


def packed(doc, binary):
    """The document with only the bytes it uses, in order."""
    out = b""
    for view in doc["bufferViews"]:
        start = view.get("byteOffset", 0)
        data = binary[start:start + view["byteLength"]]
        out += b"\0" * (-len(out) % 4)
        view["byteOffset"] = len(out)
        out += data
    doc["buffers"] = [{"byteLength": len(out)}]
    return doc, out


def coloured(doc, colour):
    """The same model with its role paint in `colour` (sRGB hex); the pictures stay the same bytes."""
    doc = copy.deepcopy(doc)
    c = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    factor = [round(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4, 5) for v in c] + [1.0]
    found = [m for m in doc["materials"] if m["name"].startswith(PAINT)]
    assert found, "no part in " + PAINT
    for m in found:
        m["pbrMetallicRoughness"]["baseColorFactor"] = factor
    return doc


def save(path, doc, binary):
    import struct
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    binary += b"\0" * (-len(binary) % 4)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(binary)) + struct.pack("<II", len(text), 0x4E4F534A) + text
                     + struct.pack("<II", len(binary), 0x004E4942) + binary)
