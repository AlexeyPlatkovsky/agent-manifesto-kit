# ElevenLabs voiceover

Narration with timing, dialogue, forced alignment and pronunciation dictionaries. The local video-voiceover workflow plans phrases and preserves takes.

```sh
agentkit sync elevenlabs-core elevenlabs-voiceover --provider codex,claude --dry-run
agentkit sync elevenlabs-core elevenlabs-voiceover --provider codex,claude
```

Read [video-voiceover](skills/video-voiceover/SKILL.md) for the approved script format, estimates and offline take import. The helper makes no requests. Use an authorized voice and approve the scope of each billable generation first.

The core group provides the shared CLI reference. Each resource also includes a fallback for a standalone installation. The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli).
