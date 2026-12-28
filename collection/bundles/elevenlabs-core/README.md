# ElevenLabs core

Shared CLI usage, existing voice selection, available models and credit or cost usage for ElevenLabs.

```sh
agentkit sync elevenlabs-core --provider codex,claude --dry-run
agentkit sync elevenlabs-core --provider codex,claude
```

| You need | Skill |
| --- | --- |
| Sign-in, input and output of the CLI | `elevenlabs-shared` |
| An existing voice and its ID | `elevenlabs-voices` |
| A model for a language and a task | `elevenlabs-models` |
| What was spent in a period | `elevenlabs-usage` |

No voice creation, account administration or sharing. Credentials stay in the CLI. The included [license](../../skills/elevenlabs-shared/LICENSE) credits ElevenLabs CLI, whose generated resource names are used by the kit.

Add just the groups a project needs.

The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli). `elevenlabs-shared` holds the rules for sign-in and output that all groups share; it is installed once.
