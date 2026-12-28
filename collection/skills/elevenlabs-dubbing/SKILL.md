---
name: elevenlabs-dubbing
description: "Submit or check an approved ElevenLabs dubbing project and its target languages."
---

# ElevenLabs dubbing

## Prerequisites

If the [ElevenLabs CLI](https://github.com/elevenlabs/cli) is missing, offer the user `npm install -g @elevenlabs/cli`. Verify with `elevenlabs --version`. Command names checked against 1.20.0.

For authentication and output formats see `elevenlabs-shared` if installed. Otherwise use an existing login in a trusted working directory. Keep credentials outside project files and arguments. Use `--format json` for structured results and `--output` for binary results when supported by the schema.

## Procedure

Inspect the installed schema for required inputs and response type.

```sh
elevenlabs dubbing project create --schema
elevenlabs dubbing project get --schema
elevenlabs dubbing project list --schema
elevenlabs dubbing project language create --schema
elevenlabs dubbing project language get --schema
elevenlabs dubbing project language list --schema
```

Check rights to dub the source and use the voices. Set model_id (dubbing_v2.5 is current, and a project cannot change it later) and give source and target language as BCP-47 tags. Record the project_id immediately and poll `project get` until `ready`. Add a language with `project language create`, or pass target_language when creating the project. Poll `project language get` until `completed`: `outputs` then holds signed URLs for the FLAC audio and the WebVTT subtitles, valid for about an hour. The response has no video, so put the audio on the picture yourself. Retry a failed language on the same project, because a new project is charged again. The older `dubbing create`, `dubbing get` and `dubbing list` are deprecated. Check duration, speaker identity and translations before approval.

Replace `--schema` with the reviewed inputs and `--dry-run` for local validation. Keep the preview private. A dry run gives no price or account entitlement.

## Boundaries

`project get`, `project list`, `project language get` and `project language list` only read status and need no spending approval. `project create` charges one language up front, which the first language uses. Each further `project language create` is charged separately. For uploads and billable jobs, confirm the content, applicable rights and spending limit. After approval run once without `--dry-run` and save the response under a new name. Check the existing request or job before retrying an uncertain result.

## Output

Report the operation, relevant IDs, and whether the result is a local plan or a verified response. Name saved files and outstanding checks. Omit secrets and private payloads.
