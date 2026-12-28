#!/usr/bin/env python3
"""Puts the orange PLACEHOLDER bar above a pack's pictures, so that nobody takes our models for the mod author's own.

    python banner.py <id> ...       every picture of these packs that has none: the previews in models/ and pictures/<id>.jpg
    python banner.py <picture> ...  only these pictures
    python banner.py --check        only says which pictures of all packs have none (build.py refuses those too)

The picture grows by the bar, so it hides no model. A picture that has it stays as it is. The bar itself is banner.png:
one for all, so it looks the same whichever fonts a PC has. Needs Pillow (pip install pillow).
"""
import argparse
import json
import pathlib
import sys

from PIL import Image, ImageChops, ImageStat

ROOT = pathlib.Path(__file__).resolve().parent
WORDS = ROOT / "banner.png"  # the bar's middle, with the words; the rest of a bar is the colours of its first column
SMALL = 24  # bars are compared this high, so that a line more or less and a .jpg's noise don't count
ALIKE = 20  # and may be so far from ours there, of 255: older bars are 8 at most, one without words 52, a picture 95 and more


def height(width, picture):
    """How high the bar is above a picture of this size: a sixth of it, less where the words would be too wide."""
    with Image.open(WORDS) as words:
        return max(1, min(round(picture / 6), int(width * words.height / words.width / 1.08)))


def bar(width, high):
    with Image.open(WORDS) as im:
        words = im.convert("RGB")
    words = words.resize((max(1, round(words.width * high / words.height)), high), Image.BILINEAR)  # (LANCZOS brightens beside the words)
    out = words.crop((0, 0, 1, high)).resize((width, high))
    out.paste(words, ((width - words.width) // 2, 0))
    return out


def has(picture):
    """Whether our bar is on top of this picture (a file): looked at, not read from a list."""
    with Image.open(picture) as im:
        im = im.convert("RGB")
    high = height(im.width, im.height * 6 / 7)
    for h in range(max(1, high - 3), high + 4):
        size = (max(1, round(im.width * SMALL / h)), SMALL)
        apart = ImageChops.difference(im.crop((0, 0, im.width, h)).resize(size, Image.BOX),
                                      bar(im.width, h).resize(size, Image.BOX))
        words = min(size[0], 4 * SMALL)
        left = (size[0] - words) // 2
        if max(ImageStat.Stat(apart.crop((left, 0, left + words, SMALL))).mean) <= ALIKE:
            return True
    return False


def add(picture):
    with Image.open(picture) as im:
        im = im.convert("RGB")
    high = height(im.width, im.height)
    out = Image.new("RGB", (im.width, im.height + high))
    out.paste(bar(im.width, high), (0, 0))
    out.paste(im, (0, high))
    if picture.suffix.lower() == ".png":
        out.save(picture, optimize=True)
    else:
        out.save(picture, quality=92, subsampling=0, optimize=True)  # (or the orange is another one)


def pictures(folder):
    """The pictures that show a pack: its previews, and the one in this repository's README."""
    said = json.loads((folder / "models/pack.json").read_text(encoding="utf-8")).get("preview", [])
    return [p for p in [folder / "models" / n for n in said] + [ROOT / f"pictures/{folder.name}.jpg"] if p.is_file()]


def main():
    ap = argparse.ArgumentParser(description="Puts the PLACEHOLDER bar above the packs' pictures.")
    ap.add_argument("what", nargs="*", help="packs' ids, or pictures")
    ap.add_argument("--check", action="store_true", help="change nothing; without names: every pack")
    args = ap.parse_args()
    if not args.what and not args.check:
        ap.error("name the packs or pictures, or use --check")
    found = []
    for what in args.what or sorted(p.name for p in (ROOT / "packs").iterdir() if p.is_dir()):
        if (ROOT / "packs" / what / "models/pack.json").is_file():
            found += pictures(ROOT / "packs" / what)
        elif pathlib.Path(what).is_file():
            found.append(pathlib.Path(what).resolve())
        else:
            ap.error(f"no such pack or picture: {what}")
    without = [p for p in found if not has(p)]
    for p in without:
        if not args.check:
            add(p)
        print(f"{p.relative_to(ROOT).as_posix() if ROOT in p.parents else p}: {'has no bar' if args.check else 'has the bar now'}")
    print(f"{len(found) - len(without)} of {len(found)} pictures had it")
    return 1 if args.check and without else 0


if __name__ == "__main__":
    sys.exit(main())
