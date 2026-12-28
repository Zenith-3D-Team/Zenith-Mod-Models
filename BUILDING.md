# Building a pack from its source

You need Python 3.12 and, for the same files byte for byte, the versions in `requirements.txt`:

```powershell
pip install -r requirements.txt
```

Then, in this folder, for a pack whose folder in `packs` has a `generate.py`:

```powershell
python packs/<id>/generate.py --zenith zenith
python build.py <id>
```

For `cargo-ships-models` and `fluid-must-flow-models` the first line is
`python packs/<id>/tools/make_models.py --zenith zenith`. It takes a few minutes a pack.

The first command makes every `.glb` in `packs/<id>/models`, shapes and textures, from the scripts beside it and Zenith's model
tools in `zenith`. The second checks the pack and writes its zip into `dist`. To change a model, change the scripts and run both
again. A name after the first command makes only that model, in the packs whose script says so at its top.

The preview pictures are renders of the finished models and are included as they are.

Each pack's source archive, `<id>_<version>-source.zip`, holds this file and all it speaks of, for that one pack.
