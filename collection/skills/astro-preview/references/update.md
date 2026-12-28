# How the wiki update works

`update` creates a detached git worktree of HEAD in a temporary folder and runs `claude -p` there with the manifest's
`model` and `effort` (configuration defaults in [references/manifest.md](manifest.md)), tools limited to
reading and to editing `docs/wiki/**`. Only the wiki folder is copied back; anything else the agent changed is
discarded with the snapshot. The prompt carries the page structure, so a flat wiki is sorted into sections on its next
update: the model writes the new page and leaves the old one empty, and the updater deletes the empty one. Main sections, and
pages emptied without as many new ones, are kept. Then `.state.json` is written and `git commit -- docs/wiki` commits the wiki alone, so
the user's staged or unstaged work stays as it was. It refuses while `docs/wiki` has uncommitted edits and is a no-op
when no commit outside the wiki followed the processed one. A project can be a subfolder of its repository: commands
use `--project` (as registered in Astro) or the nearest folder holding a manifest. The snapshot skips LFS downloads
and checkout hooks. Before writing, it checks that the branch, the committed wiki and the working wiki did not change
while the agent ran; otherwise it writes nothing. Only wiki files tracked at the processed commit can be deleted; if
the commit fails, the files it wrote are restored.

`hook install` appends a block marked with the project folder (several projects in one repository each keep their
own) to `.git/hooks/post-commit` and `post-merge`, keeping existing hook content. With a hook manager
(`core.hooksPath`) or a non-shell hook it refuses and prints the line to add there (`--force` overrides). It acts only
on `main`/`master` in the main checkout, outside rebases and merges, not for its own or the roadmap hook's commits,
and only when `autoUpdate` is true. It detaches and logs to `.git/astro-wiki.log`; a per-project lock prevents
parallel runs. Unattended runs need a `claude` login (`claude auth login`, or `claude setup-token` with
`CLAUDE_CODE_OAUTH_TOKEN` in the hooks' environment). A failed run writes nothing; the error is in the log (hook) or
on stderr. `ASTRO_CLAUDE` overrides the `claude` executable (tests use a fake).

