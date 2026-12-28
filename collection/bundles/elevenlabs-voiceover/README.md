# ElevenLabs voiceover

Narration with timing, dialogue, forced alignment and pronunciation dictionaries. The local video-voiceover workflow plans phrases and preserves takes.

```sh
agentkit sync elevenlabs-voiceover --provider codex,claude --dry-run
agentkit sync elevenlabs-voiceover --provider codex,claude
```

| You need | Skill |
| --- | --- |
| A narration of a video, phrase by phrase, with takes | `video-voiceover` |
| One spoken clip | `elevenlabs-text-to-speech` |
| Several speakers | `elevenlabs-text-to-dialogue` |
| Timing of a known text in a recording | `elevenlabs-forced-alignment` |
| Names and terms said right | `elevenlabs-pronunciation-dictionaries` |
| Sign-in and output of the CLI | `elevenlabs-shared` |

Read [video-voiceover](../../skills/video-voiceover/SKILL.md) for the approved script format, estimates and offline take import. The helper makes no requests. Use an authorized voice and approve the scope of each billable generation first. Voices, models and usage are in `elevenlabs-core`.

The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli). `elevenlabs-shared` holds the rules for sign-in and output that all groups share; it is installed once.
