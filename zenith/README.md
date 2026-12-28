# Zenith's model tools

The part of `tools/models` in [Zenith](https://github.com/Zenith-3D-Team/Zenith) that the packs' scripts load, unchanged, so that
the packs can be built from here alone. GPL-3.0, like Zenith and the packs.

They work without Blender: `noblender.py` stands in for it. Some hold functions for other models of Zenith's, which load files
that aren't here; no pack uses those. Don't change these files here. Newer ones come from Zenith, all together, and
`python build.py --prove` then says whether every pack still comes out the same.
