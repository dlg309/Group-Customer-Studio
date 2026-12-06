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

Proposed ownership from Jasdeep's [shared specification](SPEC.md). Team sign-off is pending. The earlier brief assigns C shared rules and history writes. Jasdeep's implemented slice owns receipt/history reads, while B's existing transaction performs the writes. This integration follows the implemented interface. Confirm that ownership boundary together.

| Member | Responsibility | Cross-review |
| --- | --- | --- |
| A | Volunteer intake, availability and validation | B's dashboard and decision workflow |
| B | Coordinator dashboard, decision and capacity rules, and pattern experiment | C's receipt, history and durability |
| C | Receipt, read-only history retrieval and durability checks | A's intake and validation |

**Integration status.** Local branch `member-b/integration-review` combines Jasdeep's specification at `cc4f00e` and receipt implementation at `b794d7b` with the shared baseline. Both branches merged cleanly. The [cross-review below](#member-b-cross-review-of-jasdeep) records the actual checks. Team sign-off and publishing the combined branch remain pending.

## Review 2

- **What changed.** Built the [coordinator routes](harbor_helpers/coordinator.py), [dashboard](harbor_helpers/templates/coordinator.html) and [SQLite decision adapter](harbor_helpers/store.py). Each request carries its ID, shift, status and available actions.
- **What was checked.** The [Flask route tests](tests/test_coordinator.py) cover the full-shift refusal, declining while full, invalid decisions and form protection.
- **Member C.** The [receipt contribution record](MEMBER-C-RECEIPT.md#my-manual-verification-on-mac) covers submission, the Pending review receipt and persistence in the local slice.
- **What's next.** A, B and C confirm the proposed schema, status labels, form fields and store interface in the shared notes before feature PRs. A reviews the dashboard.

## Review 3

- **What changed.** Added independent database, HTTP and browser checks. The decision transaction takes SQLite's write lock before counting approved requests and commits the update and history together.
- **What was checked.** On Windows, 22 pytest cases passed, including mobile and desktop Chromium. Two writers raced for one place. Exactly one succeeded, the other stayed pending, and only the winner gained decision history. Forcing a history insert failure also rolled back the status. [Decision tests](tests/test_decisions.py) · [Intake tests](tests/test_intake.py) · [Browser tests](tests/test_browser.py)
- **What's next.** Publish the verified integration branch for team review, confirm ownership and complete the real classmate observation. Member C's [own Mac evidence](MEMBER-C-RECEIPT.md#automated-checks) remains attributed to Jasdeep.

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

The combined local revision passed 67 pytest cases, Ruff lint/format checks and the Prettier CSS check. Pytest emitted one dependency deprecation warning. Jasdeep's [receipt branch CI](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47702198632) passed. Hosted CI for the combined local revision awaits publication.

## Review 4

[Member C’s request receipt contribution, manual verification and demo](MEMBER-C-RECEIPT.md)

- **What changed.** Connected the [local request form and persisted receipt](harbor_helpers/volunteer.py) to the coordinator queue. Pending rows offer Confirm and Decline. Final rows show the decision time, full cards say Full, and an empty pending queue links to intake.
- **What was checked.** In Chromium on port 5182, Sandpiper (#5), Kestrel (#6) and Wren (#7) requested Garden crew. All three entered Pending review with two places still open. Confirming #5 and #6 filled it. Confirming #7 or declining #5 from a stale tab returned 409 with a visible explanation. Both refusals preserved every stored row. After stopping and starting Flask, all three shifts, eight requests and their history rows matched the pre-restart snapshot. The automated suite also covered successful decline, filtered empty states and receipt updates.
- **What still needs work.** Diego reads and validates the AI-assisted cross-review below, C reviews intake, and the team records real classmate evidence and simulated acceptance. The integrated revision is checked locally and awaits publication and team approval.

### Member B cross-review of Jasdeep

Reviewed December 6 using [Jasdeep's receipt commit](https://github.com/dlg309/Group-Customer-Studio/commit/b794d7b9be0fb2862605ba5e3afdf74b80702150) and [specification revision](https://github.com/dlg309/Group-Customer-Studio/commit/cc4f00e7f484fff0decbb6a594b7392e399a2061). Codex inspected the changes and ran these checks for Member B. Diego's personal walkthrough remains to be recorded.

- The additive `receipt_with_history(request_id)` method returns the request and its ordered events within one explicit SQLite read transaction. Existing `receipt()` callers still receive a request row.
- Both views use the same database and `STATUS_LABELS`. B's `transition()` commits status and history together under `BEGIN IMMEDIATE`. C's receipt reads those committed events by request ID and orders by event ID. Its history stays consistent even if timestamp values are out of chronological order.
- C's UI handles pending, confirmed, declined, missing history and invalid links. Receipt tests verify cross-request isolation, reopening persistence and mobile/keyboard operation. The combined original suite passed all 33 tests.
- A related B-side defect was found and fixed. A coordinator POST with ID `9223372036854775808` previously overflowed SQLite's integer binding. It now returns a helpful 404, matching C's receipt boundary. The regression test verifies the pending queue remains intact.
- The final suite has 67 passing cases, including 33 shared pattern expectations and the additional coordinator boundary case. The existing approval race, history rollback, stale-tab refusal and receipt checks all pass together.
- Independent Flask processes using a temporary database produced identical stored rows and pending, confirmed and declined receipt HTML after restart. Windows checkout converted the shared CSS to CRLF and failed Prettier's default check. CSS now has an explicit LF checkout rule, and Prettier passes.

### State pattern comparison

The [executable experiment](tests/test_pattern_comparison.py) compares a conditional function with a context that delegates to PendingState or TerminalState. Both run the same eleven explicit expectations as the real SQLite transition operation. These cover the initial pending state, successful decisions, the last place, full shifts, invalid targets and both terminal states. Rejected actions preserve status and remaining capacity. The production cases also check the event history consumed by C's receipt.

All 33 comparison cases passed. Retain the production conditional checks. They keep the transaction and its rules readable in one place. The State alternative adds a context, two handler classes and dispatch for this small terminal workflow. State-specific extensibility could help a larger workflow, but this experiment found no added behavior needed here.

Codex suggested and implemented the isolated alternative, inspected both paths and ran the comparisons. Diego should inspect the test expectations and explain the retention decision before using this as personal demo evidence. The prototypes are confined to the test file.

### Member B submission preparation

The Review 2, Review 3 and Review 4 anchors above remain the shared submission targets after publication. For the personal Canvas line, verify this draft against your own contribution record.

> My Member B slice covers the coordinator dashboard and atomic decisions. With Codex assistance, I integrated Jasdeep's receipt/history branch, compared conditional and State approaches, and checked capacity, rollback, race and persistence behavior.

The final portfolio article URL remains pending. Real classmate observation, issue, meaningful fix and actual retest remain pending in the separate section below.

### Simulated customer change

The [shared customer notes](customer-kit/CUSTOMER-NOTES.md) hold the simulation. No change has been introduced or accepted. Record the actual implemented outcome or customer-reviewed reason for deferral there.

### Real classmate usability

No observation, issue, fix or retest has been recorded. When a classmate tries the workflow uncoached, record their task, what happened, the GitHub issue, the meaningful fix and the observed retest here.

## Live demo trace

1. In the [local pending queue](http://127.0.0.1:5182/coordinator/), Curlew (#8) is ready to confirm for Supply sorting. Use **Request a shift** to submit a new fictional label for the same shift. Read its pending receipt and return to the dashboard. The number of open places stays the same until confirmation.
2. Confirm Curlew and see the success banner and updated count. Garden crew is already full. Try **Confirm** on Wren (#7). The server returns 409 and Wren remains pending. **Decline** is available even when the shift is full. The Confirmed and Declined filters show final decisions and recorded times.
3. Stop Flask with Ctrl+C and restart it with the same run command. Verify the same request IDs, statuses and remaining places. On a fresh clone, use the three seeded Pantry packing requests for the same two confirmations and one capacity refusal.
4. Follow the POST from the [route](harbor_helpers/coordinator.py) into the [transaction](harbor_helpers/store.py), then open the same request's receipt and show Jasdeep's recorded history. Explain the [cross-review](#member-b-cross-review-of-jasdeep) and the [race and rollback assertions](tests/test_decisions.py).

Reviews 2–4 are due December 7 at 2:30 p.m. ET. Each teammate submits the shared section link and their own accurate contribution line. The final portfolio submission needs the direct individual article URL and an account of what the student personally built, reviewed or tested.
