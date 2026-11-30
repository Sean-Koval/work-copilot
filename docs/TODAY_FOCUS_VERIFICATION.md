# Does Today remember the order I pinned?

A person can choose two actions on **Today**, pin them in a specific order, and see the same order the next time they open Work Copilot. Use this check when changing the focus picker, the priorities endpoint, or how daily plans are stored and restored.

| What to find | Where it lives |
| --- | --- |
| Where the user starts | Open `/#today`. **Track waiting / action** adds the second open Atlas action. **Choose today’s focus** opens the picker. |
| What the browser does | The picker submits ordered action IDs and the current revision to `POST /api/priorities`. [Dashboard](../work_copilot/static/app.js) |
| Who owns the decision to save | The handler passes the selection to `Store.set_priorities`. The SQLite `plans` row for that day owns the pinned order. [Handler](../work_copilot/app.py) · [Store](../work_copilot/store.py) |
| What a reviewer should observe | The chosen order appears immediately, matches the stored IDs with the server stopped, and appears again after a new server process and a fresh browser context. |

## Run it from a checkout

1. Use a Linux checkout with Git, [uv](https://docs.astral.sh/uv/) and Chromium. The verifier uses a temporary local demo with fictional data. Its default browser is `/usr/bin/chromium`. Set `CHROMIUM` to the full executable path for a different installation.
2. Record the revision and any uncommitted changes. From the repository root, run the following commands. The browser dependency is installed in an isolated environment for this run.

   ```sh
   git rev-parse HEAD
   git status --short
   uv run --isolated --no-project --python 3.12 --with . --with 'playwright==1.62.0' python scripts/verify_today_focus.py
   ```

3. Keep the revision, command output and exit status with the change. A reviewer can rerun that checkout. Use the outcome to decide where to work next.

| Outcome | What to do |
| --- | --- |
| `PASS` (0) | The fictional task survived the full journey. For a user report, compare the deployed build and inputs with this checkout before proposing a change. |
| `FAIL` (1) | Find the first failed observation. For a crash or readiness timeout, read the demo startup log in the output. If saving fails, inspect the request and handler. If the stored row disagrees, inspect the writer. If the row is correct but the reopened page differs, inspect startup, reads and rendering. |
| `BLOCKED` (2) | Check the prerequisite diagnostic. An unavailable browser or loopback port prevents verification. A run crossing UTC midnight needs a same-day retry. |

## Check that the verifier detects the right thing

In disposable checkouts, keep the verifier fixed while changing the product. Removing pinned plans during startup should fail only after reopening. Wrapping a card title in a `span` should still pass. Pointing `CHROMIUM` at a missing executable should report a blocker before setup reaches the product.

The Linux demo exercises one person’s Today view during one UTC day. Use the product’s own test suite for other rules such as stale revisions. Update this map and its verifier together when the user journey or the owner of the stored order changes.
