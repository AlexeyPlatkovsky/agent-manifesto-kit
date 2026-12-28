# ElevenLabs transcription

Transcription of recordings the user may send to ElevenLabs.

```sh
agentkit sync elevenlabs-transcription --provider codex,claude --dry-run
agentkit sync elevenlabs-transcription --provider codex,claude
```

| You need | Skill |
| --- | --- |
| A transcript of audio or video | `elevenlabs-speech-to-text` |
| Sign-in and output of the CLI | `elevenlabs-shared` |

Use this for a transcript from audio. For timing a known script against a take, use `elevenlabs-forced-alignment` of the voiceover group.

The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli). `elevenlabs-shared` holds the rules for sign-in and output that all groups share; it is installed once.
