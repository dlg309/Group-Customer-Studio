# Harbor Helpers

NJIT FA26-IS218003 · Group Customer Studio · Shared team project

Harbor Helpers helps a fictional volunteer organization collect shift requests, review available places and communicate coordinator decisions. The complete workflow uses Flask, SQLite and server-rendered HTML with synthetic volunteer labels.

1. A volunteer submits a request and receives a **Pending review** receipt.
2. A coordinator confirms or declines the request using the shared queue.
3. The volunteer revisits the receipt to see the stored result and status history.

Pending requests reserve no places. Only confirmed requests consume capacity. A failed decision leaves the request, capacity and history intact.

## Project documents

| Document | Purpose |
| --- | --- |
| [Shared specification](SPEC.md) | Problem, scope, stories, architecture, design alternatives and proposed responsibilities |
| [Customer notes](customer-kit/CUSTOMER-NOTES.md) | The team's single simulated-customer agreement, contract and open decisions |
| [Team responsibilities](#owners-and-cross-review) | Ownership, implementation evidence and review assignments |
| [Verification](#reproduce-the-checks) | Setup-independent checks and actual results |
| [Reviews 2–4](#review-2) | Shared progress summaries and submission evidence |
| [Anabhayan's contribution record](MEMBER-A-HANDOFF.md) | Intake design, reported checks and dashboard cross-review |
| [Member B walkthrough](MEMBER-B-WALKTHROUGH.md) | Approval transaction, race, pattern decision and receipt/history explanation |
| [Jasdeep's contribution record](MEMBER-C-RECEIPT.md) | Receipt design, implementation and his reported Mac checks |
| [Team demo](#live-demo-trace) | A complete intake → decision → receipt walkthrough |

## Current project status

**Implemented and checked locally.** Intake validation and pending receipts, the coordinator queue and capacity controls, atomic decisions and history writes, and Jasdeep's receipt progression/history all run together. The State-pattern comparison is complete.

**Integration revision.** The integration branch combines current main at `476fdf4` (Anabhayan's intake and isolated scheduling prototype, Jasdeep's specification and receipt/history) with B's State comparison, coordinator boundary fix and group documents. The merged application passed all 73 tests locally. The finishing work is tracked in [PR #4](https://github.com/dlg309/Group-Customer-Studio/pull/4). Its integrated code passed [GitHub Actions](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737019540), including the complete suite and both stylesheets.

**Still open.** Each person completes their own walkthrough, teammates confirm ownership, and the team records actual classmate feedback, simulated acceptance and individual portfolio URLs. The Flask workflow uses three fixed shift slots. See the [Member A scheduling handoff](MEMBER-A-HANDOFF.md#weekly-scheduling-integration).

## Try the scheduling views

- [Original weekly prototype](prototypes/harbor-week.html). Download or clone the file and open it directly in a browser.
- [Public GitHub Pages demo](https://dlg309.github.io/Group-Customer-Studio/). Choose a public account, use **Autofill** and sign in. You can also register a fictional volunteer account with an address ending in `.example`. **My Requests** shows the recorded decision and receipt history when you return to the account. The public simulation shares data within one browser profile. **Reset demo** clears its accounts and requests. The local Flask app uses SQLite.
- **Preview the scheduling branch locally.** Run `python -m http.server 8000 --bind 127.0.0.1 --directory docs` and open [localhost:8000](http://127.0.0.1:8000/). Select a date and time slot, submit, then switch to admin to find the request in the schedule and queue. Use **Show day** on narrow screens. GitHub Pages publishes from main.
- **Flask application.** Follow the setup below. Volunteers choose a dated shift card. The coordinator schedule reads pending and confirmed requests from SQLite. Choose **Next week** from the seeded starting week to see Tuesday's overlapping Pantry requests in the seeded schedule.

## Scheduling and proposed changes

- Volunteers set available dates and time windows, preferred activities, and a weekly hour goal. The planner picks compatible slots with room, favors slots that need coverage when plans are otherwise comparable, and lets volunteers edit the selection before batch submission.
- Coordinators set required coverage, capacity, and queue order. The calendar and queue identify requests that would help meet coverage. Overlapping requests for one volunteer and available-place shortages are flagged. The shortlist avoids scheduling that volunteer for simultaneous shifts. When two volunteers report complementary partial availability, the planner suggests a split time for review.
- A coordinator can propose or edit an alternate shift on a request submitted through the planner. The volunteer can accept, decline, edit a pending request, or withdraw. Accepting creates a linked pending request for the new shift. A coordinator still confirms it, and both records retain their history.
- The [Pages demo](https://dlg309.github.io/Group-Customer-Studio/) uses a JavaScript planning engine and persistent simulated browser accounts. The local Flask [volunteer planner](http://127.0.0.1:5182/planning/volunteer/) and [coordinator planner](http://127.0.0.1:5182/planning/coordinator/) use Python, the same SQLite request and receipt history, and an additive planning schema that initializes on first use. The local planner recognizes volunteers by browser session. Keep it on loopback.
- Split points are planning suggestions for the three seeded slots. Negotiation proposes existing slots and does not create new shifts. Availability and the hour goal drive recommendations; a volunteer can choose different slots before submitting. Staffing recommendations are recomputed from the saved preferences and current requests.

## Local workspace review

Start the Flask server on port 5182 using the commands below. Open the [volunteer workspace](http://127.0.0.1:5182/planning/volunteer/) or [coordinator workspace](http://127.0.0.1:5182/planning/coordinator/). To preview the browser demo separately, run `python -m http.server 8000 --bind 127.0.0.1 --directory docs` and open [localhost:8000](http://127.0.0.1:8000/).

Both workspaces use the bundled Inter font and the same forest-green palette. Availability changes preview compatible slots and selected hours. To test a change proposal, submit a request as a volunteer, propose a different shift as coordinator, then return to **Notifications** or **My Requests** to review the original and proposed hours. A replacement stays pending until a coordinator approves it.

## Run in the VS Code terminal

Use Python 3.11. Run commands from this repository's root. Node.js/npm is needed for the CSS formatting check.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m flask --app harbor_helpers init-demo
.\.venv\Scripts\python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

Open the [local coordinator dashboard](http://127.0.0.1:5182/coordinator/). The initializer creates three two-place shifts and four synthetic pending requests. Running it again preserves decisions in `instance/harbor-demo.sqlite3`. Keep this demo on loopback. Public deployment requires server-side coordinator authorization and a private queue.

## Owners and cross-review

The table distinguishes proposed ownership from evidence currently available in the integrated code.

| Member | Proposed responsibility | Recorded contribution | Cross-review |
| --- | --- | --- | --- |
| A · Anabhayan | Volunteer intake, availability and validation | Radio-based shift selection, stored availability, field-specific errors and intake tests at `5b2d99b`, merged into the combined revision | B's dashboard review is recorded in A's handoff. Pattern review remains pending. |
| B · Diego G. | Coordinator dashboard, decision/capacity enforcement and integration | AI-assisted baseline, atomic transactions, coordinator tests, pattern comparison and A+B+C integration | C's receipt, history and durability |
| C · Jasdeep Nagra | Receipt, history retrieval and durability checks | Shared specification, receipt redesign, read-only history query, missing-request handling and receipt tests | A's intake and validation |

The earlier brief assigns C broader shared rules/history writes. Jasdeep's proposed specification assigns C receipt/history reads and B the decision transaction. The integrated code follows the latter interface. Team agreement on that boundary remains pending.

A reviews B, B reviews C, and C reviews A. AI-assisted review evidence appears below. Each teammate should record their actual walkthrough and reviewed revision before presenting it as personal review work. Jasdeep's own design and verification record remains linked above.

### Cross-review follow-up

Anabhayan's handoff records three dashboard findings. Decision feedback returns focus/scroll to the top, a full shift still offers Confirm until the server refuses it, and repeated volunteer labels produce identical accessible button names across shifts. The team response and observed human retests are pending. His proposed availability-only store query also awaits a decision. These are teammate technical observations. The real classmate task and retest record below remains open.

## Reproduce the checks

Run these in a second terminal from the repository root.

### Windows PowerShell checks

```powershell
.\.venv\Scripts\python -m playwright install chromium --only-shell
.\.venv\Scripts\python -m pytest -q
node --test tests/demo.test.mjs
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
npx --yes prettier@3.6.2 --check "harbor_helpers/static/*.css"
```

### macOS and Linux checks

```bash
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python -m pytest -q
node --test tests/demo.test.mjs
.venv/bin/ruff check .
.venv/bin/ruff format --check .
npx --yes prettier@3.6.2 --check "harbor_helpers/static/*.css"
```

The prepared Codex Windows checkout stores its browser inside `.venv/browsers`. In that checkout, use the following environment before running pytest. A fresh setup uses the standard Playwright install commands above.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH = (Resolve-Path .venv/browsers).Path
$env:PLAYWRIGHT_NODEJS_PATH = (Get-Command node).Source
$env:TEMP = (Resolve-Path .venv/browser-temp).Path
$env:TMP = $env:TEMP
```

| Evidence | Actual result |
| --- | --- |
| Complete A+B+C Windows suite | 73 pytest cases passed, including Chromium flows, races, rollback, receipt history and the pattern comparison |
| Code and CSS checks | Ruff lint/format and Prettier passed. CSS has an LF checkout rule for cross-platform consistency. |
| Restart check | Independent Flask processes produced identical stored rows and pending/confirmed/declined receipt HTML |
| Jasdeep's Mac checks | 33 passing tests and manual mobile/keyboard/restart evidence, reported in his [contribution record](MEMBER-C-RECEIPT.md#automated-checks) |
| Jasdeep's receipt branch CI | [Successful GitHub Actions run](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47702198632) |
| Published B+C/documentation revision CI | [Successful run for 4997dc4](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47728057148) |
| Latest A+B+C revision | 73 local cases, Ruff and both CSS checks passed. [Integrated CI passed](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737019540). |

Pytest reported one dependency deprecation warning. The [CI workflow](.github/workflows/checks.yml) runs the complete suite, Ruff and CSS formatting. Its display name is “Harbor Helpers checks”.

## Review 2

- **What changed.** Established the stored intake → pending receipt → coordinator queue workflow with validation, capacity summaries and permitted decisions. The shared baseline supplied the initial implementation.
- **What was checked.** Intake tests covered invalid/duplicate requests and pending creation. Decision tests covered confirmation, decline, capacity limits and rollback. The later [pattern comparison](#state-pattern-comparison) records the actual alternatives and retention decision.
- **What's next.** Confirm the shared contract and contribution records, review Anabhayan's integrated revision, and complete the remaining human cross-reviews.

## Review 3

- **What changed.** Integrated Jasdeep's receipt/history branch with the coordinator transaction and shared specification. The receipt displays the same persisted decision and its ordered events.
- **What was checked.** The combined original suite passed 33 tests. After the State experiment, coordinator boundary fix and latest intake integration, 73 tests passed. Coverage includes full-shift refusal, competing approvals, stale forms, receipt history and restart persistence.
- **What's next.** Review the complete integrated revision, and record the simulated-customer change decision and actual classmate observation.

## Review 4

- **What changed.** Added the checked integration record, shared cross-platform setup and complete team demo. Pending actions, final decisions, full-capacity messages and receipt history support the walkthrough.
- **What was checked.** Chromium checked coordinator desktop/mobile flows and receipt keyboard/mobile behavior. Independent processes preserved data and receipt output after restart. Ruff and Prettier passed. Details are in [verification](#reproduce-the-checks) and the cross-review below.
- **What still needs work.** Complete human reviews, the real classmate issue/fix/retest, simulated acceptance and the final published revision. Each member supplies their own contribution line and direct portfolio article URL.

### Member B cross-review of Jasdeep

Reviewed December 6 using [Jasdeep's receipt commit](https://github.com/dlg309/Group-Customer-Studio/commit/b794d7b9be0fb2862605ba5e3afdf74b80702150) and [specification revision](https://github.com/dlg309/Group-Customer-Studio/commit/cc4f00e7f484fff0decbb6a594b7392e399a2061). Codex inspected the changes and ran these checks for Member B. Diego's personal walkthrough remains to be recorded.

- The additive `receipt_with_history(request_id)` method returns the request and its ordered events within one explicit SQLite read transaction. Existing `receipt()` callers still receive a request row.
- Both views use the same database and `STATUS_LABELS`. B's `transition()` commits status and history together under `BEGIN IMMEDIATE`. C's receipt reads those committed events by request ID and orders by event ID. Its history stays consistent even if timestamp values are out of chronological order.
- C's UI handles pending, confirmed, declined, missing history and invalid links. Receipt tests verify cross-request isolation, reopening persistence and mobile/keyboard operation. The combined original suite passed all 33 tests.
- A related B-side defect was found and fixed. A coordinator POST with ID `9223372036854775808` previously overflowed SQLite's integer binding. It now returns a helpful 404, matching C's receipt boundary. The regression test verifies the pending queue remains intact.
- The B+C suite had 67 passing cases, including 33 shared pattern expectations and the additional coordinator boundary case. The existing approval race, history rollback, stale-tab refusal and receipt checks all pass together.
- Independent Flask processes using a temporary database produced identical stored rows and pending, confirmed and declined receipt HTML after restart. Windows checkout converted the shared CSS to CRLF and failed Prettier's default check. CSS now has an explicit LF checkout rule, and Prettier passes.

### State pattern comparison

The [executable experiment](tests/test_pattern_comparison.py) compares a conditional function with a context that delegates to PendingState or TerminalState. Both run the same eleven explicit expectations as the real SQLite transition operation. These cover the initial pending state, successful decisions, the last place, full shifts, invalid targets and both terminal states. Rejected actions preserve status and remaining capacity. The production cases also check the event history consumed by C's receipt.

All 33 comparison cases passed. Retain the production conditional checks. They keep the transaction and its rules readable in one place. The State alternative adds a context, two handler classes and dispatch for this small terminal workflow. State-specific extensibility could help a larger workflow, but this experiment found no added behavior needed here.

Codex suggested and implemented the isolated alternative, inspected both paths and ran the comparisons. Diego should inspect the test expectations and explain the retention decision before using this as personal demo evidence. The prototypes are confined to the test file.

## Simulated customer change

The team's single [customer notes](customer-kit/CUSTOMER-NOTES.md) hold discovery, change decisions and acceptance. The bounded change has not been recorded as introduced or accepted. Its implemented outcome or customer-reviewed deferral reason remains pending.

## Real classmate usability

Actual uncoached observations are pending. Anabhayan's technical cross-review above is recorded separately.

Give a classmate this task without describing the controls: “Using an invented label, request a shift and tell me whether you have a place. Then act as the local coordinator, decide the request and find its updated receipt.”

Record the session below from their actual behavior. After an observed problem has a linked issue and meaningful fix, repeat the same task and record the outcome.

| Session field | Actual evidence |
| --- | --- |
| Date, tester alias and tested revision | Pending |
| Task completion, elapsed time and help requested | Pending |
| Expected result and observed difficulty | Pending |
| GitHub issue and owner's response | Pending |
| Fix commit and relevant checks | Pending |
| Retest date, revision and observed result | Pending |

The technical defects already found and automated checks do not establish that this classmate session happened.

| Evidence | Status |
| --- | --- |
| Plan review and response/retry | Pending |
| Application task and observed difficulty | Pending |
| GitHub issue and linked fix | Pending |
| Classmate retest and outcome | Pending |

## Live demo trace

Use the same database for all three views. Record the generated request IDs during the demo.

1. **Intake.** Open Request a shift, choose a shift with available places and submit an unused fictional label. Show the Pending review receipt and submission history. Save its URL.
2. **Coordinator.** Find that ID in the pending queue. Show that pending requests leave capacity available. Confirm it and read the success message and updated count.
3. **Receipt.** Reopen the saved URL. Show Confirmed, the reserved-place explanation and the added decision event.
4. **Capacity refusal.** Submit enough new fictional requests for one shift to exceed its remaining places. Confirm requests up to capacity. Try confirming one more. Show the error and unchanged pending state, count and receipt history.
5. **Decline.** Decline the remaining pending request, then show its Declined receipt. Declining consumes no place.
6. **Restart.** Stop Flask with Ctrl+C and run the same server command again. Reopen the saved receipts and coordinator filters. Compare IDs, decisions, history and capacity.
7. **Code explanation.** A traces validation, B traces the transaction and race test, and C traces receipt/history retrieval. Each explains a teammate's reviewed change and their own recorded contribution.

On a fresh demo database, the three seeded Pantry packing requests support two confirmations and a full-shift refusal. On an existing database, use its current counts and new fictional labels.

## Team submissions

Reviews 2–4 are due December 7, 2026 at 2:30 p.m. ET. All teammates use the final team-approved revision of this shared record's Review 2, Review 3 and Review 4 section links in their own Canvas boxes, together with one accurate personal contribution line.

| Member | Evidence for their personal line | Portfolio article URL |
| --- | --- | --- |
| A | Intake redesign at `5b2d99b`, reported 28-test run and dashboard cross-review in A's handoff | Pending |
| B | Dashboard/transaction code, pattern experiment and AI-assisted integration checks; validate the personal walkthrough | Pending |
| C | Receipt/history revision, shared specification and reported Mac/manual checks | Pending |

Final presentations are December 7 or December 10, 2:30–3:50 p.m. ET, according to the assigned slot. The direct individual portfolio article URL is due December 10 at 3:50 p.m. ET. Each article should identify individual work and AI assistance, link the shared code and setup, and distinguish simulated customer decisions from real peer feedback.
