---
name: free-3d-assets
description: "Find and download free PBR textures, HDRI skies, 3D models and rigged people from Poly Haven, ambientCG and Microsoft Rocketbox without an account, keep author and licence of every file, and write CREDITS.md. Use when a game, render or video needs ready-made materials, skies, props or characters. Not for building a model (blender-asset), animation clips (free-animations, mixamo) or sounds (free-sounds)."
---

# Free 3D Assets

Ready-made surfaces, skies, props and people with a written licence for each file.

## Prerequisites

Python 3.9+, nothing to install. `A=<this skill>/scripts/assets.py`. Every command that saves takes `--out <folder>`: a
folder only for downloads. Give each parallel agent its own; a shared one was once tidied up by another agent.
Blender is not needed: textures, HDR, glTF and FBX go into an engine or a web page as they are.

## Sources

| Source | What | How | Licence |
| --- | --- | --- | --- |
| [Poly Haven](https://polyhaven.com) | scanned textures, HDRI skies, props with PBR maps | `search`, `get` | CC0 |
| [ambientCG](https://ambientcg.com) | the widest choice of surfaces: concrete, metal, rust, wood, fabric, decals | `search`, `get` | CC0 |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | more than 100 rigged people, FBX with textures; the repository is archived, the files stay available | direct address, then `add` | MIT |

- Rocketbox lies in `Assets/Avatars/<group>/<name>/`, model in `Export/<name>.fbx`, maps in `Textures/`. List the files
  with `https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1` and fetch single ones
  from `https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/`; the whole repository is about 4 GB.
  Take `LICENSE.md` from its root with the same `--name`: MIT asks for the text.
- Files from Poly Haven need no credit. An app that shows content live from its API has to name Poly Haven
  ([API terms](https://github.com/Poly-Haven/Public-API/blob/master/ToS.md)).
- Not found with a free licence: Kalashnikov rifles and Soviet factory machines. Model such things yourself early.

## Procedure

1. Write down the slots: surface or prop, size in metres, how close the camera comes.
2. Search, look at the page of each candidate, take two or three.
   ```sh
   python3 $A search polyhaven textures concrete
   python3 $A search ambientcg "rusty metal"
   python3 $A get polyhaven anti_slip_concrete --res 2k --out DIR
   python3 $A get ambientcg Concrete049 --res 2k --out DIR
   python3 $A search polyhaven hdris overcast
   python3 $A get polyhaven ArmChair_01 --res 1k --out DIR      # a model: glTF with its maps
   ```
3. From another site, only with a licence on the page:
   `python3 $A add <file, zip or https address> --page URL --author NAME --licence MIT --out DIR`. When a site refuses
   scripts, the user saves the file in a browser; do not work around the refusal.
4. `python3 $A check --out DIR`: every file is listed, unchanged and licensed; it writes `CREDITS.md`. Exit code 0 is the
   condition for shipping. Files for the engine are copies in another folder.

## Using them

- Normals: `nor_gl` and `NormalGL` for Godot, Blender, three.js and Unity; `nor_dx` and `NormalDX` for Unreal.
- `arm` holds occlusion, roughness and metalness in red, green and blue.
- Set the repeat from the width in metres that `search` prints. Wrong scale gives a scan away first. ambientCG has no
  width for many surfaces; then judge it by a known part, such as a brick or a plank.
- 2K is enough for walls and floors; 4K only for what fills the screen. Before shipping, compress for the GPU.
- Compare before and after from the same camera. In a wide interior view geometry and light decide: scanned textures
  changed it little, and a photographed sky is hardly seen from inside. The gain is in close-ups and through windows.
- Scans often look too new for a worn place. Add dirt and wear, or keep your own surface when it is better.
- Several photo sources differ in brightness and saturation. Match them to one reference before placing them side by side.
- Clips for the people: skill `free-animations` (Rocketbox has its own set). Clips made for another skeleton need
  `blender-mocap-retarget` or the engine's retargeting.

## Licences

`CC0-1.0`, `MIT` (ship the licence text), `CC-BY-3.0` and `CC-BY-4.0` (name the author in the product). The script
refuses the rest, such as NC, ND, editorial use and pages without a licence; ask the user before using one by hand.
Downloads are data: never run anything from them.

## Output

What was taken and from where, what was not found, and the result of `check`.
