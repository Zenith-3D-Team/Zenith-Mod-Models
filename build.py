#!/usr/bin/env python3
"""Checks the packs and writes one zip for each: dist/<id>_<version>.zip.

    python build.py            every pack
    python build.py <id> ...   only these

In a zip is one folder, <id>/, with addon.json, README.md, CREDITS.md, LICENSE and models/. The scripts that make the
models stay in this repository. The same files give the same zip, byte for byte, on one Python and zlib. Needs Python 3.9
or newer and Pillow (pip install pillow), which looks for the PLACEHOLDER bar on the pictures. Uploads nothing.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
import zipfile

import banner

ROOT = pathlib.Path(__file__).resolve().parent
TOP = ("addon.json", "README.md", "CREDITS.md", "LICENSE")
TEXT = {".json", ".md", ".txt", ""}
# What may be in models/. Zenith's launcher refuses a pack that holds anything but models, pictures, sounds and text.
MODELS = {".glb", ".png", ".jpg", ".jpeg", ".webp", ".json", ".md", ".txt"}
BIGGEST = 256 * 1024 * 1024
UNOFFICIAL = "unofficial"
HOLD = "ON-HOLD.md"  # in a pack's folder: it waits, for its mod's author or for us, and says why
HELD = ROOT / ".zenith-local/on-hold.txt"  # the ids that wait, one a line, on the PC releases are made on; not in the repository


def read(path):
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path.name} starts with a byte order mark")
    return data.replace(b"\r\n", b"\n").decode("utf-8")


def problems(folder):
    """What is wrong with a pack, in plain words."""
    if (folder / HOLD).exists() or (HELD.is_file() and folder.name in HELD.read_text(encoding="utf-8").split()):
        return [f"is on hold, so it can't be built or published: take packs/{folder.name} out"]
    out = []
    for name in TOP + ("models/pack.json", "models/LICENSE.txt"):
        if not (folder / name).is_file():
            out.append(f"no {name}")
    if out:
        return out
    addon, pack = json.loads(read(folder / "addon.json")), json.loads(read(folder / "models/pack.json"))
    if addon.get("id") != folder.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name):
        out.append("the id in addon.json has to be the folder's name, in small letters, digits and -")
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", str(addon.get("version", ""))):
        out.append("version has to look like 1.2.3")
    for key in ("id", "version"):
        if pack.get(key) != addon.get(key):
            out.append(f"{key} isn't the same in addon.json and models/pack.json")
    if addon.get("model_pack") != "models":
        out.append('addon.json needs "model_pack": "models"')
    if "entry" in addon or "native_entry" in addon:
        out.append("a pack of models has no program: take entry out of addon.json")
    if UNOFFICIAL not in str(addon.get("description", "")).lower():
        out.append("the description doesn't say that the pack is unofficial")
    if not any(p.suffix.lower() == ".glb" for p in (folder / "models").rglob("*")):
        out.append("no .glb in models/")
    for p in files_in(folder / "models"):
        if p.suffix.lower() not in MODELS:
            out.append(f"{p.relative_to(folder).as_posix()} can't be in a pack of models")
        if p.suffix.lower() == ".png" and said_in(p.read_bytes()):
            out.append(f"{p.relative_to(folder).as_posix()} says who made it, when and with what (Blender does): save it without")
    for picture in pack.get("preview", []) or ["(none named)"]:
        if not (folder / "models" / picture).is_file():
            out.append(f"no preview {picture}")
    credits, everyone = read(folder / "CREDITS.md"), read(ROOT / "CREDITS.md")
    mods = addon.get("recommends_for") or []
    if not mods:
        out.append("recommends_for names no mod")
    for mod in mods:
        page = "https://mods.factorio.com/mod/" + mod.replace(" ", "%20")
        for where, text in (("its CREDITS.md", credits), ("the CREDITS.md at the top", everyone)):
            if page not in text:
                out.append(f"{where} doesn't link {page}")
    if not re.search(rf"\| `{re.escape(folder.name)}` \|", everyone):
        out.append("the CREDITS.md at the top has no line for it")
    picture = f"pictures/{folder.name}.jpg"
    if not (ROOT / picture).is_file():
        out.append(f"no {picture}")
    if picture not in read(ROOT / "README.md"):
        out.append(f"the README.md at the top doesn't show {picture}")
    for p in banner.pictures(folder):
        if not banner.has(p):
            out.append(f"{p.relative_to(ROOT).as_posix()} has no PLACEHOLDER bar: python banner.py {folder.name}")
    return out


def said_in(png):
    """The parts of a .png that hold text or a camera's notes."""
    found, at = [], 8
    while at + 8 <= len(png):
        if png[at + 4:at + 8] in (b"tEXt", b"zTXt", b"iTXt", b"eXIf"):
            found.append(png[at + 4:at + 8])
        at += 12 + int.from_bytes(png[at:at + 4], "big")
    return found


def files_in(folder):
    return [p for p in sorted(folder.rglob("*"), key=lambda q: q.relative_to(folder).as_posix())
            if p.is_file() and p.suffix != ".import"]


def build(folder, out):
    version = json.loads(read(folder / "addon.json"))["version"]
    target = out / f"{folder.name}_{version}.zip"
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w") as z:
        for p in [folder / n for n in TOP] + files_in(folder / "models"):
            entry = zipfile.ZipInfo(f"{folder.name}/{p.relative_to(folder).as_posix()}", (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            entry.create_system = 3
            data = p.read_bytes()
            if p.suffix.lower() in TEXT:
                data = data.replace(b"\r\n", b"\n")
            z.writestr(entry, data, zipfile.ZIP_DEFLATED, 9)
    return target


def main():
    ap = argparse.ArgumentParser(description="Checks the packs and writes dist/<id>_<version>.zip for each.")
    ap.add_argument("ids", nargs="*", help="only these packs")
    ap.add_argument("--check", action="store_true", help="check only, write nothing")
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "dist")
    args = ap.parse_args()
    folders = sorted(p for p in (ROOT / "packs").iterdir() if p.is_dir())
    unknown = set(args.ids) - {p.name for p in folders}
    if unknown:
        ap.error("no such pack: " + ", ".join(sorted(unknown)))
    folders = [p for p in folders if not args.ids or p.name in args.ids]
    bad = 0
    for folder in folders:
        try:
            found = problems(folder)
        except (ValueError, OSError) as e:
            found = [str(e)]
        for line in found:
            print(f"{folder.name}: {line}")
        bad += bool(found)
    if bad:
        return 1
    if args.check:
        print(f"{len(folders)} packs are fine")
        return 0
    if not args.ids and args.out.is_dir():
        for old in args.out.glob("*.zip"):  # an older version's zip would go into the release with the new one
            old.unlink()
    for folder in folders:
        target = build(folder, args.out)
        data = target.read_bytes()
        if len(data) > BIGGEST:
            print(f"{target.name}: larger than {BIGGEST // 1024 // 1024} MB, the launcher won't take it")
            return 1
        print(f"{target.name}: {len(data) / 1e6:.1f} MB, sha256 {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
