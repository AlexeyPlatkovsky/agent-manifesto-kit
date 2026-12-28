---
name: elevenlabs-voices
description: "Find an existing authorized ElevenLabs voice and confirm its ID before narration."
---

# ElevenLabs voices

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs voices search --schema
elevenlabs voices get --schema
```

Resolve a display name to one voice_id, then verify the ID against the approved channel or brief. Report ambiguity. Search results do not grant permission to use a voice. This selection excludes voice cloning, sharing and editing.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

Run without `--dry-run` to read the requested data. Read-only operations here need no spending approval.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
