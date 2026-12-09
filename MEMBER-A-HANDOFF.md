# Harbor Helpers handoff for Anabhayan

Anabhayan’s presentation and review material for `member-a/volunteer-intake`. Scope and ownership follow the proposed shared specification at `cc4f00e`. The team’s README and customer notes remain the shared record.

## Review 2 · First Working Slice

I built the volunteer intake redesign on the existing Flask and SQLite workflow. A volunteer chooses one of three shifts, enters a fictional label, and receives the existing pending receipt after a valid submission. The request also appears in the coordinator queue. The intake page preserves entered values and associates server errors with the relevant controls.

The original dropdown was compact and familiar, but it hid the three choices and showed no availability. A single bordered radio group lets volunteers compare shifts and remaining places before choosing. It uses forest green text and controls, a sage selection state, and an off-white background with the shared Harbor Helpers masthead. The visible choices take more vertical space on phones and require an aggregate database read. The options stack on narrow screens, and native radios work without JavaScript. Full shifts stay selectable because a request can enter review even when all places are confirmed.

Evidence includes the [intake template](harbor_helpers/templates/shifts.html), [intake route](harbor_helpers/volunteer.py), [intake tests](tests/test_intake.py), and the dashboard cross-review below. The original Flask setup, store, receipt, and coordinator workflow came from the team baseline. AI assisted with the redesign, tests, and review draft.

## Review 3 · Integrated Build

Anabhayan’s final checkout passed **28 tests** on Python 3.12.3, including the 22 baseline cases, with one existing pytest fixture deprecation warning. The suite covered valid label boundaries, invalid input, duplicate requests leaving storage unchanged, CSRF enforcement, pending and full-shift behavior, persisted decisions and history after reopening the database, and the existing receipt workflow. Chromium checked keyboard interaction and error recovery at 390 and 1280 px. Ruff lint and formatting and Prettier for both stylesheets passed. The Prettier command used automatic line-ending detection on Windows.

The combined revision with Jasdeep’s receipt changes remains unverified. Once selected, repeat the intake-to-decision trace, full-shift refusal, and server restart on that revision. The simulated change decision is pending in [customer notes](customer-kit/CUSTOMER-NOTES.md). Diego owns the State-pattern comparison and Anabhayan’s review of it is pending.

## Review 4 · Improve and Hand Off

The final 1280 px desktop and 390 px mobile Chromium screenshots show all three shifts with two places open, with Garden crew selected by keyboard. Both views had visible focus and no horizontal overflow. Sampled contrast ratios were 6.16:1 for secondary text on sage, 11.80:1 for white button text on forest green, and 3.59:1 for the control border on off-white. Screen-reader verification remains open.

The isolated demo starts fresh with the commands below. That database is separate from development records. Real peer evidence still needs a task, observation, issue link, meaningful change, and observed retry. Simulated customer acceptance and team revision selection are also pending.

## Coordinator dashboard cross-review

The previous Chromium review verified status filters, both decisions, and capacity accuracy. The dashboard and intake share the masthead, type hierarchy, and green palette. The intake groups three shift choices for comparison. The dashboard uses denser rows for reviewing requests. No dashboard overflow was observed at 320, 390, or 1280 px.

| Severity | Observation and reproduction | Suggested change |
| --- | --- | --- |
| Medium | At 390 px, Tab to **Confirm Finch** and press Enter. Focus returns to the page body and scroll resets to the top. The same happened on a full-shift refusal. Both notices were readable when reached. | Focus the notice or queue heading after a decision. Include the volunteer label in the success notice. |
| Medium | Confirm Finch and Puffin for Pantry packing. The card says **Full**, yet Tern still has an enabled **Confirm** button. Clicking it returns 409 and leaves Tern pending. | Disable Confirm for rows already known to be full, show why, keep Decline available, and preserve the server-side refusal for stale pages. |
| Low | Submit `Finch` for Garden crew while the seed request remains pending for Pantry packing. Both decisions have the accessible name **Confirm Finch**. | Add the shift to the accessible decision name or description. |

This was a technical cross-review. Teammate decisions on the findings and real classmate feedback are pending.

## Proposals for team approval

**Availability.** Intake currently calls `dashboard("approved")` on GET and on validation failures. That runs a grouped shift read and a separate approved-queue read whose rows are discarded. Add `CoordinatorStore.shift_availability()` as a read-only method. Return rows in shift ID order with `id`, `label`, `maximum_capacity`, and `approved`. The existing template can use those rows directly. Keep `shifts()` and `dashboard()` compatible, then change the intake call. Leave schema and decision logic as they are. Verify the method returns each shift, including those with zero approvals.

```sql
SELECT s.id, s.label, s.maximum_capacity, COUNT(r.shift_id) AS approved
FROM shifts AS s
LEFT JOIN volunteer_requests AS r
    ON r.shift_id = s.id AND r.status = 'approved'
GROUP BY s.id, s.label, s.maximum_capacity
ORDER BY s.id;
```

The current validation feedback maps stable baseline messages to fields. If the team revises the error contract, prefer optional machine-readable error codes while retaining the human-facing messages and HTTP statuses.

**CI.** Replace the current Prettier step in `.github/workflows/checks.yml` with this command so both stylesheets are checked on push and pull request.

```yaml
- run: npx --yes prettier@3.6.2 --check harbor_helpers/static/coordinator.css harbor_helpers/static/volunteer-intake.css
```

**Manager authentication.** If the team later approves public deployment, use separate coordinator authentication and server-side authorization for both the private queue and decisions. Keep the current demo bound to loopback with synthetic data.

**Integration.** Jasdeep’s receipt branch and Anabhayan’s work both touch `base.html`, `volunteer.py`, and `tests/test_browser.py`. Preserve both changes and verify them together after the team selects the revision. Approval for the store method, CI edit, and broader scope is pending.

## Future improvement · Weekly scheduling

The [isolated scheduling prototype](prototypes/harbor-week.html) uses fictional data. Volunteers can compare dated time slots and see which are full before selecting. Coordinators can scan a weekly grid, inspect the requests for a specific shift, and try simulated decisions. On mobile, the coordinator view shows the selected day.

The standalone prototype uses in-memory fixtures. Its lanes and day navigation were the starting point for the integrated views below.

## Weekly scheduling integration

Member A (Anabhayan) integrated the existing prototype into the volunteer and coordinator workflow with Codex assistance. The prototype demonstrated date and time selection, overlap lanes, and a mobile day view. GitHub main already showed shift times, capacity, and decisions, but coordinators had to infer overlap from queue rows.

| Before | After | Files |
| --- | --- | --- |
| Public intake listed all slots together. Flask slot names omitted date and time from their programmatic descriptions. | Public intake filters times by date and verifies that the slot matches. Flask exposes the schedule and availability together on each native slot choice. The public receipt includes the chosen date and time. | `docs/app.mjs`, `docs/demo.mjs`, `docs/style.css`, `harbor_helpers/templates/shifts.html` |
| The calendar ran on separate fixtures. Coordinators could see individual request times in the queue. | Both dashboards show pending and confirmed requests in side-by-side lanes, with text and distinct colors. Week buttons, a mobile day picker, and keyboard-activated details support calendar navigation above the queue. Declined requests remain in the queue and receipt history. | `docs/calendar.mjs`, `docs/calendar.css`, `docs/index.html`, `harbor_helpers/coordinator.py`, `harbor_helpers/templates/coordinator.html`, `harbor_helpers/static/coordinator.css` |
| Flask had display-only dates for its seeded slots. | The calendar maps each existing request to structured time data through its shift. It uses existing shift IDs, SQL data, CSRF, transactions, and history. The public demo keeps its separate fictional session data. | `harbor_helpers/presentation.py`, `harbor_helpers/coordinator.py`, `harbor_helpers/__init__.py` |

The Flask calendar covers the three seeded shifts. Requests for shifts without published times stay in the queue. Recurring shifts and volume beyond the fixed fixtures would need dated occurrence IDs for per-slot capacity and duplicate checks.

**Verification.** 86 pytest cases and six Node tests passed. Coverage included overlapping requests, reload persistence, invalid intake, full shifts, confirmation, decline, and receipt history. Chromium exercised a live Pages decision and the branch preview on desktop and mobile. Ruff and Prettier passed.

**Screenshots.** [Published queue before](review-evidence/published-before.png) / [Branch weekly schedule and queue](review-evidence/branch-desktop.png) / [Mobile day view with request details](review-evidence/branch-mobile.png).

**Public release.** The Pages demo opens on volunteer scheduling sign-in. Public accounts have copy and autofill controls, registration creates volunteer-only accounts, and My Requests links each account's dated requests to the existing receipts and status history. Shared demo data persists in local browser storage while the selected account stays in the current tab. Resetting clears fictional registrations and decisions. Flask continues to use the existing SQLite workflow.

## Individual contribution and presentation

**Individual contribution.** I redesigned volunteer intake, displayed confirmed-only availability, improved accessible validation, expanded intake coverage, and cross-reviewed Diego’s dashboard. The route continues to use the team’s submission and receipt workflow.

**Two-to-three-minute demonstration.**

1. **0:00–0:35** Open intake. Explain that the old dropdown was compact but hid availability, while the radio group lets you compare all three shifts before selecting. Show the mobile capture.
2. **0:35–1:20** Tab into the options and arrow to Garden crew. Enter three spaces and submit to show the server error and retained selection. Replace the spaces with `Demo Fern` and submit again. On the existing receipt, point out Pending review and return to intake to show two places still open.
3. **1:20–2:30** Show the [native radio markup and error associations](harbor_helpers/templates/shifts.html#L13), [CSRF, submission, and aggregate read](harbor_helpers/volunteer.py#L17), and [availability regression test](tests/test_intake.py#L44). Close with the 28 passing tests and distinguish your intake work from the team’s existing receipt and coordinator workflow.

**Portfolio case study.** Volunteers needed to see how many places were open and understand what a request meant. I replaced the dropdown with a compact, responsive radio group that shows SQLite-backed availability beside each shift. Forest green, sage, and subtle borders connect the form to the shared branding. I kept the existing Flask and CSRF workflow, mapped server validation to the affected controls, and added coverage for label boundaries, duplicates, capacity, and keyboard recovery. All 28 tests passed, and Chromium showed the final layout at 390 and 1280 px without horizontal overflow. My dashboard cross-review also found that a decision returns focus and scroll to the top. The team’s receipt integration and real peer retest remain pending.

### Anabhayan’s change inventory

| File | Contribution |
| --- | --- |
| `harbor_helpers/templates/shifts.html` | Radio selection, availability, error feedback, and pending explanation |
| `harbor_helpers/static/volunteer-intake.css` | Intake-scoped forest green and sage design, focus styles, and responsive layout |
| `harbor_helpers/templates/base.html` | Optional stylesheet block |
| `harbor_helpers/volunteer.py` | Aggregate availability from the existing store and field-specific error associations |
| `tests/test_intake.py` and `tests/test_browser.py` | Validation, availability, and keyboard coverage |
| `MEMBER-A-HANDOFF.md` | Verified results, review evidence, launch instructions, and presentation material |

## Manual testing and peer checklist

- At 390 and 1280 px, check layout, visible focus, text and control contrast, and absence of horizontal scrolling. Tab into the radio group, move with arrow keys, and submit by keyboard.
- Verify the fictional-label hint and shift counts with a screen reader. Trigger a server error and check that it is announced and associated with the correct control.
- Try empty, whitespace-only, overlong, unknown-shift, and duplicate submissions. Check a valid label, a request for a full shift, and that pending requests leave availability unchanged.
- Confirm two requests for one shift, check the third confirmation is refused, and check Decline remains available. Reopen the receipt and restart the app against the same database.
- Ask a real classmate to find an open shift, submit a fictional label, and explain what the receipt means without coaching. Record what happened, link the issue and fix, and observe the same task again.

## Git Bash setup and checks

Run from the repository root. Use Python 3.11 if installed. Replace `-3.11` with `-3.12` if needed and record the version used.

```bash
py -3.11 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m playwright install chromium --only-shell
.venv/Scripts/python.exe -c 'from pathlib import Path; from tempfile import mkdtemp; from harbor_helpers import create_app; from harbor_helpers.demo import initialize_demo; db = Path(mkdtemp(prefix="harbor-demo-")) / "demo.sqlite3"; app = create_app({"DATABASE": db}); initialize_demo(app.extensions["coordinator_store"]); print(f"Demo database {db}"); app.run(host="127.0.0.1", port=5183)'
```

Open [volunteer intake](http://127.0.0.1:5183/shifts/). This command creates a new temporary database each time and prints its path. Run the checks from a second Git Bash terminal.

```bash
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
npx --yes prettier@3.6.2 --check --end-of-line auto harbor_helpers/static/coordinator.css harbor_helpers/static/volunteer-intake.css
```

The local CSS command accommodates Windows checkout line endings. The proposed Linux CI command uses Prettier’s default line-ending check.
