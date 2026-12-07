---
name: build-all
description: Build every unfinished milestone of the truck routing app in one run, without stopping between milestones.
disable-model-invocation: true
---

Build all remaining milestones in order, in this session, without waiting for
the maintainer between them.

## Before starting

Run `bash scripts/preflight.sh`. If it reports anything missing, list what the
maintainer must fix and stop. Do not start a run that will stall halfway.

## For each unchecked milestone in `PROGRESS.md`, in order

1. Read the milestone in `docs/MILESTONES.md`, the SPEC.md sections it names,
   and the Notes in `PROGRESS.md`.
2. Build it with its tests. Stay inside its scope.
3. Run `bash scripts/check.sh` and every "done when" item. Fix failures.
4. Have the `spec-reviewer` agent compare the milestone's code against the
   SPEC.md sections it names. Fix every correctness gap, then rerun the checks.
5. Tick the milestone in `PROGRESS.md`.
6. Append a section to `docs/BUILD_LOG.md` for this milestone:
   - evidence for each "done when" item (command and output, or screenshot path)
   - decisions made where SPEC.md was silent
   - anything not done, and why
   - a plain-language explanation of how the new code works, under 15 lines
7. Commit with a message that names the milestone.
8. Go straight on to the next milestone.

## When SPEC.md is silent or unclear

- If it affects rating, ranking, ETAs or which weather value is used: stop and ask.
- Otherwise choose the simplest option consistent with the rest of SPEC.md,
  record it under Notes in `PROGRESS.md` and in the build log, and continue.

## Stop early only if

- a rule-affecting gap in SPEC.md needs the maintainer's decision (above)
- a provider rejects the key or is unreachable after a retry
- the same check still fails after three different fixes

When stopping early, say exactly what is needed. Because progress is saved in
`PROGRESS.md`, running `/build-all` again resumes from the first unchecked
milestone.

## Limits that still apply

- Never fake provider data outside tests to get past a failure. The only generated data outside tests is the labelled demo weather source (SPEC 5).
- Do not deploy and do not push. Milestone 7 prepares hosting only.
- If screenshots cannot be taken in this environment, say so in the build log
  for milestones 5 and 6 and list the screens the maintainer must check by hand.
  Do not claim visual checks that were not done.

## Final report

- Which milestones were completed in this run
- The SPEC section 13 checklist with each box marked done, not done, or
  needs the maintainer (hosting, demo)
- Every decision recorded in Notes
- What the maintainer should check by hand first
