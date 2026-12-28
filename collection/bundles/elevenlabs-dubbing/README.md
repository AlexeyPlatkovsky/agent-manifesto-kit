# ElevenLabs dubbing

Dubbing job tracking and speech-to-speech conversion for approved material.

```sh
agentkit sync elevenlabs-dubbing --provider codex,claude --dry-run
agentkit sync elevenlabs-dubbing --provider codex,claude
```

| You need | Skill |
| --- | --- |
| A video in another language with the same speakers | `elevenlabs-dubbing` |
| A recording in another voice | `elevenlabs-speech-to-speech` |
| Sign-in and output of the CLI | `elevenlabs-shared` |

Choose the target language and verify rights to the source and the voice first. Preserve job IDs to avoid duplicate work.

The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli). `elevenlabs-shared` holds the rules for sign-in and output that all groups share; it is installed once.
