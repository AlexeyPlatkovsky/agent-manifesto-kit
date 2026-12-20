# ElevenLabs transcription

Transcription of recordings the user may send to ElevenLabs.

```sh
agentkit sync elevenlabs-core elevenlabs-transcription --provider codex,claude --dry-run
agentkit sync elevenlabs-core elevenlabs-transcription --provider codex,claude
```

Use this for a transcript from audio. For timing a known script against a take, use the forced alignment skill in the voiceover group.

The core group provides the shared CLI reference. Each resource also includes a fallback for a standalone installation. The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli).
