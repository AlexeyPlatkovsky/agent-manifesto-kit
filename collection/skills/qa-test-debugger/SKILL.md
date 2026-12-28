---
name: qa-test-debugger
description: Reproduces, diagnoses and minimally fixes failing or flaky automated tests, with evidence whether the cause is the product, the test, data or the environment. Use for a red or unstable test; for new coverage use test-writer, for judging a suite that passes use test-review.
---

# QA Test Debugger

A test is changed only when the test is wrong. Deleted or weakened assertions, refreshed snapshots, longer timeouts and
retries hide product defects. They need evidence that the expected behavior changed or the test was incorrect.

1. Reproduce with the narrowest command, in the environment that failed where possible. For a flaky test, repeat it
   and vary order, parallelism and timing until you have a failure rate to compare with after the fix.
2. For what only the live page shows, use the `playwright-cli` skill or the browser of your tool. If the failure does not
   reproduce, work from artifacts: trace, video, log, CI settings, recent changes. Say that the diagnosis is
   indirect.
3. Classify the cause: product defect, test defect, selector drift, fixture or data, environment, timing, or unknown. When
   `.claude/conventions/qa-verification.md` is installed, it also says which evidence to record.
4. Fix the cause when it is clear and within the task. For a product defect outside the task, report it and leave the
   test red. With an unknown cause, report what was ruled out instead of trying changes.
5. Run the test again, a flaky one as often as before, and the tests that share the changed code or fixture.

## Output

`Skill: qa-test-debugger - output below`, then the test and command, how it was reproduced, the cause class with its
evidence, files changed and why, the runs after the fix, and the remaining risk or blocker.
