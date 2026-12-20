---
name: elevenlabs-dubbing
description: "Submit or check an approved ElevenLabs dubbing job for one target language."
---

# ElevenLabs dubbing

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs dubbing create --schema
elevenlabs dubbing get --schema
elevenlabs dubbing list --schema
```

Check rights to dub the source and use the voices. Specify source and target language. Record the dubbing_id immediately. Poll the existing job with get. Obtain the rendered media from the approved job in the dashboard. Check duration, speaker identity and translations before approval.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

Use `get` or `list` for read-only status without a separate spending approval. Only `create` starts a job. For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
