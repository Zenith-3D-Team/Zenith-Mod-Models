#!/usr/bin/env python3
"""Checks the packs and writes two zips for each: dist/<id>_<version>.zip and its source, dist/<id>_<version>-source.zip.

    python build.py                    every pack
    python build.py <id> ...           only these
    python build.py --prove [<id> ...] build the packs in dist/ again, each from its source archive alone, and compare

A pack's zip is a model pack as Zenith reads them: one folder, <id>/, with README.md, CREDITS.md and what is in models/
(pack.json, the .glb, the licence, the notices, the preview). Its source archive has everything that makes it: the pack's scripts, Zenith's model tools, this script and BUILDING.md. The same files give the same
zips, byte for byte, on one Python and zlib. Needs Python 3.9 or newer and Pillow (pip install pillow), which looks for the
PLACEHOLDER bar on the pictures; --prove needs requirements.txt. Uploads nothing.
"""
import argparse
import ast
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import zipfile

import banner

ROOT = pathlib.Path(__file__).resolve().parent
TOP = ("README.md", "CREDITS.md")
PACK = "models/pack.json"
NOTICES = "models/UPSTREAM-NOTICES.txt"  # the mod's artists and licence, what we made and when, where the source is
TEXT = {".json", ".md", ".txt", ".py", ""}
TOOLS = "zenith/tools/models"  # Zenith's model tools, which the packs' scripts load
STAND_INS = {"bmesh", "bpy", "mathutils", "numpy", "PIL"}  # the first three are in noblender.py, the others in requirements.txt
BESIDE = ("BUILDING.md", "CREDITS.md", "LICENSE", "README.md", "banner.png", "banner.py", "build.py", "requirements.txt")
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
    for name in TOP + (PACK, "models/LICENSE.txt", NOTICES):
        if not (folder / name).is_file():
            out.append(f"no {name}")
    if out:
        return out
    pack = json.loads(read(folder / PACK))
    if pack.get("id") != folder.name or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name):
        out.append("the id in pack.json has to be the folder's name, in small letters, digits and -")
    if not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", str(pack.get("version", ""))):
        out.append("version has to look like 1.2.3")
    for key in ("name", "author", "licence", "description"):
        if not str(pack.get(key, "")).strip():
            out.append(f"pack.json has no {key}")
    if any(p.name == "addon.json" for p in folder.rglob("*")):
        out.append("a pack of models is no add-on: take addon.json out")
    if UNOFFICIAL not in str(pack.get("description", "")).lower():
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
    credits, everyone, notices = read(folder / "CREDITS.md"), read(ROOT / "CREDITS.md"), read(folder / NOTICES)
    mods = pack.get("for_mods") or []
    if not mods:
        out.append("for_mods in pack.json names no mod")
    for mod in mods:
        page = "https://mods.factorio.com/mod/" + mod.replace(" ", "%20")
        for where, text in (("its CREDITS.md", credits), ("the CREDITS.md at the top", everyone), (NOTICES, notices)):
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
    if not re.search(r"\b\d{1,2} [A-Z][a-z]+ 20\d\d\b", notices):
        out.append(f"{NOTICES} doesn't say when we made the models (like 22 December 2026)")
    if archive(folder) not in notices:
        out.append(f"{NOTICES} doesn't name the source archive, {archive(folder)}")
    return out + source_problems(folder)


def archive(folder):
    return f"{folder.name}_{json.loads(read(folder / PACK)).get('version')}-source.zip"


def script_of(folder):
    """The script that makes a pack's models."""
    return next((folder / n for n in ("generate.py", "tools/make_models.py") if (folder / n).is_file()), None)


def source_problems(folder):
    """What a pack's source archive would lack."""
    out = [f"no {n}, which every source archive needs" for n in BESIDE if not (ROOT / n).is_file()]
    if script_of(folder) is None:
        return out + ["no generate.py or tools/make_models.py that makes its models"]
    own, tools = sorted(folder.rglob("*.py")), sorted((ROOT / TOOLS).glob("*.py"))
    there = {p.stem for p in own} | {p.stem for p in tools} | STAND_INS
    # A pack's own scripts whole; of the tools what loads with them, as some have functions for other models of Zenith's.
    for p in own + tools:
        tree = ast.parse(p.read_bytes())
        for node in ast.walk(tree) if p in own else tree.body:
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
            for name in {n.split(".")[0] for n in names} - there - set(sys.stdlib_module_names):
                out.append(f"{p.relative_to(ROOT).as_posix()} needs {name}.py, which isn't in the source: put it in {TOOLS}")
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
    version = json.loads(read(folder / PACK))["version"]
    return write(out / f"{folder.name}_{version}.zip",
                 [(folder / n, f"{folder.name}/{n}") for n in TOP] +
                 [(p, f"{folder.name}/{p.relative_to(folder / 'models').as_posix()}") for p in files_in(folder / "models")])


def build_source(folder, out):
    """The repository with only this pack in it. The .glb are left out: the scripts make them."""
    files = [ROOT / n for n in BESIDE] + [ROOT / f"pictures/{folder.name}.jpg"] + files_in(folder) + files_in(ROOT / "zenith")
    top = archive(folder)[:-4]
    return write(out / archive(folder), [(p, f"{top}/{p.relative_to(ROOT).as_posix()}") for p in files if p.suffix not in (".glb", ".pyc")])


def write(target, files):
    """`files`: [a file, its name in the zip]."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w") as z:
        for p, name in files:
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.external_attr = 0o100644 << 16
            entry.create_system = 3
            data = p.read_bytes()
            if p.suffix.lower() in TEXT:
                data = data.replace(b"\r\n", b"\n")
            z.writestr(entry, data, zipfile.ZIP_DEFLATED, 9)
    return target


def prove(folder, out):
    """Builds a pack from its source archive alone, in an empty folder. Returns what is wrong, or nothing."""
    source, zipped = out / archive(folder), out / archive(folder).replace("-source.zip", ".zip")
    if not source.is_file() or not zipped.is_file():
        return f"no {source.name} or no {zipped.name} in {out.name}/: python build.py {folder.name}"
    with tempfile.TemporaryDirectory() as empty:
        with zipfile.ZipFile(source) as z:
            z.extractall(empty)
        root = pathlib.Path(empty) / source.stem
        script = script_of(root / "packs" / folder.name)
        clean = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "ZENITH"))}
        for command in ([script, "--zenith", root / "zenith"], [root / "build.py", folder.name]):
            done = subprocess.run([sys.executable, "-B", *map(str, command)], cwd=root, env=clean, capture_output=True, text=True)
            if done.returncode:
                return f"{command[0].name} stopped: {(done.stdout + done.stderr)[-1500:]}"
        with zipfile.ZipFile(root / "dist" / zipped.name) as a, zipfile.ZipFile(zipped) as b:
            new, old = ({i.filename: i.CRC for i in z.infolist()} for z in (a, b))
        other = sorted(n for n in old.keys() | new.keys() if old.get(n) != new.get(n))
        return f"{len(other)} of {len(old)} files came out differently: {', '.join(other[:5])}" if other else ""


def main():
    ap = argparse.ArgumentParser(description="Checks the packs and writes dist/<id>_<version>.zip and its source for each.")
    ap.add_argument("ids", nargs="*", help="only these packs")
    ap.add_argument("--check", action="store_true", help="check only, write nothing")
    ap.add_argument("--prove", action="store_true", help="build the packs in dist/ again from their source archives alone (minutes each)")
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
    if args.prove:
        for folder in folders:
            wrong = prove(folder, args.out)
            print(f"{folder.name}: {wrong or 'its source archive alone gives the same pack, file for file'}", flush=True)
            bad += bool(wrong)
        return bool(bad)
    if not args.ids and args.out.is_dir():
        for old in args.out.glob("*.zip"):  # an older version's zip would go into the release with the new one
            old.unlink()
    for folder in folders:
        target = build(folder, args.out)
        data = target.read_bytes()
        if len(data) > BIGGEST:
            print(f"{target.name}: larger than {BIGGEST // 1024 // 1024} MB, the launcher won't take it")
            return 1
        source = build_source(folder, args.out)
        print(f"{target.name}: {len(data) / 1e6:.1f} MB, sha256 {hashlib.sha256(data).hexdigest()}; {source.name}: {source.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
