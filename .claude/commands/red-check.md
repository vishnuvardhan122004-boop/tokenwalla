---
description: Prove the new tests fail without the change and pass with it, then run both full suites
---

Red-check the change: $ARGUMENTS (a base ref; default `HEAD~1`).

## 0. Commit first

`git status` must be clean. If it isn't, commit the change first.
`git checkout HEAD -- path` restores the last **commit**, so on an uncommitted
fix it silently erases the fix (2026-10-05). If the change spans several
commits, pass the commit before them as the base (`git merge-base origin/main
HEAD` for a whole branch).

## 1. Split the diff

`git diff --name-only <base> HEAD`:

- **tests:** `backend/**/tests*.py`, `src/**/*.test.js`
- **source:** everything else that the tests exercise (skip docs, ROADMAP,
  migrations only if no test reaches them)

Name the new or changed tests and the source files. If there are no tests,
stop: the change isn't done.

## 2. Red

Put the OLD source in, keep the NEW tests:

```bash
git show <base>:path > path      # each source file; a file new in this change: rm it
```

Run only the new tests:

```bash
cd backend && python manage.py test app.tests_x.SomeTests
CI=true npx react-scripts test --watchAll=false src/path/x.test.js
```

They **must fail**, on an assertion about the new behaviour and not an
ImportError or a missing fixture. Paste the failing lines. A test that passes
here proves nothing: say so and fix the test.

## 3. Green

```bash
git checkout HEAD -- <the source files>
git status    # must be clean again
```

Grep one distinctive line of the fix to confirm it is back, then rerun the same
tests: they pass.

## 4. Full suites

```bash
cd backend && python manage.py test -v 2 2>&1 | tee "${TMPDIR:-/tmp}/redcheck.log" | tail -5
grep -c graph.facebook.com "${TMPDIR:-/tmp}/redcheck.log"    # must be 0: a thread escaped (trap 1)
CI=true npx react-scripts test --watchAll=false 2>&1 | tail -8
```

In a worktree, use the main checkout's `backend/venv/bin/python` with
`SECRET_KEY=ci-test-secret-key DEBUG=True DATABASE_URL=sqlite:///test.db
USE_REDIS_CACHE=False`.

Report: red output, green, the two full counts and the change from the CLAUDE.md
"Testing" line. If the counts moved, update that line in the next commit. Any
failure: stop and ask Vishnu.
