# ElevenLabs dubbing

Dubbing job tracking and speech-to-speech conversion for approved material.

```sh
agentkit sync elevenlabs-core elevenlabs-dubbing --provider codex,claude --dry-run
agentkit sync elevenlabs-core elevenlabs-dubbing --provider codex,claude
```

Choose the target language and verify rights to the source and the voice first. Preserve job IDs to avoid duplicate work.

The core group provides the shared CLI reference. Each resource also includes a fallback for a standalone installation. The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli).
