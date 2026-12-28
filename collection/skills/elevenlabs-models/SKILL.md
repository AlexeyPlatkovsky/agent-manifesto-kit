---
name: elevenlabs-models
description: "Check which ElevenLabs models support the requested language and audio operation."
---

# ElevenLabs models

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs models list --schema
```

Match the requested operation, language, features and length to the available model IDs. Record the chosen ID explicitly for repeatable takes. Check it against the [deprecated models](https://elevenlabs.io/docs/overview/models#deprecated-models): some API defaults have a removal date, so a request without model_id can stop working. Flag unavailable requirements before changing models.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

Run without `--dry-run` to read the requested data. Read-only operations here need no spending approval.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
