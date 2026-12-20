# ElevenLabs audio

Sound effects, music and speech isolation for a production.

```sh
agentkit sync elevenlabs-core elevenlabs-audio --provider codex,claude --dry-run
agentkit sync elevenlabs-core elevenlabs-audio --provider codex,claude
```

Select this group when a cut needs an isolated track, a music bed or sound cues. Keep sources and mixes separate.

The core group provides the shared CLI reference. Each resource also includes a fallback for a standalone installation. The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli).
