# ElevenLabs audio

Sound effects, music and speech isolation for a production.

```sh
agentkit sync elevenlabs-audio --provider codex,claude --dry-run
agentkit sync elevenlabs-audio --provider codex,claude
```

| You need | Skill |
| --- | --- |
| A sound effect from a description | `elevenlabs-text-to-sound-effects` |
| Music from a description | `elevenlabs-music` |
| Speech without its background | `elevenlabs-audio-isolation` |
| Sign-in and output of the CLI | `elevenlabs-shared` |

Select this group when a cut needs an isolated track, a music bed or sound cues. Every generation costs credits; `RECOMMENDS.md` names free ways to sounds and music. Keep sources and mixes separate.

The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli). `elevenlabs-shared` holds the rules for sign-in and output that all groups share; it is installed once.
