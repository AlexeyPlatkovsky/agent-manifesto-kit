# ElevenLabs core

Shared CLI usage, existing voice selection, available models and credit or cost usage for ElevenLabs.

```sh
agentkit sync elevenlabs-core --provider codex,claude --dry-run
agentkit sync elevenlabs-core --provider codex,claude
```

No voice creation, account administration or sharing. Credentials stay in the CLI. The included [license](skills/elevenlabs-shared/LICENSE) credits ElevenLabs CLI, whose generated resource names are used by the kit.

Add just the groups a project needs. The kit installs instructions and local tools. It does not sign in, send data or start generation. Use `elevenlabs --version` and the operation's `--schema` to check the installed [CLI](https://github.com/elevenlabs/cli).
