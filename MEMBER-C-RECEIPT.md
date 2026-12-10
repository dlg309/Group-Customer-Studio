# Member C — Request receipt

Jasdeep Nagra · IS218 Group Customer Studio · December 6, 2026

## Plan recorded before implementation

The baseline receipt is compact and already explains the current status. Its shift heading and unlabeled volunteer name leave less room for clear request details, and it has no history. I chose a receipt with labeled details, a short status progression and an ordered history. It takes more space, but volunteers can find their request reference and see when a decision was recorded on the same page.

I’ll reuse the Harbor Helpers header, cards, status colors and receipt URL. A read-only SQLite snapshot will provide the request and its history together. The progression will show Pending review followed by one decision slot. Before a decision, that slot can end in Confirmed or Declined. After a decision, it shows the recorded outcome. History will show only stored events with UTC timestamps.

Acceptance criteria

- The receipt shows the request ID, volunteer label, selected shift and stored current status. Each state explains whether the volunteer has a place, and a missing request returns a helpful 404 with a link to intake.
- History shows only that request’s stored events in event order, with their stored timestamps. Reopening the same database after restarting Flask preserves the receipt and matches the coordinator’s decision.
- At phone and desktop widths, the receipt fits the viewport. Keyboard users can reach the intake link and see where focus is. The current step is identified in text and markup as well as by its color.

## Implementation and contribution

The existing Member B baseline supplied the intake and coordinator workflows, SQLite schema, status writes and initial receipt. My Member C work covers the shared specification revision, this receipt design, the receipt template and CSS, the missing-request response, the read-only history query and the added tests. I used Codex to implement and check this pass.

The receipt reads the current request and its events in one SQLite read transaction. Events are sorted by their stored ID and displayed with the database’s UTC timestamps. The page calls out the current step, shows only the actual final outcome once decided and offers a link back to intake. A request with no event rows gets an empty-history message. Missing and malformed receipt links return a 404 with the same navigation back.

## My manual verification on Mac

- Submitted a Garden crew request and verified the Pending review receipt. Confirmed request #5 and checked the updated receipt, progression and history. Available places decreased from 2/2 to 1/2.
- Submitted request #6 for Supply sorting using the fictional label Robin. Declined it and verified the receipt and history. Available places stayed at 2/2.
- Stopped and restarted Flask. Both receipts, their histories and the coordinator dashboard retained the stored information. An unknown ID showed the Request not found page.
- Used Tab, Shift + Tab and Enter to verify visible focus and the return-to-intake link. In Chrome’s iPhone 16 simulation at normal zoom, the receipt fit and the horizontal overflow check returned `true` for `document.documentElement.scrollWidth <= innerWidth`.

## Automated checks

- **My Mac run.** Playwright Chromium installed successfully. `python -m pytest -q` reported 33 passed in 8.84 seconds with one deprecation warning. This included the 320 px and 1280 px receipt checks. `ruff check .`, `ruff format --check .` (21 files), `git diff --check` and the Prettier 3.6.2 check for `harbor_helpers/static/coordinator.css` all passed.
- **Earlier Codex run.** 28 non-browser tests passed, as did Ruff lint and formatting and `git diff --check`. The temporary SQLite file produced identical receipts and timestamps across two independent Flask test-client processes. The later Mac run provided the full browser and Prettier results.

## Pending course evidence

Real classmate feedback and the issue, fix and observed retest are pending. Member B’s review of the receipt and my review of Member A’s intake are pending. Simulated customer acceptance and final team integration are pending.

## Demo

Start the app using the [README setup](README.md#run-in-the-vs-code-terminal). Submit a fictional label at `/shifts/`, save the receipt URL and show Pending review with its submission timestamp. Confirm it in `/coordinator/` and reopen the receipt to show the same request details and the added decision event. Submit a second request and decline it to show the other outcome. Stop and restart Flask, then revisit both URLs. Open `/shifts/requests/999999` to show the missing-request page and return link.

## Planned enhancements — December 8, 2026

[Issue #12](https://github.com/dlg309/Group-Customer-Studio/issues/12) follows up on my original request tracking work after team integration. The [shared specification](SPEC.md#7-member-c-receipt-enhancements--december-8-2026) records the alternatives, acceptance criteria, and regression plan approved before implementation.

- **Browser demo.** The receipt shows a status and history but leaves the next step implicit. I plan to add a responsive progression list with a visible and programmatic current step. The browser demo will keep its existing history, `sessionStorage`, role switching, and final decision rules.
- **Flask receipt.** After Diego's reopening change, the receipt can display an earlier decision followed by Pending review, but the progression treats pending as new and calls a decision final. I plan to explain when a request is awaiting another decision, show whether a place is currently reserved, and display each reopening and later decision using the saved SQLite events and timestamps. The receipt will keep reading from the existing store.
- **Flask intake.** A successful submission returns to Anabhayan's shift page with a numbered notice. I plan to add a keyboard-accessible **View request status** link to that notice using the ID just saved. Invalid submissions will keep their existing errors without a success link.

The technical review found possible overlap with Diego's [PR #10](https://github.com/dlg309/Group-Customer-Studio/pull/10) in the static demo files and with Anabhayan's [PR #5](https://github.com/dlg309/Group-Customer-Studio/pull/5) and [PR #7](https://github.com/dlg309/Group-Customer-Studio/pull/7) in the shared specification. I plan to verify the browser and Flask flows at phone and desktop widths, use the receipt and link by keyboard, and check that reopened request history survives a Flask restart with the same test database.

## Issue #12 implementation

- **Browser demo.** The two-step list shows Pending review and a decision slot. It marks one step as current in text and through `aria-current="step"`. The receipt heading receives focus on entry, and **Back to requests** focuses that request’s **View status** button. The progression uses the saved demo status and keeps the existing history, scheduling, analytics, and decision rules.
- **Flask receipt.** The receipt still uses the existing SQLite snapshot. A currently pending request gets reopened wording when its latest saved event moves it from Confirmed or Declined back to Pending review. Each reopening remains visible in the timeline alongside its saved UTC timestamp. The current status explains whether the volunteer has a reserved place.
- **Flask intake.** A successful submission still redirects to intake with a 303. Its one-time notice carries the saved ID and renders a native **View request status** link. The existing coordinator notices and dismiss button use the same behavior as before.

### Automated verification for Issue #12

- **Python.** All 75 non-browser tests passed. The new tests cover repeated reopening from both outcomes, saved event order and timestamps, a separate application instance reading the same database, validation, distinct receipt links, and one-time notices.
- **Database restart.** Two independent Flask test-client processes read the same temporary SQLite database. After the first process exited, the second returned identical receipt HTML and all five stored event timestamps. The coordinator’s pending queue and capacity matched the receipt. The local demo database was left untouched.
- **Browser demo.** All four Node rule tests passed. A simulated DOM check verified the current-step markup, receipt explanations, timestamp counts, and focus targets in all three states.
- **Formatting.** Ruff lint and format checks passed, along with Prettier 3.6.2 for the Flask stylesheets, Node syntax validation, and `git diff --check`.
- **My Mac Terminal run.** The full suite reported 93 passed in 20.96 seconds with one existing deprecation warning. This included all 18 Playwright browser tests. The earlier Codex workspace run was blocked at Chromium launch by a macOS Mach port permission error.

### Manual verification and feedback

For Issue #12, I manually reopened both a declined and a confirmed request in Flask and recorded subsequent decisions. In the local public browser demo, I checked a confirmed receipt, its status progression, and its timestamped history. The earlier Mac walkthrough above applies to the original receipt. A separate manual mobile and keyboard walkthrough for Issue #12 and a deployed Pages smoke test remain pending. Teammate and classmate feedback are also pending.

Run the browser checks from the repository root in a regular Mac Terminal:

```sh
source .venv/bin/activate
python -m playwright install chromium
python -m pytest -q
```

## Post-integration verification — December 9, 2026

Integrated the Issue #12 implementation with GitHub main
at dbf9b00, preserving the team's scheduling, account,
request ownership, and shift negotiation functionality.

- Implementation commit: 734a0b9.
- Integration commit: 8b2ef77.
- My Mac Terminal: 100 Python tests passed in 28.52
  seconds, including 23 Playwright browser tests, with
  one existing deprecation warning.
- All 9 Node tests passed.
- Ruff lint and formatting checks passed (31 files).
- Git diff check passed.
- All three merge conflicts were resolved.

These results verify the combined local implementation.
Deployed verification followed after PR #15 merged.

### Deployed verification after PR #15

I manually checked request #5 on the [deployed GitHub Pages demo](https://dlg309.github.io/Group-Customer-Studio/) after [PR #15](https://github.com/dlg309/Group-Customer-Studio/pull/15) merged. I used the fictional volunteer name **Luka** for **Supply sorting** on **Sunday, December 13, 2026**. The request progressed from **Pending review** to **Confirmed**, and the receipt displayed both recorded timestamps. This walkthrough covers the deployed request and receipt flow.

## Final Member C contribution plan — December 9, 2026

The [specification addendum](SPEC.md#8-member-c-volunteer-dashboard-and-receipts--december-9-2026) records the design choices and acceptance checks for the next round. I plan to work from `9280076` on `jasdeep/volunteer-dashboard`.

I approved Section 8 and this plan before implementation. [Issue #16](https://github.com/dlg309/Group-Customer-Studio/issues/16) tracks the dashboard and receipt work.

1. Improve **My Requests** in the public demo. Add account-specific counts, status filters and ID or activity search. Keep the request cards usable on phones and preserve the existing scheduling and request actions. Verify this change on its own.
2. Improve the receipt layouts in the public demo and Flask. Show the existing shift details, make the reservation status explicit, and make progression and timestamped history easier to scan. Verify that the receipts still handle each app's supported proposal, withdrawal, replacement and reopening flows. This is a separate review and merge checkpoint.
3. Consider native print/save as PDF and a calendar download for active confirmed requests after the first two stages are verified. Either can be deferred for the presentation.

For the December 10 presentation, I’ll use the latest verified build and demonstrate My Requests and the receipt updates as each stage is ready. New-stage verification and feedback will be recorded after they happen.

### Proposed GitHub issue

**Member C — Improve My Requests and volunteer receipts**

**Description**

Following [Issue #12](https://github.com/dlg309/Group-Customer-Studio/issues/12) and [PR #15](https://github.com/dlg309/Group-Customer-Studio/pull/15), make it easier for volunteers to find a request, see whether they have a reserved place, and understand changes to their shift.

- [ ] Public My Requests. Add per-account status counts, status filters, ID or activity search, and responsive cards with clear empty and no-results states.
- [ ] Public and Flask receipts. Improve the layout, show the available date, time and location, and make the current reservation and timestamped history easier to read. Preserve each app's existing proposal, withdrawal, reopening and replacement behavior where supported.
- [ ] Verify each core stage independently. Check keyboard navigation, phone and desktop layouts, account isolation, existing request actions and stored history.

Optional follow-ups are native print/save as PDF and an Eastern-time calendar export for confirmed active requests. The core stages can merge independently with the existing storage, scheduling and decision rules.

### Issue #16 implementation and verification

- **Dashboard.** My Requests shows full-account counts and combines status and ID/activity filtering. Withdrawn has its own count and filter. Filtering keeps the active input in place and leaves the request cards, controls and history intact. Returning from a receipt restores the matching receipt button when the card is visible.
- **Receipts.** Both apps show the current stage, reservation status, and available Eastern schedule and location beside the two-stage progression. The timestamped history uses a compact timeline. An active alternate shift appears separately from the selected shift. Flask reads the existing proposal in the same SQLite snapshot as the receipt and retains reopened, withdrawn and replacement history. The public demo continues to use its existing simulated account and scheduling data.
- **Automated checks.** Before the receipt changes, all 10 Node checks passed for the dashboard checkpoint. The targeted Flask receipt, planning and intake run passed 26 tests. The combined implementation passed 79 non-browser Python tests, all 10 Node tests, Ruff lint and formatting, Prettier for the Flask stylesheets and Git diff checks. A simulated DOM check verified the public receipt markup for proposals, confirmation, withdrawal, replacements, timestamps and account ownership. All Flask tests used temporary databases, and the existing local database checksum matched.
- **Workspace browser verification.** The initial dashboard and full-suite runs in the workspace stopped at Chromium launch with a macOS Mach port permission error. I completed the browser-inclusive run in my regular Mac Terminal after the fixes below.

### Issue #16 core approval and Mac verification

I approved the dashboard and receipt changes after these fixes and retests:

- **Accessible status filter label.** The 320 px dashboard test first stopped at `status.focus()`. The exact label lookup included option text because the dropdown was nested in its label. I linked a standalone label to the dropdown by ID and kept the exact lookup and keyboard assertions. On retest, both widths passed the functional and accessibility assertions, and 1280 px passed the entire case.
- **Narrow-screen Change shift dropdown.** The 320 px case then failed the horizontal overflow assertion after clearing filters. The longest Change shift option on pending request #5 expanded the control's grid column beyond the card. The CSS fix allows that column to shrink on narrow screens. Both dashboard cases passed at 320 px and 1280 px after the fix.
- **Full suite on my Mac.** 104 pytest cases passed in 28.57 seconds with one existing deprecation warning, including all 25 Playwright browser cases.
- **My local demo walkthrough.** I manually verified volunteer submission, My Requests, the summary counters, search and filters, receipt layout, coordinator confirmation, the updated recorded history, and mobile presentation. Everything worked as expected.

### Receipt printing verification

Both applications open the browser's native dialog with **Print / Save as PDF**. The receipt print styles keep request and schedule details, status and reservation explanations, progression, recorded history, and any proposal or replacement information. They hide site navigation and interactive controls.

- **My Mac Terminal.** Both focused printing browser tests passed in 2.04 seconds, with 25 deselected cases and one existing deprecation warning. The Flask case creates 50 history events in a temporary SQLite database, checks the final recorded transition in print media, and verifies that Chromium generates more than one Letter-size PDF page.
- **My PDF review.** I saved and reviewed a confirmed public demo receipt for request #5, fictional volunteer John, Pantry packing, and a pending Flask receipt for request #11, fictional volunteer Tom, Garden crew. Both showed the available shift details, reservation explanation, progression and history. Navigation and interactive controls were absent from both PDFs.

To rerun the browser-inclusive suite against this checkout from a regular Mac Terminal:

```sh
env -u HARBOR_PAGES_TEST_URL .venv/bin/python -m pytest -q
```

### Integration with PR #17

I integrated the volunteer dashboard and receipt changes with main at `42d0cb6`. I resolved four conflicts. In `docs/app.mjs`, I kept the new workspace navigation, My Schedule, Notifications, and live recommendations alongside the dashboard filters, focus return, and native print action. In `docs/style.css`, the new workspace styles remain the base, and the dashboard and receipt additions use the forest-green theme tokens. The print rules now hide the workspace navigation. The browser and Flask test conflicts retain the new Find Shifts and proposal labels alongside the dashboard, receipt and printing checks.

The integration passed 80 non-browser pytest cases, 11 Node tests, Ruff, Prettier and Git whitespace checks. Pytest collected 116 cases. The workspace's Chromium launch stopped at a macOS permission error, leaving 36 browser cases to run on a regular Mac Terminal. The earlier two passing print cases and the two reviewed PDFs are pre-integration evidence.

After importing the integration commits, my regular Mac Terminal run passed all 116 pytest cases in 44.26 seconds, including all 36 browser cases, with one existing deprecation warning. This verifies the integrated baseline before My Schedule summaries and calendar exports.

```sh
env -u HARBOR_PAGES_TEST_URL .venv/bin/python -m pytest -q
```

## My Schedule and calendar work

I approved the [Section 9 specification](SPEC.md#9-my-schedule-summaries-and-calendar-export) and contribution plan before implementation. The first stage adds account-scoped counts, confirmed scheduled volunteer hours, and the next confirmed shift to the public My Schedule page. The second adds a single-shift download on eligible receipts and a bulk download of upcoming active confirmed shifts on My Schedule. The specification records the ownership rules, Eastern time conversion, eligibility and regression checks.

### Section 9 implementation and verification

- **My Schedule summaries.** Counts cover the signed-in volunteer's active requests across calendar weeks. The hours total uses valid confirmed shift times and identifies missing timing. The next shift uses the earliest eligible start and shows the Eastern schedule and available location. The calendar retains its selected week when a change in another tab refreshes the schedule.
- **Calendar exports.** The public demo checks the current account and request state at download time. Flask rechecks the saved request before serving an individual file. The exports use UTC times converted from Eastern schedule data, omit volunteer labels, and use a stable event ID for the same request. The receipt and My Schedule explain that calendar downloads are snapshots.
- **Automated checks.** Stage 1 passed 13 Node tests. The final build passed 24 focused calendar, receipt and planning pytest cases, all 87 non-browser pytest cases, and 14 Node tests with the process set to `Pacific/Auckland`. Tests covered winter and summer offsets, invalid and ambiguous times, filtering, file text, and stable IDs. Ruff, Prettier and Git whitespace checks passed. Flask tests used temporary databases and the existing database checksum matched.
- **Final Mac regression.** My regular Mac Terminal run passed all 123 pytest cases, including all 36 browser cases, in 44.11 seconds with one existing deprecation warning.
- **Final manual walkthrough.** My Requests showed 2 total, 1 pending and 1 confirmed. My Schedule showed 1 confirmed shift, 1 pending shift and 2 confirmed scheduled volunteer hours. The next confirmed shift was Pantry packing on December 12, 9–11 a.m. Eastern, at Harbor pantry. I verified the weekly calendar entries, receipt history, print controls and calendar download controls. The calendar downloads opened and displayed correctly in my calendar application.
- **Remaining print verification.** The automated 50-event Flask test verified that Chromium generated multiple Letter-size PDF pages. A visual check of page breaks and the final history entry on a long printed receipt remains open.
