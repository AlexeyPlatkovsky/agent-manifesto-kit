---
name: prepare-release-notes
description: Writes the changelog entry for a release from the commits and diffs since the last one. Use when preparing a release or bringing the changelog up to date; does not tag, bump, publish, commit or push.
---

# Prepare Release Notes

1. Find the range: from the latest release tag or the newest version heading in the changelog to `HEAD`, or to the ref
   the user names. If tag and changelog disagree, find out why from history; ask when it stays unclear.
2. Take version and date from the user or the release metadata. Ask when neither gives the version.
3. Read the diffs, not only the messages. Include what changes shipped behavior, also from mixed commits. Leave out
   commits that only touch docs, tests, tooling or release preparation.
4. Write the entry at the top of the project's changelog, in its existing format. Without one, use the format below.

```markdown
## [version] - YYYY-MM-DD

### Added
### Changed
### Deprecated
### Removed
### Fixed
### Security
### Internal
```

- Omit empty categories. The first six are those of [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/);
  `Internal` is for dependency, refactor or build changes that affect shipped behavior or compatibility.
- Write for users: what they can do or must change now. Put breaking changes and migration steps first. No commit
  hashes, authors, credentials, private URLs or incident details.
- Keep earlier entries as they are. Replacing an existing entry for the same version, or including uncommitted work,
  needs the user's word.

## Output

The entry, the range used, what was left out and why, and assumptions about version or date.
