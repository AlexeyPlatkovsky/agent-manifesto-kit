---
name: elevenlabs-text-to-speech
description: "Render one approved passage with an authorized ElevenLabs voice. Use for one clip. For a series of versioned takes choose a phrase tracking workflow."
---

# ElevenLabs text to speech

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs text-to-speech convert --schema
elevenlabs text-to-speech convert_with_timestamps --schema
```

Set voice_id, text and model_id explicitly. For timed delivery use convert_with_timestamps. Decode audio_base64 separately and keep the original and normalized alignment distinct. Null alignment means timing is unavailable. Keep each take under a new ID.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
