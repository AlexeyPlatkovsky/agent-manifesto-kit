---
name: elevenlabs-pronunciation-dictionaries
description: "Resolve an existing ElevenLabs pronunciation dictionary and version for a narration."
---

# ElevenLabs pronunciation dictionaries

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs pronunciation-dictionaries list --schema
elevenlabs pronunciation-dictionaries get --schema
elevenlabs pronunciation-dictionaries download --schema
```

Select a dictionary by ID, check the intended language and model support, then pin its version. Phoneme rules work only with eleven_v4, eleven_v4_turbo, eleven_v3 and eleven_flash_v2. Other models skip them and use the default pronunciation, so they need alias rules. Flag affected names and terms when the version changes. Leave the shared dictionary unchanged.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

Run without `--dry-run` to read the requested data. Read-only operations here need no spending approval.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
