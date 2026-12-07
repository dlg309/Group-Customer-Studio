# Harbor Helpers handoff for Anabhayan

Anabhayan’s presentation and review material for `member-a/volunteer-intake`. Scope and ownership follow the proposed shared specification at `cc4f00e`. The team’s README and customer notes remain the shared record.

## Review 2 · First Working Slice

I built the volunteer intake redesign on the existing Flask and SQLite workflow. A volunteer chooses one of three shifts, enters a fictional label, and receives the existing pending receipt after a valid submission. The request also appears in the coordinator queue. The intake page preserves entered values and associates server errors with the relevant controls.

The original dropdown was compact and familiar, but it hid the three choices and showed no availability. A single bordered radio group lets volunteers compare shifts and remaining places before choosing. It uses forest green text and controls, a sage selection state, and an off-white background with the shared Harbor Helpers masthead. The visible choices take more vertical space on phones and require an aggregate database read. The options stack on narrow screens, and native radios work without JavaScript. Full shifts stay selectable because a request can enter review even when all places are confirmed.

Evidence includes the [intake template](harbor_helpers/templates/shifts.html), [intake route](harbor_helpers/volunteer.py), [intake tests](tests/test_intake.py), and the dashboard cross-review below. The original Flask setup, store, receipt, and coordinator workflow came from the team baseline. AI assisted with the redesign, tests, and review draft.

## Review 3 · Integrated Build

Anabhayan’s final checkout passed **28 tests** on Python 3.12.3, including the 22 baseline cases, with one existing pytest fixture deprecation warning. The suite covered valid label boundaries, invalid input, duplicate requests leaving storage unchanged, CSRF enforcement, pending and full-shift behavior, persisted decisions and history after reopening the database, and the existing receipt workflow. Chromium checked keyboard interaction and error recovery at 390 and 1280 px. Ruff lint and formatting and Prettier for both stylesheets passed. The Prettier command used automatic line-ending detection on Windows.

The combined revision passed 73 tests. The shared [integrated build record](README.md#review-3--integrated-build) links the full lifecycle, full-shift refusal and restart verification. The simulated change decision is pending in [customer notes](customer-kit/CUSTOMER-NOTES.md). Diego’s State-pattern comparison is complete. Anabhayan’s review of it remains pending.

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

If approved, start by adding start and end timestamps to the three existing shifts and feed both screens from one weekly query. Keep current shift IDs, CSRF, request routes, and the server-side confirmation rule. Recurring shifts would need separate occurrence IDs so capacity and duplicate checks apply to the right date. The prototype has no app or database integration.

## Individual contribution and presentation

**Individual contribution.** I redesigned volunteer intake, displayed confirmed-only availability, improved accessible validation, expanded intake coverage, and cross-reviewed Diego’s dashboard. The route continues to use the team’s submission and receipt workflow.

**Three-minute demonstration.**

1. **0:00–0:30** Explain the fictional coordinator’s problem. Volunteers need to see availability and understand that a request reserves no place. Identify intake as your responsibility.
2. **0:30–1:30** Open the [local intake](http://127.0.0.1:5183/shifts/) using the setup below. Compare the three native choices with the old dropdown. Tab to the choices, arrow to Garden crew, enter `Demo Fern`, and submit. Show Pending review on Jasdeep’s receipt and two places still open when you return.
3. **1:30–2:15** Re-select Garden crew, submit three spaces, and show the server error, visible focus, and preserved selection. Resize to phone width and show the stacked choices and database-backed counts.
4. **2:15–2:45** Show the [radio markup and error associations](harbor_helpers/templates/shifts.html#L13), [CSRF check and availability read in `shifts()`](harbor_helpers/volunteer.py#L17), and [availability regression test](tests/test_intake.py#L44). Distinguish the 28 intake-revision tests from the team’s 73 integrated tests.
5. **2:45–3:00** Credit Diego’s dashboard and transaction and Jasdeep’s receipt/history. Point to the scheduling prototype as future work, then name the pending peer and customer evidence.

**Likely professor questions.**

| Question | Answer |
| --- | --- |
| Why replace the dropdown? | Native radios expose all three counts before selection and support arrow-key navigation. The tradeoff is extra vertical space on phones. |
| How is availability computed? | SQLite supplies capacity and the confirmed count. The page shows capacity minus confirmed requests. Pending requests use no place. |
| What protects against invalid input or two confirmations for one place? | The route checks CSRF and the store validates the label and shift. Diego’s transaction locks before rechecking capacity and writes status and history together. |
| How did you verify accessibility? | Chromium tested keyboard selection, focus, error recovery and layout at 390 and 1280 px. Screen-reader testing remains open. |
| What did you own and what remains? | I owned intake and its checks and cross-reviewed the dashboard. Diego owned coordinator decisions and Jasdeep owned receipts/history. The calendar is an isolated concept. Human retests and simulated acceptance are still pending. |

**Portfolio case study.** Harbor Helpers is a fictional volunteer organization whose coordinator needs to match requests to limited places. I owned volunteer intake. The original dropdown hid the shift choices and their capacity, so I replaced it with a responsive group of native radio controls that displays all three counts drawn from SQLite. Pending requests reserve no place. I kept the shared Flask submission and CSRF flow, connected server validation errors to their controls, and checked keyboard recovery and responsive layout at 390 and 1280 px. The intake revision passed 28 tests and the integrated team revision passed 73. My technical cross-review found that dashboard decisions returned mobile focus and scroll to the top. AI assistance supported implementation, tests and documentation. The separate scheduling prototype uses fictional data and has no Flask or SQLite integration. Screen-reader testing, the real peer retest, and simulated customer acceptance remain open. [Repository](https://github.com/dlg309/Group-Customer-Studio) · [Intake PR #3](https://github.com/dlg309/Group-Customer-Studio/pull/3) · [Intake CI](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47724838312) · [Integrated CI](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47737305810).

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
export HARBOR_DEMO_DB="$(.venv/Scripts/python.exe -c 'from pathlib import Path; from tempfile import mkdtemp; print(Path(mkdtemp(prefix="harbor-demo-")) / "demo.sqlite3", end="")')"
.venv/Scripts/python.exe -c 'import os; from harbor_helpers import create_app; from harbor_helpers.demo import initialize_demo; app = create_app({"DATABASE": os.environ["HARBOR_DEMO_DB"]}); initialize_demo(app.extensions["coordinator_store"]); print(app.config["DATABASE"]); app.run(host="127.0.0.1", port=5183)'
```

Open [volunteer intake](http://127.0.0.1:5183/shifts/) and [coordinator dashboard](http://127.0.0.1:5183/coordinator/). To verify restart persistence, stop Flask and rerun only the last line in the same terminal. It reuses the temporary SQLite file and preserves initialized records. Run the checks from a second Git Bash terminal.

```bash
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/ruff.exe check .
.venv/Scripts/ruff.exe format --check .
npx --yes prettier@3.6.2 --check --end-of-line auto harbor_helpers/static/coordinator.css harbor_helpers/static/volunteer-intake.css
```

The local CSS command accommodates Windows checkout line endings. The integrated Linux CI workflow checks both stylesheets using Prettier’s default line-ending check.
