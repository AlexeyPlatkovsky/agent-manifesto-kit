# Assets

Where to get sounds, music, 3D models, PBR textures, skies and animation clips, or how to make them locally, with the
licence of every file on record.

```bash
agentkit sync assets --provider claude,codex
```

## Contents

| You need | Skill | Source |
| --- | --- | --- |
| A recorded sound | `free-sounds` | Pixabay, Freesound, OpenGameArt, Kenney, archive.org |
| A sound effect that nobody recorded, a loop, a layered sound | `sfx-creator` | Stable Audio 3 on this computer; the library, loops and layers need the sfx-factory, a private tool of the kit's author |
| Music | `local-music-gen` | Generated on an Apple-silicon Mac |
| A check of audio without listening | `local-audio-review` | Quality scores, loudness, spectrogram and tempo, measured locally |
| Textures, skies, models, rigged people | `free-3d-assets` | Poly Haven, ambientCG, Microsoft Rocketbox |
| A ready animation clip | `free-animations` | KayKit, Quaternius, Rocketbox, open motion capture |
| A skeleton for a humanoid, or a clip from Mixamo | `mixamo` | Mixamo, with the user's own token |
| A movement that no library has | `kimodo-motion` | Generated locally from text or key poses |

Each skill also installs alone: `agentkit sync free-sounds`. None of them needs Blender; `mixamo` and `kimodo-motion` use
it for optional steps. `RECOMMENDS.md` lists what goes well with them and what costs money.

`blender-3d` and `blender-film` install some of the same skills. There is one copy of each, and removing one bundle keeps
what another one still lists.
