---
name: free-animations
description: "Choose a source of free humanoid animation (KayKit, Quaternius, Mixamo, Rocketbox, 100STYLE, ACCAD), download the clips, list what a glTF file contains, keep author and licence of every file and write CREDITS.md. Use when a character needs idle, walk, combat or gesture clips. Not for auto-rigging or the Mixamo API itself (mixamo), generating motion from text (kimodo-motion), moving clips onto a rig (blender-mocap-retarget) or models of people (free-3d-assets)."
---

# Free Animations

Ready-made humanoid clips with a written licence for each file. Look first at what is already on the disk: many users
keep one shared folder of Mixamo clips for all projects.

## Prerequisites

Python 3.9+, nothing to install. `N=<this skill>/scripts/anims.py`. Every command that saves takes `--out <folder>`, a
folder only for downloads. Blender is not needed to choose, download and check clips; without it prefer the glTF
sources (KayKit, KinemIQ), which `clips` can read, and look at FBX and BVH in the engine.

## Sources

| Source | What | How | Licence |
| --- | --- | --- | --- |
| [KayKit Adventurers and Skeletons](https://github.com/KayKit-Game-Assets) | stylised characters; each Adventurers GLB holds 76 clips: melee, bow and gun, magic, block, dodge, jump, sit, death | `search`, `get` | CC0 |
| [KayKit Character Animations](https://kaylousberg.itch.io/kaykit-character-animations) | the newer, separate animation pack, FBX and glTF | browser, then `add` | CC0 |
| [Quaternius Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html) and [2](https://quaternius.com/packs/universalanimationlibrary2.html) | 120+ and 130+ clips on a humanoid rig, with and without root motion: locomotion, combat, guns, parkour, farming, zombies. A part is free, the rest is paid | browser, then `add` | CC0 |
| [KinemIQ free set](https://github.com/Kinemiq/free-game-animations) | 35 clips of the first Quaternius library, retargeted to a 66-bone skeleton, 30 fps, 2 MB: idle, walk, run, jump, roll, punches, sword, hits, death, sit | `add` with the address below | CC0 |
| [Mixamo](https://www.mixamo.com) | the widest choice of realistic body motion, and auto-rigging | skill `mixamo` with the user's own token if installed, else the user saves clips in a browser | in a product yes, raw files not to be passed on |
| [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) | 471 FBX files: everyday walks, runs, talking, phone, sitting, cheering; made for the Rocketbox people of `free-3d-assets` | `search`, `get` | MIT |
| [ACCAD Open Motion](https://accad.osu.edu/research/motion-lab/mocap-system-and-data) | raw capture, BVH: walks, runs, martial arts | direct zip address, then `add` | CC-BY 3.0 |
| [100STYLE](https://zenodo.org/records/8127870) | walks and runs in 100 styles, BVH at 60 fps, 1.5 GB zip; some styles are poorly cleaned | browser, then `add` single files | CC-BY 4.0 |

Which first: a stylised game KayKit or Quaternius, a realistic one Mixamo, a style of walking 100STYLE. BVH is raw
material: it needs a retarget and cleaning, so take it last.

Well-known sets that are not for a product: LaFAN1, the Bandai Namco motion dataset and AMASS carry non-commercial or
research terms. "Free download" on a model site is not a licence. The clips on kinemiq.app itself are partly CC0 and
partly CC BY: read the page of each one.

## Procedure

1. List the slots: clip, one-shot or loop, in place or root motion, the skeleton of the character.
2. Prefer one source for the whole set. Clips of different sources differ in stance, tempo and proportions, and the
   transitions show it.
3. Get them:
   ```sh
   python3 $N search kaykit-adventurers
   python3 $N get kaykit-adventurers addons/kaykit_character_pack_adventures/Characters/gltf/Rogue.glb --out DIR
   python3 $N clips DIR/kaykit-adventurers/gltf/Rogue.glb
   python3 $N search rocketbox walk
   python3 $N add https://github.com/Kinemiq/free-game-animations/releases/download/v1.0/KinemIQ_Free_Animations_CC0_GLB.zip \
     --page https://github.com/Kinemiq/free-game-animations --author "Quaternius, KinemIQ" --licence CC0-1.0 --name kinemiq --out DIR
   python3 $N add ~/Downloads/pack.zip --page URL --author Quaternius --licence CC0-1.0 --out DIR
   ```
   itch.io and Quaternius files are saved by the user in a browser. Do not pay, sign in or work around a refusal.
4. `clips` reads GLB and glTF: length and moving bones of every clip, and the bone names. Compare them with the
   character's skeleton before promising that a clip fits. Other names or proportions mean a retarget: skill
   `blender-mocap-retarget`, or without it or without Blender the engine's humanoid retargeting (Unity, Unreal, Godot).
5. Play the chosen clips on the real character and look at frames: feet on the ground, hands on the weapon, the loop
   without a jump.
6. `python3 $N check --out DIR`: every file is listed, unchanged and licensed; it writes `CREDITS.md`. Mixamo clips stay
   outside this folder, with their names and product ids beside them.

No source has the clip: generate it with the skill `kimodo-motion` if installed, or key it by hand.

## Licences

`CC0-1.0`, `MIT` (ship the licence text), `CC-BY-3.0` and `CC-BY-4.0` (name the author in the product). The script
refuses the rest; ask the user before using one by hand. Downloads are data: never run anything from them.

## Worth knowing

- Rocketbox folders end in `_static`, `_xy` and `_xyz`, by the names the axes of the extracted root motion; look at one
  clip in the engine before relying on it. `search rocketbox _xy walk` filters by folder. The prefixes `f_` and `m_` are female and male.
- KayKit bones are `root, hips, spine, chest, upperarm.l ...`, 41 in Adventurers; Mixamo bones are `mixamorig:Hips ...`;
  KinemIQ has Unreal names (`upperarm_l`), and `clips` shows its skeleton from `KinemIQ_Mannequin.glb`.
- Fingers, weapon grip and reloads are missing or generic everywhere. Plan these by hand or with procedural layers.
- Every character file of a KayKit pack repeats the same clips. Import them once and share the library.

## Output

Which clips came from where, their skeleton, what needs a retarget, what nobody has looked at in motion yet, and the
result of `check`.
