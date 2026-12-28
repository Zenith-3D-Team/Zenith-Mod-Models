# Adding a pack

A pack is one folder, `packs/<id>/`, and nothing else has to know about it. The easiest start is a copy of
`packs/ks-power-models`.

| In the folder | What |
|---|---|
| `addon.json` | `id` (the folder's name), `name`, `version`, `api`, `author`, `description`, `"model_pack": "models"` and `recommends_for`: every mod the pack is for, by its exact name |
| `models/` | `pack.json` with the same id and version, `LICENSE.txt`, a preview picture and one `.glb` for each of the mod's prototypes |
| `README.md`, `CREDITS.md`, `LICENSE` | what it is, the mod with its authors, link and licence, and GPL-3.0 |
| `models/UPSTREAM-NOTICES.txt` | the mod's artists and its licence text, what we made and when, and the name of the source archive |
| `generate.py` or `tools/make_models.py`, and what it loads | makes every `.glb`; left out of the pack's zip and put into its source archive |

How models are made is in Zenith's
[model pack standard](https://github.com/Zenith-3D-Team/Zenith/blob/main/docs/MODEL-PACK-STANDARD.md).

Rules:

- **Our own work only.** No picture, sound, code or data of the mod or of Factorio in the models, the textures or the
  pictures, also not as a background.
- **Models only.** A pack has no program in it, so no `entry` in `addon.json`.
- Say in the description and the README that the pack is unofficial, and name the mod's authors.
- **Read the mod's licence, its readme and its page first.** Some authors ask that their graphics aren't used without
  permission, whatever the licence says. Then ask before you publish. Until then the pack's folder has an `ON-HOLD.md` that
  says why, and `build.py` refuses it.

Then:

1. Add a picture, `pictures/<id>.jpg`, about 1000 pixels wide.
2. Run `python banner.py <id>`. It puts the orange PLACEHOLDER bar above that picture and the pack's preview; make them
   without it. A picture made anew needs it again.
3. Add the pack to `README.md` and its mods to `CREDITS.md`.
4. Run `python build.py`. It checks all of this, the bar too, and writes `dist/<id>_<version>.zip` and its source,
   `dist/<id>_<version>-source.zip`, for every pack. Both scripts need Pillow (`pip install pillow`).
5. Run `python build.py --prove <id>`. It builds the pack from its source archive alone and says whether it comes out the same.
   A tool of Zenith's that isn't in `zenith/tools/models` yet has to go there first.

## A release

A release is called `v1`, `v2` and so on, and holds the newest zip of **every** pack and its source
archive, also of those that didn't change:
Zenith's launcher looks at the newest release only. A pack that isn't in it is no longer offered. Raise a pack's `version`
in both files whenever its models change, or nobody gets the update.

Its notes are in `release-notes/`. After `python build.py`, in PowerShell:

```powershell
gh release create v2 (Get-ChildItem dist/*.zip).FullName --repo Zenith-3D-Team/Zenith-Mod-Models --target main --title "Zenith Mod Models 2" --notes-file release-notes/v2.md
```
