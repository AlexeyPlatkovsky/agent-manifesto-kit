---
name: elevenlabs-speech-to-speech
description: "Convert an approved performance into an authorized target voice with ElevenLabs."
---

# ElevenLabs speech to speech

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs speech-to-speech convert --schema
```

Confirm permission for both source recording and target voice. Set model_id to eleven_voice_changer_v2: a request without it uses the deprecated English-only eleven_english_sts_v2. Split a recording longer than 5 minutes. Bind audio and voice_id to their revisions. Compare pacing and intelligibility against the source before replacing any editorial selection.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
