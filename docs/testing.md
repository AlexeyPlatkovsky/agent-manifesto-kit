# Testing

## Strategy

Test the catalog and provider rules as focused behavior, then exercise adoption and CLI
handoffs through filesystem-backed tests. Keep the shipped product and its project-local
workshop boundary visible in manual checks.

## Test Levels

| Level | Scope | Tooling |
| --- | --- | --- |
| Unit | Catalog scanning, provider destinations, portability rules | Node test runner, compiled TypeScript |
| Integration | Adoption into temporary project roots, conflict behavior, bundle extras | Node test runner and filesystem fixtures |
| End-to-end | Built CLI commands and supported AI-CLI handoff paths | `npm test`; focused child-process tests |

## Running Feature Scenarios

Run `npm test` from the repository root. This builds TypeScript first and then runs the
Node test suite. Manual checks should use a temporary consumer project and confirm that
adoption writes only the provider target paths and expected bundle extras. Record feature
verification scenarios and evidence in the relevant Taskpilot feature item.

## Coverage Expectations

- Every supported capability type and bundle item is discoverable.
- Provider destinations and mechanical transforms are covered.
- Adoption covers clean targets, existing targets, `--force`, bundles, and bundle extras.
- AI-assisted adaptation covers the actionable prompt, complete file context, and child
  process invocation behavior; the corresponding evidence belongs in Taskpilot.
- Ingest covers skill folders, Claude agents, Codex TOML agents, bundle targets, canonical
  path rewriting, duplicate and name-clash refusal, and missing descriptions.
- Sync covers native layouts for both providers, the lock file, update-in-place, local-edit and
  unowned-file protection, `--force`, item removal, runs for one provider, `--drop-provider`, and `--dry-run`.
- `test/sync-migration.test.js` syncs old lock files with every former name; `test/bundle-lists.test.js` checks that a
  bundle has or recommends each skill its skills name, that the portable bundles share skills without conflicts, and that
  removing one leaves the others whole.
- Bundle scripts with logic of their own are tested from the Node suite: the
  `self-reflection` session digest, Stop hook and installer run against synthetic Claude Code and Codex logs (skipped
  when `python3` is unavailable). Coverage includes private pending-tool state, partial/truncated
  logs, bounded summaries, native adoption/sync, executed hook wrappers, default/shared settings,
  preview, installation/removal, unrelated-hook preservation and invalid threshold flags.
- `test/skill-format.test.js` checks every shipped and workshop skill: `SKILL.md` size (8192 bytes),
  frontmatter that a strict YAML parser accepts, description length, name, and links to existing files.
- Adoption option parsing covers space/equals provider forms and rejects malformed arguments
  before writing. Package preview checks that Python bytecode is excluded from `collection/`.
  Temporary packaging fixtures retain the real manifest's package-selection fields but omit
  lifecycle scripts: npm 10.8.2 runs `prepare` during pack despite `--ignore-scripts`, and these
  fixtures intentionally have no Git repository for the hook-configuration command.
- Filtered list views cover the default catalog, exact lowercase selectors, bundle item
  summaries, empty results, invalid selectors, extra arguments, and unknown flags.

## Software and ElevenLabs bundle validation

`npm test` installs both native provider layouts in temporary directories. Soft Dev tests use
a fake Claude CLI for permission rules, login routing, partial failures, cancellation and usage.
Voiceover fixtures exercise per-phrase costs, mismatched text, take numbering, timing, missing audio
and stale inputs. These tests require no account or paid generation.

Maintainers with the [ElevenLabs CLI](https://github.com/elevenlabs/cli) on PATH can refresh the resource
names from the repository root. Run `node .claude/scripts/refresh-elevenlabs.mjs` for the diff and list
of excluded operations. Check each changed operation with `elevenlabs <resource> <method> --schema`.
After review, repeat the command with `--apply <preview-id>`. A different diff requires a new preview.
Run the preview again and expect no changes, then run `npm test`. Check the handwritten
`video-voiceover` examples independently with `--dry-run`. The tool never replaces that workflow.

## CLI Update Validation

`test/update.test.js` runs the built CLI against isolated fake npm executables. It covers fixed
global/latest arguments, inherited output, failure exit codes, missing npm, interruption,
argument rejection and non-mutating help/version. Tests perform no real global install or
registry request. Windows uses an npm `.cmd` shim; the POSIX signal-specific test is skipped
there. Actual registry access and global write permissions remain installation-environment concerns.

## Blender Bundle Validation

The Blender tests cover task-state evidence invalidation, repair ceilings, unknown/duplicate
usage, exact export requirements, provider sync and nested workflow packaging. Python script
tests use `python3`; Blender fixture tests use `BLENDER` or an executable on `PATH`. Run
`BLENDER=/path/to/blender npm test` to include actual headless motion/export fixtures; without
Blender those tests are reported as skipped. A release validation claiming Blender coverage
must record its version and run those fixtures. Local fixture validation uses Blender 5.2.1 LTS.

The pending 1.6.0 release adds real mesh fixtures for `mesh_report.py`: evaluated topology,
connected components, adjacent-face exclusion, self-overlap, transformed surface pairs,
empty/excluded scopes and invalid object names. `--organic` enforces mesh health, one
component and zero self-overlaps; legacy `--strict` remains compatible, with surface-pair
gates enabled only by explicit `--pairs`. JSON persists the counts and marks unrun
self-overlap checks with `null`. Zero-face organic meshes fail; requested pairs lacking a
surface yield `null` (`not_tested`) and fail strict gates. BVH surface checks do not prove
absence of containment.
Instruction reviews cover the 1.6.0 geometry, provenance, animated-review and freezing rules.

Since 3.0.0 the Blender files `blender-checks`, `blender-film-director`, `blender-model-from-sheet`,
`blender-realistic-model`, `blender-voxel-character`, `game-art-skills` and `kimodo-motion` run one real scene per
script. The film test draws a short shot in layers and compares it with one-pass renders: neutral settings may differ by at most
2 of 255, and ink, lamp and haze set to zero must match a film that was drawn without them. A small scene swings a leg from
behind to above the hip and fails when the knee or the shin turns round. One frame with motion blur checks that
`after_camera` follows every sub-frame. 3.0.0 and 3.0.1 were validated with Blender 5.2.1 LTS and 5.3.1, Node 24.18 and macOS;
the test files are independent and can run at the same time.

Record Node/npm versions and Blender availability with test totals. Historical 1.5.0 validation:
Blender availability produces 99 passing tests; without Blender, its parent test is skipped
and the 11 nested cases are not registered, producing 87 passes and one skip (88 total).
The original CI failure used Node 20.20.2/npm 10.8.2; the initial local pass used
Node 24.18.0/npm 11.16.0. A pass on one toolchain does not establish a pass on the other.

Instruction evaluation and scenario acceptance review test changed instruction
artifacts separately from script execution. Neither these tests nor the audit establish a
specific percentage saving or quality equivalence between model/effort presets.

## Environments

- Local development: Node.js 20 or newer with dependencies installed via npm.
- CI/release: GitHub Actions using the workflow's pinned Node version, `npm ci`, and
  `npm test`.
- Adoption checks: isolated temporary directories representing consumer projects.

## Quality Gates

- TypeScript compilation succeeds.
- The full `npm test` command succeeds.
- Product-output changes keep `package.json`, `package-lock.json`, and `CHANGELOG.md`
  aligned unless release bookkeeping is explicitly deferred.
- Review confirms that workshop assets do not enter the runtime product catalog.
