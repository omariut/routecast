---
name: next-milestone
description: Build the next unfinished milestone of the truck routing app from PROGRESS.md and docs/MILESTONES.md.
disable-model-invocation: true
---

Build exactly one milestone, then stop.

1. Read `PROGRESS.md`. The first unchecked item is the milestone. If all are
   checked, say so and stop.
2. Read that milestone in `docs/MILESTONES.md` and the SPEC.md sections it names.
   Read the Notes in `PROGRESS.md`.
3. Before writing code, post a short plan: what you will build, the files you
   expect to touch, and any place where SPEC.md is silent or contradictory.
   If there is such a gap, ask and wait. Otherwise continue without waiting.
4. Build it. Write the tests named in the milestone alongside the code. Stay
   inside the milestone's scope.
5. Run `bash scripts/check.sh` and every "done when" item. Fix failures.
6. Have the `spec-reviewer` agent compare the milestone's code against the
   SPEC.md sections it names. Fix every correctness gap it reports, then rerun
   the checks.
7. Tick the milestone in `PROGRESS.md` and add any decision or deviation under Notes.
8. Commit with a message that names the milestone.
9. Finish with a report:
   - the evidence for each "done when" item: the command and its output, or the screenshot
   - anything not done, and why
   - a plain-language summary of how the new code works, in under 15 lines,
     suitable for a code review summary
   - a reminder to run `/clear` before the next `/next-milestone`

If a live provider call is needed and a key is missing, say which variable to
set in `backend/.env` and stop. Do not work around it with fake data in
non-test code. The labelled demo weather source (SPEC 5) is the only exception.
