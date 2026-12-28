# NOTICE

This collection contains skills and agents derived in part from third-party open-source work. The attributions below cover those derivations. Original authors retain copyright over their original work; derivative content in this collection is provided under the same license terms unless explicitly relicensed.

## ElevenLabs resource names

The curated ElevenLabs groups use command and resource names from
[ElevenLabs CLI](https://github.com/elevenlabs/cli) 1.20.0, Copyright (c) 2026 Elevenlabs.
The [MIT license](bundles/elevenlabs-core/skills/elevenlabs-shared/LICENSE) accompanies the core skill.
The instructions, the take workflow and the refresh utility were written for this collection.

## blender-film-director

- **Source:** `film-director` by NoCodeHack — https://github.com/nocodehack/film-director, Copyright 2026 NoCodeHack.
- **License:** Apache License 2.0; the text and the notice are in `skills/blender-film-director/LICENSE` and `NOTICE`.
- **Nature of derivation:** Based on its idea and working method, and changed. Adapted: the time tools (`ease`, `mix`, `late`, `swing`, `path`) and the walk with locked feet in `scripts/blender/filmkit/`, the idea of camera limits in `scripts/checks.py`, and some advice in `SKILL.md` and `references/story.md`. The Blender renderer, the film kit, the checks and the starter film are new. The upstream pictures, voice and sound-search scripts are not carried over.

## compare-page

- **Source:** three.js r187 — https://github.com/mrdoob/three.js: the files in `assets/lib/` are unmodified copies of the
  core build, `GLTFLoader`, `BufferGeometryUtils` and `SkeletonUtils`.
- **License:** MIT; the text is in `skills/compare-page/assets/lib/LICENSE`.

## frontend-impeccable-design

- **Sources:**
  - `frontend-design` skill by Anthropic — https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md
  - `impeccable` skill by Paul Bakaus — https://github.com/pbakaus/impeccable (the `shape`, `craft` and `polish` sub-command lineage and the shared design laws); `impeccable` is itself derived from Anthropic's `frontend-design` skill
- **License:** Apache License 2.0 for both.
- **Nature of derivation:** Generative aesthetic guidance distilled from the Anthropic upstream and the `impeccable` shape, craft and polish references. The former `frontend-impeccable-polish` skill is merged into it. Routing, sub-commands, loader scripts, and runtime dependencies are not carried over. Procedure, design laws, AI-slop list, and output contract are rewritten for this collection's single-file skill format.

## frontend-audit

- **Source:** `impeccable` skill by Paul Bakaus — https://github.com/pbakaus/impeccable (specifically the `audit` sub-command reference)
- **License:** Apache License 2.0
- **Nature of derivation:** Diagnostic checklist adapted from the `audit` sub-command, rewritten as a guide-only single-file skill. WCAG criterion references are independently verifiable; no upstream tool-invocation or script content is carried over.

## kimodo-motion

- **Sources:**
  - kimodo.cpp by the LocalAI team — https://github.com/localai-org/kimodo.cpp (commit `ed8a931`): the key-pose patch modifies its sources; the SOMA30 joint names, parents and offsets in `scripts/kimodo_motion.py` are copied from its `scripts/export_glb.py`.
  - Kimodo by NVIDIA — https://github.com/nv-tlabs/kimodo: the constraints JSON format and the full-body/end-effector conditioning the patch follows; the skeleton definitions kimodo.cpp copied.
- **License:** Apache License 2.0 (kimodo.cpp and NVIDIA Kimodo code). Model weights are not included; they carry the NVIDIA Open Model License and the Meta Llama 3 Community License.
- **Nature of derivation:** The patch adds key-pose constraint input to kimodo.cpp's native generator. Generation helpers, gates, residual easing, sheets and the Blender scripts are original to this collection.
