# Session-log providers

Facts about the logs `scripts/providers.py` reads. The layouts are the providers' internal formats, checked in December 2026 with Codex 0.179, Claude Code 2.1.358 and agy (Antigravity CLI) 1.6.4; Codex JSONL carries no format version. A layout change can show up as an `Unrecognized/incomplete` warning, a halting `Invalid record` error, or evidence that is silently missing: treat versions you have not checked as a coverage gap.

## Roots and project selection

| Provider | Default root | Session files | Project selection |
| --- | --- | --- | --- |
| `codex` | `$CODEX_HOME/sessions` and `$CODEX_HOME/archived_sessions` (or `~/.codex`) | `*.jsonl`, `*.jsonl.zst` | first `session_meta.cwd` |
| `claude` | the `projects` folder of `$CLAUDE_CONFIG_DIR` (by default `~/.claude`) | `<folder>/<session>.jsonl`, `<folder>/<session>/subagents/agent-<id>.jsonl` (with `.meta.json`) | recorded `cwd`; the folder name, the launch directory with other characters turned into `-`, only prefilters |
| `agy` | `~/.gemini/antigravity-cli` | `brain/<id>/.system_generated/logs/transcript_full.jsonl` | workspace URIs in `conversation_summaries.db`, opened read only |

`--logs provider=<directory>` replaces all default roots: a provider without a `--logs` entry is not read, and a `--logs` entry for a provider excluded by `--provider` is ignored. A bare directory is a Codex root. A Claude root must be the `projects` folder or one project folder; a Claude configuration directory produces a warning.

Codex compresses a log that nobody wrote to for 7 days to `.jsonl.zst` and deletes the `.jsonl`; resuming the session turns it back. The helper reads both forms and counts offsets in the uncompressed bytes, so checkpoints stay valid. It needs Python 3.14+ or the `zstd` command (`brew install zstd`); without them a warning gives the number of logs left out. A log being read is unpacked into a private temporary file, which can take some gigabytes for a very long session and is deleted at the end.

## Sessions

| Provider | Session ID | Parent | Subagent |
| --- | --- | --- | --- |
| `codex` | `session_meta.id` | `parent_thread_id`, `forked_from_id` or the spawn source | parent thread or subagent source |
| `claude` | file name; subagents use `agentId` | forks: the session whose records were copied first; subagents: the session folder | file under `subagents/` |
| `agy` | conversation ID | `parent_conversation_id` | a parent or a nesting depth above 0 |

A Claude fork starts with copies of its parent's records, which keep the parent's `sessionId`. Claude also copies the parent's subagent transcripts into the fork's folder; such a copy is the session `<agentId>@<fork session>`.

## Evidence

| Provider | Emitted | Left out | Inherited context |
| --- | --- | --- | --- |
| `codex` | messages, function and custom tool calls and outputs, turn context, task start, completion and interruption | reasoning, `item_completed` duplicates, instruction blobs in metadata and context events | copied history: records of a forked subagent below `subagent_history_start_ordinal`, or, in older logs without it, before the child's start time |
| `claude` | user and assistant text, `tool_use`, `tool_result`, compaction boundaries, API errors | thinking blocks, attachments (injected instructions), meta messages, API request copies, file history and bookkeeping records, records written again (a UUID already in the file, or an assistant record with only blocks its message already had; `prepare` lists them as the range's `repeats`) | records copied into a fork, a subagent copy's records, the summary after a compaction |
| `agy` | user input, planner text and tool calls, tool result steps, checkpoints | `thinking`, system messages, copied conversation history | checkpoint summaries and copied history |

agy tool results carry no call ID. The helper pairs each result with the next unanswered call of the latest planner step and marks it `paired_by: order`. Unanswered calls of earlier steps are dropped, so they do not shift later pairs; within one step, a missing result shifts the step's remaining results onto the wrong calls.

## Usage

| Provider | One usage record per | Normalisation |
| --- | --- | --- |
| `codex` | `response_id` of the session's `token_usage_record` | input minus cached input; conflicting duplicates stop the metrics |
| `claude` | assistant message ID | a message is split over several records whose `output_tokens` grows; the field maximum is charged once, to the batch holding the message's first record; a message cut by a batch boundary (a session still writing, or `--limit`) is charged at the value known then |
| `agy` | planner step | cache writes and reasoning are not logged (null) |

## Known coverage gaps

- A Codex fork made by the user (`history_base`) refers to its parent's records instead of copying them: read the parent for the context.
- Claude Code deletes transcripts after `cleanupPeriodDays` (30 days by default).
- agy conversations without a transcript and transcripts without a summary row are named in warnings and cannot be reviewed.
- agy rewrites a conversation when `agy conversations compact` shrinks it; a reviewed prefix then no longer matches.
- The legacy Gemini CLI and the Antigravity IDE data are not read.
