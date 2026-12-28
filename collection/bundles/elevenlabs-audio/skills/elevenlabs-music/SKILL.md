---
name: elevenlabs-music
description: "Prepare an ElevenLabs music cue from a cleared brief or composition plan. Costs credits: local-music-gen makes music locally for free."
---

# ElevenLabs music

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs music compose --schema
elevenlabs music compose_detailed --schema
```

Specify duration, sections and the speech intervals to leave clear. Set model_id to music_v2_5: the API default music_v1 is removed on January 31, 2027. Send the body as `--json '{"prompt":"...","model_id":"music_v2_5"}'`: with single flags CLI 1.20.0 stops and asks for the deprecated music_prompt fields. Confirm permitted use for the release. Check the actual length and transitions in the mix. Keep the music separate from narration.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
