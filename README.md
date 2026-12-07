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
| [Review 1 plan](SPEC.md#1-review-1--plan) | Scope, stories, architecture, design alternatives and agreed responsibilities |
| [Customer notes](customer-kit/CUSTOMER-NOTES.md) | The team's single simulated-customer agreement, contract and open decisions |
| [Team responsibilities](#owners-and-cross-review) | Ownership, implementation evidence and review assignments |
| [Verification](#reproduce-the-checks) | Setup-independent checks and actual results |
| [Reviews 2–4](#review-2--first-working-slice) | Shared progress summaries and submission evidence |
| [Anabhayan's contribution record](MEMBER-A-HANDOFF.md) | Intake design, reported checks and dashboard cross-review |
| [Member B walkthrough](MEMBER-B-WALKTHROUGH.md) | Approval transaction, race, pattern decision and receipt/history explanation |
| [Jasdeep's contribution record](MEMBER-C-RECEIPT.md) | Receipt design, implementation and his reported Mac checks |
| [Team demo](#live-demo-trace) | A complete intake → decision → receipt walkthrough |

## Current project status

**Implemented and checked locally.** Intake validation and pending receipts, the coordinator queue and capacity controls, atomic decisions and history writes, and Jasdeep's receipt progression/history all run together. The State-pattern comparison is complete.

**Integration revision.** The integration branch combines current main at `476fdf4` (Anabhayan's intake and isolated scheduling prototype, Jasdeep's specification and receipt/history) with B's State comparison, coordinator boundary fix and group documents. The merged application passed all 73 tests locally. The finishing work is tracked in [PR #4](https://github.com/dlg309/Group-Customer-Studio/pull/4). Its integrated code passed [GitHub Actions](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737019540), including the complete suite and both stylesheets.

**Still open.** Each person completes their own walkthrough, and the team records actual classmate feedback, simulated acceptance and individual portfolio URLs. Anabhayan's [isolated scheduling prototype](prototypes/harbor-week.html) remains a separate design exploration. The tested Flask workflow uses the three fixed shifts.

## Run in the VS Code terminal

Use Python 3.11. Run commands from this repository's root. Node.js/npm is needed for the CSS formatting check.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m flask --app harbor_helpers init-demo
.\.venv\Scripts\python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

### macOS and Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m flask --app harbor_helpers init-demo
.venv/bin/python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

### Windows Git Bash

```bash
py -3.11 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m flask --app harbor_helpers init-demo
.venv/Scripts/python.exe -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

Open [Request a shift](http://127.0.0.1:5182/shifts/) or the [Coordinator dashboard](http://127.0.0.1:5182/coordinator/). The header connects both flows. Submission redirects to a persistent request receipt.

Initialization creates three shifts with two places each and four synthetic pending requests. Repeating initialization preserves existing records in `instance/harbor-demo.sqlite3`. Every teammate has a local demo database. Shared application code lives in this repository.

The demo runs on loopback with fictional data. Public access requires server-side coordinator authorization and a private queue. Payments, notifications, real personal data and external integrations are outside the current scope.

## How the parts work together

| Workflow | Entry point | Shared operation | Result |
| --- | --- | --- | --- |
| Intake | `GET/POST /shifts/` | `submit()` validates and writes request plus initial history | Pending receipt with a generated request ID |
| Coordinator review | `GET /coordinator/` | `dashboard()` reads queue and capacity in one snapshot | Status filters, capacity summaries and pending actions |
| Decision | `POST /coordinator/requests/<id>/transition` | `transition()` locks, validates, checks capacity and writes decision/history atomically | Success redirect or a visible refusal |
| Receipt | `GET /shifts/requests/<id>` | `receipt_with_history()` reads status and ordered events together | Current outcome, progression and recorded history |

The shared database has `shifts`, `volunteer_requests` and `request_status_history`. Stored statuses map to the UI through one `STATUS_LABELS` definition. Remaining capacity equals maximum capacity minus approved count. The detailed contract lives in the [customer notes](customer-kit/CUSTOMER-NOTES.md#coordinator-handoff-contract).

## Owners and cross-review

The table records agreed ownership and available evidence.

| Member | Agreed responsibility | Recorded contribution | Cross-review |
| --- | --- | --- | --- |
| A · Anabhayan Ahruran | Volunteer intake, availability and validation | Radio-based shift selection, stored availability, field-specific errors and intake tests at `5b2d99b`, merged into the combined revision | B's dashboard review is recorded in A's handoff. Pattern review remains pending. |
| B · Diego G. | Coordinator dashboard, decision/capacity enforcement and integration | AI-assisted baseline, atomic transactions, coordinator tests, pattern comparison and A+B+C integration | C's receipt, history and durability |
| C · Jasdeep Nagra | Receipt, history retrieval and durability checks | Shared specification, receipt redesign, read-only history query, missing-request handling and receipt tests | A's intake and validation |

The earlier brief assigns C broader shared rules/history writes. Jasdeep's proposed specification assigns C receipt/history reads and B the decision transaction. The integrated code follows the latter interface. The agreed split gives Diego shared infrastructure and Jasdeep the receipt and request history. Approval for new shared interfaces remains pending.

A reviews B, B reviews C, and C reviews A. AI-assisted review evidence appears below. Each teammate should record their actual walkthrough and reviewed revision before presenting it as personal review work. Jasdeep's own design and verification record remains linked above.

### Cross-review follow-up

Anabhayan's handoff records three dashboard findings. Decision feedback returns focus/scroll to the top, a full shift still offers Confirm until the server refuses it, and repeated volunteer labels produce identical accessible button names across shifts. The team response and observed human retests are pending. His proposed availability-only store query also awaits a decision. These are teammate technical observations. The real classmate task and retest record below remains open.

## Reproduce the checks

Run these in a second terminal from the repository root.

### Windows PowerShell checks

```powershell
.\.venv\Scripts\python -m playwright install chromium --only-shell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
npx --yes prettier@3.6.2 --check "harbor_helpers/static/*.css"
```

### macOS and Linux checks

```bash
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
npx --yes prettier@3.6.2 --check "harbor_helpers/static/*.css"
```

### Windows Git Bash checks

```bash
.venv/Scripts/python.exe -m playwright install chromium --only-shell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
npx --yes prettier@3.6.2 --check --end-of-line auto "harbor_helpers/static/*.css"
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
| Final consolidated verification at `28545df` | 73 passed in 10.73 s on Windows/Python 3.12.3, including existing desktop/mobile Chromium cases. Ruff lint and format passed. Prettier initially flagged the Windows CRLF checkout of `coordinator.css`; both stylesheets passed with `--end-of-line auto`. No CSS was changed. [Python 3.11 Linux CI passed](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737305810). |

Pytest reported one dependency deprecation warning. The [CI workflow](.github/workflows/checks.yml) runs the complete suite, Ruff and CSS formatting. Its display name is “Harbor Helpers checks”.

## Review 1 — Plan

[Shared specification and plan](SPEC.md#1-review-1--plan) · [Customer choices and pending agreement](customer-kit/CUSTOMER-NOTES.md#discovery-and-scope) · [Peer feedback and issue disposition](SPEC.md#real-peer-feedback-and-issue-disposition)

The plan records both workflow options, four stories in build order, agreed ownership, and verification criteria. Simulated customer agreement, Review 1 State-pattern sign-off, and real peer feedback and retesting remain pending. The later integration comparison is documented separately.

## Review 2 — First Working Slice

**Verified on [`28545df`](https://github.com/dlg309/Group-Customer-Studio/commit/28545dfbc07bbd4efa8e0315e1c5dcf015d1e32c).** The walkthrough used an isolated synthetic SQLite database and two local Flask-serving processes. Reproduce it with the [isolated Git Bash setup](MEMBER-A-HANDOFF.md#git-bash-setup-and-checks) and restart against the same database path.

| Check | Observed result |
| --- | --- |
| Save a valid request | Submitted **Review Two Fern** for Pantry packing. `POST /shifts/` returned **303** to receipt **#5**, which showed **Pending review**. The request appeared in the coordinator’s Pending review queue. Requests and history each grew from four rows to five. |
| Reject invalid input | Submitted a whitespace-only label. The server returned **400** and displayed the label-length error. All five request rows and five history rows were unchanged. |
| Restart and reopen | Stopped the first process and started the second against the same SQLite file without reseeding. The pending queue and receipt still showed **#5**. All request and history rows matched the pre-restart snapshot. |

| Teammate | Individual contribution and cross-review status |
| --- | --- |
| Anabhayan Ahruran | Redesigned intake, displayed confirmed-only availability, and added validation and keyboard tests. [Technical dashboard cross-review recorded](MEMBER-A-HANDOFF.md#coordinator-dashboard-cross-review). Review of Diego’s pattern comparison remains pending. |
| Diego G. | Built the coordinator dashboard, capacity and decision transaction, shared infrastructure, and integration checks. [AI-assisted receipt cross-review recorded](#member-b-cross-review-of-jasdeep). Diego’s personal walkthrough remains pending. |
| Jasdeep Nagra | Built receipt status and history, read-only retrieval, and receipt tests. [Personal verification recorded](MEMBER-C-RECEIPT.md#automated-checks). Cross-review of Anabhayan’s intake remains pending. |

**Design decision.** Diego’s [completed State-pattern comparison](#state-pattern-comparison) passed all 33 comparison cases. The simpler conditional approach was retained because it keeps the status and capacity checks in one transaction. The State alternative added dispatch and handlers without changing the behavior needed for this workflow.

**Integration evidence.** The [shared verification record](#reproduce-the-checks) reports **73 passing local tests** and successful [integrated CI](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737019540). Real classmate feedback, an observed retest, and simulated customer agreement remain pending. See the [peer record](#real-classmate-usability) and [customer notes](customer-kit/CUSTOMER-NOTES.md).

<a id="review-3"></a>

## Review 3 — Integrated Build

**Integration evidence.** [PR #4](https://github.com/dlg309/Group-Customer-Studio/pull/4) combined intake, coordinator decisions and receipts on the same SQLite database. The [verification record](#reproduce-the-checks) reports **73 local tests passed**. The walkthrough below used two independent Flask-serving processes and one temporary synthetic database against `28545df`. No development records were used.

| Workflow | Observed result |
| --- | --- |
| Submit and review | Submitted **Integrated Osprey** for Pantry packing. Request **#5** appeared in the pending queue and receipt, had one stored pending event, and left **2 of 2** places open. [Browser evidence](tests/test_browser.py) |
| Decide and revisit | Confirmed **#5**. Its original receipt showed Confirmed, stored history read pending → approved, and availability dropped to **1 of 2**. Confirmed **#1** to fill the shift. [Decision checks](tests/test_coordinator.py) · [Receipt checks](tests/test_receipt.py) |
| Refuse at capacity and decline | Trying to confirm **#2** returned **409**. All shift, request, and history rows matched the before snapshot. **#2** stayed pending with its initial event only, and availability stayed at **0 of 2**. Declining **#3** was allowed and left capacity unchanged. [Pattern and history assertions](tests/test_pattern_comparison.py) · [Transaction tests](tests/test_decisions.py) |
| Restart | Reopened the same database without reseeding. Stored rows matched and receipts **#5**, **#2**, and **#3** returned identical HTML to their pre-restart Confirmed, Pending review, and Declined pages. The coordinator queue still showed **0 of 2** places open for Pantry packing. |

**Simulated customer change.** The optional per-shift queue filter has not been introduced or accepted in the recorded conversation. Deferral was proposed to keep the finishing work focused on the existing workflow. The team’s decision and the simulated customer’s response remain pending. See the [customer change record](customer-kit/CUSTOMER-NOTES.md#change-request-not-introduced).

<a id="review-4"></a>

## Review 4 — Improve and Hand Off

**Reproduce the demo.** Use Python 3.11 and the [Windows or macOS/Linux setup](#run-in-the-vs-code-terminal) on the [verified integrated revision](https://github.com/dlg309/Group-Customer-Studio/commit/28545dfbc07bbd4efa8e0315e1c5dcf015d1e32c). Install the requirements, run `init-demo`, and start Flask on `127.0.0.1:5182`. The initializer preserves existing demo records. Use the same `instance/harbor-demo.sqlite3` when restarting and record the generated receipt URLs. Follow the [demo trace](#live-demo-trace) and run the [documented checks](#reproduce-the-checks) from a second terminal.

| Story | Technical acceptance check and evidence | Simulated customer acceptance |
| --- | --- | --- |
| S1 · Request | A valid label creates one pending request and its initial history. Invalid labels, unknown shifts and active duplicates are rejected. Pending submissions leave available places unchanged. [Intake checks](tests/test_intake.py) | Pending |
| S2 · Review | Find the right request and shift in the queue. Verify the Pending review, Confirmed and Declined filters and capacity display at phone and desktop widths. [Chromium checks](tests/test_browser.py) | Pending |
| S3 · Decide | Confirm while space remains. Refuse the third confirmation at capacity without changing state or history, then decline a pending request. [Coordinator checks](tests/test_coordinator.py) · [Transaction checks](tests/test_decisions.py) | Pending |
| S4 · Explain the result | On the same receipt URL, verify the stored outcome and ordered history. Check a missing ID and reopen the same database after restart. [Receipt checks](tests/test_receipt.py) · [Restart evidence](#review-3--integrated-build) | Pending |

**Ownership and handoff.** [Anabhayan Ahruran](MEMBER-A-HANDOFF.md) owns volunteer intake and recorded the dashboard cross-review. [Diego G.](MEMBER-B-WALKTHROUGH.md) owns the coordinator dashboard and shared infrastructure. His AI-assisted receipt cross-review and pattern comparison are recorded below. [Jasdeep Nagra](MEMBER-C-RECEIPT.md) owns the receipt and request history and recorded his Mac and manual checks. Each teammate’s own walkthrough and remaining review status belong in the [team record](#owners-and-cross-review). The scheduling calendar remains a separate future prototype.

**Checks and open evidence.** The shared run recorded **73 passing tests**, including Chromium, plus passing Ruff lint, Ruff format and Prettier. The [main CI run](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737305810) passed. These checks support the story acceptance criteria. Jasdeep’s cross-review of intake, Anabhayan’s pattern review and Diego’s personal receipt walkthrough remain open. Real classmate feedback, an issue with a response and meaningful change, an observed reviewer retest, and simulated customer acceptance remain pending. See the [peer review record](#real-classmate-usability) and [simulated acceptance record](customer-kit/CUSTOMER-NOTES.md#final-acceptance-pending).

**Uncoached handoff task.** Ask a classmate to choose a shift, submit a fictional label, and explain whether a place was reserved. Record the revision, time, help requested and observed difficulty. Link the real GitHub issue, owner response and meaningful fix when available, then observe the same task on the fixed revision.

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
