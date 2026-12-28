---
name: elevenlabs-text-to-sound-effects
description: "Create an ElevenLabs sound effect for a cue of known duration. Costs credits: free-sounds finds recorded sounds for free, sfx-creator makes them locally."
---

# ElevenLabs text to sound effects

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs text-to-sound-effects convert --schema
```

Agree on the cue, duration, prompt and loop requirement. Set model_id to eleven_text_to_sound_v3: the API default eleven_text_to_sound_v2 is removed on March 1, 2027. Verify the model limits, then listen at the cut and both sides of a loop. Keep an unmixed version.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
