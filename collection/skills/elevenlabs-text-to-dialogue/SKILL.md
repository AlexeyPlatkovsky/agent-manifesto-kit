---
name: elevenlabs-text-to-dialogue
description: "Produce an approved multi-speaker dialogue with ElevenLabs."
---

# ElevenLabs text to dialogue

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs text-to-dialogue convert --schema
elevenlabs text-to-dialogue convert_with_timestamps --schema
```

Build ordered inputs from speaker IDs and exact lines. Set model_id explicitly: the API default is eleven_v3, the ElevenLabs docs recommend eleven_v4. Keep one request within 2,000 characters over all inputs and 10 voices, and split longer scenes. Check consent for every voice. Preserve turn order and take IDs, and verify speaker boundaries against the returned timing. Flag missing timing.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
