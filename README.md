# Harbor Helpers

FA26-IS218003 · Group Customer Studio · Member B coordinator dashboard

A volunteer shift scheduler with a shared SQLite request queue, volunteer intake, and coordinator decisions. Use **Request a shift** to submit a synthetic request and **Coordinator dashboard** to decide it. The dashboard opens to the pending queue and shows how many places each shift still has. The [shared customer notes](customer-kit/CUSTOMER-NOTES.md#coordinator-handoff-contract) record the status mapping and proposed team interfaces.

## Run in the VS Code terminal

From the repository root, use Python 3.11 and PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m flask --app harbor_helpers init-demo
.\.venv\Scripts\python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

Open the [local coordinator dashboard](http://127.0.0.1:5182/coordinator/). The initializer creates three two-place shifts and five sample requests: three confirmed, one pending, and one declined. Running it again preserves decisions in `instance/harbor-demo.sqlite3`. Keep this demo on loopback. Public deployment requires server-side coordinator authorization and a private queue.

## Finalized scheduling experience

Both views share the forest green and off-white palette, serif headings, responsive cards, and clear role indicators. The volunteer form validates a selected shift and a nonblank name before enabling submission. Successful submissions return to a cleared form with a dismissible confirmation and persist in the coordinator queue.

The dashboard shows spots filled, counts every filter from the same database snapshot, and provides relative submission times with exact UTC timestamps on hover or keyboard focus. Full shifts offer an amber **Overbook** action that requires a separate confirmation; an ordinary Confirm request still cannot exceed capacity. Confirmed and declined requests can move back to pending, with capacity, duplicate checks, and status history updated in the same transaction. Stale actions produce a visible conflict message.

The three scheduled shifts run December 12–15, 2026, in Eastern Time. Their dates, locations, and role notes are maintained in `harbor_helpers/presentation.py`. Full-shift requests remain pending for coordinator review; they do not reserve a place.

For an existing legacy sample database, `python -m flask --app harbor_helpers polish-samples` refreshes the four original fixture names and adds a declined example. It preserves existing request IDs, decisions, and history and can be run again safely.

The current test suite covers submission/reset, mobile and desktop layouts, live filter counts, capacity refusal and explicit overbooking, undo, stale decisions, duplicate names, concurrent confirmations, and durable history. Tests use temporary databases rather than the running app’s records.

## Owners and cross-review

| Member | Responsibility | Cross-review |
| --- | --- | --- |
| Anabhayan | Volunteer intake, validation and pending receipt | B's dashboard UX |
| B | Coordinator queue, decision wiring and tests | C's SQLite operations, capacity and history |
| C | Shared store, transition rules, history and durability | Anabhayan’s intake validation |

**Integration status.** The checkout and remote contained only the initial README and local customer kit when Member B work began. The runnable SQLite adapter and demo fixtures in this checkout are AI-assisted Member B integration work. Team sign-off and a review of C's actual revision remain open. The app factory accepts a replacement store through `create_app(store=...)`.

## Review 2

- **What changed.** Built the [coordinator routes](harbor_helpers/coordinator.py), [dashboard](harbor_helpers/templates/coordinator.html) and [SQLite decision adapter](harbor_helpers/store.py). Each request carries its ID, shift, status and available actions.
- **What was checked.** The [Flask route tests](tests/test_coordinator.py) cover the full-shift refusal, declining while full, invalid decisions and form protection.
- **What's next.** Anabhayan and Members B and C confirm the proposed schema, status labels, form fields and store interface in the shared notes before feature PRs. Anabhayan reviews the dashboard.

## Review 3

- **What changed.** Added independent database, HTTP and browser checks. The decision transaction takes SQLite's write lock before counting approved requests and commits the update and history together.
- **What was checked.** On Windows, 22 pytest cases passed, including mobile and desktop Chromium. Two writers raced for one place. Exactly one succeeded, the other stayed pending, and only the winner gained decision history. Forcing a history insert failure also rolled back the status. [Decision tests](tests/test_decisions.py) · [Intake tests](tests/test_intake.py) · [Browser tests](tests/test_browser.py)
- **What's next.** Run the same contract cases against C's store, record the reviewed commit and explain any difference. The local checks cover B's provisional implementation.

### Reproduce the checks

```powershell
.\.venv\Scripts\python -m playwright install chromium --only-shell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
npx --yes prettier@3.6.2 --check harbor_helpers/static/coordinator.css
```

For this prepared Windows checkout, the downloaded test browser is inside the virtual environment. Before pytest, set these values in the terminal:

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path .venv/browsers).Path
$env:PLAYWRIGHT_NODEJS_PATH = (Get-Command node).Source
$env:TEMP = (Resolve-Path .venv/browser-temp).Path
$env:TMP = $env:TEMP
```

Ruff lint and format checks and Prettier's CSS check passed locally. The [GitHub Actions workflow](.github/workflows/checks.yml) is configured to run these and the Chromium suite on push and pull request. A hosted CI result is pending.

## Review 4

- **What changed.** Connected the [local request form and persisted receipt](harbor_helpers/volunteer.py) to the coordinator queue. Pending rows offer Confirm and Decline. Final rows show the decision time, full cards say Full, and an empty pending queue links to intake.
- **What was checked.** In Chromium on port 5182, Sandpiper (#5), Kestrel (#6) and Wren (#7) requested Garden crew. All three entered Pending review with two places still open. Confirming #5 and #6 filled it. Confirming #7 or declining #5 from a stale tab returned 409 with a visible explanation. Both refusals preserved every stored row. After stopping and starting Flask, all three shifts, eight requests and their history rows matched the pre-restart snapshot. The automated suite also covered successful decline, filtered empty states and receipt updates.
- **What still needs work.** Anabhayan and Member C review the local intake and store contracts against their implementations. B's cross-review of C, a simulated customer decision and real classmate evidence remain pending.

### Simulated customer change

The [shared customer notes](customer-kit/CUSTOMER-NOTES.md) hold the simulation. No change has been introduced or accepted. Record the actual implemented outcome or customer-reviewed reason for deferral there.

### Real classmate usability

No observation, issue, fix or retest has been recorded. When a classmate tries the workflow uncoached, record their task, what happened, the GitHub issue, the meaningful fix and the observed retest here.

## Live demo trace

1. In the [local pending queue](http://127.0.0.1:5182/coordinator/), Curlew (#8) is ready to confirm for Supply sorting. Use **Request a shift** to submit a new fictional label for the same shift. Read its pending receipt and return to the dashboard. The number of open places stays the same until confirmation.
2. Confirm Curlew and see the success banner and updated count. Garden crew is already full. Try **Confirm** on Wren (#7). The server returns 409 and Wren remains pending. **Decline** is available even when the shift is full. The Confirmed and Declined filters show final decisions and recorded times.
3. Stop Flask with Ctrl+C and restart it with the same run command. Verify the same request IDs, statuses and remaining places. On a fresh clone, use the three seeded Pantry packing requests for the same two confirmations and one capacity refusal.
4. Follow the POST from the [route](harbor_helpers/coordinator.py) into the [transaction](harbor_helpers/store.py). Show the [race and rollback assertions](tests/test_decisions.py). Add C's review link once the team has a revision to discuss.

Reviews 2–4 are due December 7 at 2:30 p.m. ET. Each teammate submits the shared section link and their own accurate contribution line. The final portfolio submission needs the direct individual article URL and an account of what the student personally built, reviewed or tested.
