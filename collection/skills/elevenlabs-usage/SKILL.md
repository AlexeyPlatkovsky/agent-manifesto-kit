---
name: elevenlabs-usage
description: "Read ElevenLabs credit or cost usage for a specified reporting window."
---

# ElevenLabs usage

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs workspace usage get_usage_by_product_over_time --schema
elevenlabs workspace usage get_usage --schema
```

Use `get_usage_by_product_over_time` for a workspace billed in credits and `get_usage` for one billed by cost (Enterprise). The older `elevenlabs usage get` is deprecated. start_time and end_time are Unix milliseconds. Set interval_seconds, for example 86400 for daily rows: usage by product defaults to 60 seconds, and cost usage accepts only whole UTC days. Record the exact window, time zone, filters and total. Account-level usage may include parallel jobs. Attribute a charge to a take only with matching evidence.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

Run without `--dry-run` to read the requested data. Read-only operations here need no spending approval.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
