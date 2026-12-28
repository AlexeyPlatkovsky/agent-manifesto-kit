---
name: elevenlabs-shared
description: "Check ElevenLabs CLI authentication, input and output conventions before using a speech or audio resource."
---

# ElevenLabs shared

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

Use `elevenlabs auth login` in a trusted terminal if the user wants to sign in.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs <resource> --schema
elevenlabs <resource> <method> --schema
```

`elevenlabs --help` lists the resources. The root `elevenlabs --schema` prints about 150 kB, so ask for one resource. Use a trusted working directory. The CLI can load a local .env automatically. Prefer an existing keyring login or a secret supplied by the user's environment. Do not put keys in command arguments, transcripts, project files or reports. Choose --format json for structured results. Use --output only for binary operations identified by their schema. Do not forward diagnostic headers or raw request dumps.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

For a requested read, run without `--dry-run`. For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
