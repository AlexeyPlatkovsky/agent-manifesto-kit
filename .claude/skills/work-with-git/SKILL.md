---
name: work-with-git
description: "Project-local Git rules for every feature or bug fix: whether the current branch fits, creating and publishing a feat/amk-NNN or fix/amk-NNN branch, and explicit commit or push requests. Use before implementation and for any Git state change."
---

# Work With Git

`AGENTS.md` (Work Standards) owns the branch names, the commit and push permissions and the rule for bugs found on a
feature branch. This skill is the procedure.

## Branch Decision

1. Look at `git status --short`, `git branch -vv` and the Taskpilot item for the work.
2. The current branch fits when its `amk-NNN` is the requested item, or that item's parent, child or linked record:
   continue on it and say why.
3. On `main` or an unrelated branch, ask whether to create a branch or continue. If uncommitted changes would be
   carried or lost by a switch, ask what to do with them.
4. No suitable item: propose one and wait for approval.

## Branch Creation

`git fetch origin`, then create from `origin/main`, or from the base the user names:
`feat/amk-NNN-<slug>` for a feature, `fix/amk-NNN-<slug>` for a bug, with a three-digit number. Publish only the new
reference with `git push --set-upstream origin <branch>`; if the base is ahead of the remote, ask first, because the
push would publish work commits. Other names are rejected by `.githooks/pre-push`.

## Commits And Pushes

- Commit or push work only on an explicit request. Stage the task's files by name and read
  `git diff --cached --name-only` before committing. The message says why.
- Discarding, resetting, cleaning, stashing, rebasing, merging and history rewriting need the user's word for that
  operation. A force push additionally uses `--force-with-lease`.
- A failed Git command: find the cause and fix it when the fix is local and loses nothing (a stale ref, a missing
  upstream). Conflicts, rejected pushes and authentication go to the user with the exact error.

## Output

`Skill: work-with-git - output below`, then the branch and upstream, what was done and on whose approval, the commit
hash or pushed reference if any, and whether the working tree is clean.
