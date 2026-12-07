# Harbor Helpers

FA26-IS218003 · Group Customer Studio · Member B coordinator dashboard

A trusted local coordinator reviews fictional shift requests. Use **Request a shift** to submit a synthetic request and **Coordinator dashboard** to decide it. The dashboard opens to the pending queue and shows how many places each shift still has. The [shared customer notes](customer-kit/CUSTOMER-NOTES.md#coordinator-handoff-contract) record the status mapping and proposed team interfaces.

## Run in the VS Code terminal

From the repository root, use Python 3.11 and PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m flask --app harbor_helpers init-demo
.\.venv\Scripts\python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

Open the [local coordinator dashboard](http://127.0.0.1:5182/coordinator/). The initializer creates three two-place shifts and four synthetic pending requests. Running it again preserves decisions in `instance/harbor-demo.sqlite3`. Keep this demo on loopback. Public deployment requires server-side coordinator authorization and a private queue.

## Owners and cross-review

Proposed ownership from the revised shared specification. Team sign-off is pending.

| Member | Responsibility | Cross-review |
| --- | --- | --- |
| Anabhayan (A) | Volunteer intake, availability and validation | B's dashboard and decision workflow |
| B | Coordinator dashboard, decision and capacity rules, and pattern experiment | C's receipt, history and durability |
| C | Receipt, read-only history retrieval and durability checks | Anabhayan's intake and validation |

**Integration status.** The checkout and remote contained only the initial README and local customer kit when Member B work began. The runnable SQLite adapter and demo fixtures in this checkout are AI-assisted Member B integration work. Team sign-off and a review of C's actual revision remain open. The app factory accepts a replacement store through `create_app(store=...)`.

## Review 2

- **What changed.** Built the [coordinator routes](harbor_helpers/coordinator.py), [dashboard](harbor_helpers/templates/coordinator.html) and [SQLite decision adapter](harbor_helpers/store.py). Each request carries its ID, shift, status and available actions.
- **What was checked.** The [Flask route tests](tests/test_coordinator.py) cover the full-shift refusal, declining while full, invalid decisions and form protection.
- **Member A.** [Anabhayan’s first working slice](MEMBER-A-HANDOFF.md#review-2--first-working-slice) documents the redesigned intake and validation.
- **Member C.** The [receipt contribution record](MEMBER-C-RECEIPT.md#my-manual-verification-on-mac) covers submission, the Pending review receipt and persistence in the local slice.
- **What's next.** Anabhayan and Members B and C confirm the proposed schema, status labels, form fields and store interface in the shared notes.

## Review 3

- **What changed.** Added independent database, HTTP and browser checks. The decision transaction takes SQLite's write lock before counting approved requests and commits the update and history together.
- **What was checked.** On Windows, 22 pytest cases passed, including mobile and desktop Chromium. Two writers raced for one place. Exactly one succeeded, the other stayed pending, and only the winner gained decision history. Forcing a history insert failure also rolled back the status. [Decision tests](tests/test_decisions.py) · [Intake tests](tests/test_intake.py) · [Browser tests](tests/test_browser.py)
- **Member A.** [Anabhayan’s integrated-build evidence](MEMBER-A-HANDOFF.md#review-3--integrated-build) covers intake validation, availability and keyboard recovery.
- **Member C.** The [receipt contribution record](MEMBER-C-RECEIPT.md#automated-checks) covers the decision-to-receipt workflow and the full local Mac suite. Cross-review and final team integration are pending.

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

[Anabhayan’s intake handoff and dashboard cross-review](MEMBER-A-HANDOFF.md) · [Member C’s request receipt contribution, manual verification and demo](MEMBER-C-RECEIPT.md)

- **What changed.** Connected the [local request form and persisted receipt](harbor_helpers/volunteer.py) to the coordinator queue. Pending rows offer Confirm and Decline. Final rows show the decision time, full cards say Full, and an empty pending queue links to intake.
- **What was checked.** In Chromium on port 5182, Sandpiper (#5), Kestrel (#6) and Wren (#7) requested Garden crew. All three entered Pending review with two places still open. Confirming #5 and #6 filled it. Confirming #7 or declining #5 from a stale tab returned 409 with a visible explanation. Both refusals preserved every stored row. After stopping and starting Flask, all three shifts, eight requests and their history rows matched the pre-restart snapshot. The automated suite also covered successful decline, filtered empty states and receipt updates.
- **What still needs work.** Member B’s review of the receipt, Member C’s review of Anabhayan’s intake, real classmate evidence, simulated customer acceptance and final team integration are pending.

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
