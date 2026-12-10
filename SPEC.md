# Harbor Helpers — Shared Project Specification

**Course:** NJIT FA26-IS218003 · Group Customer Studio  
**Customer:** Luis Rivera, fictional volunteer coordinator  
**Repository:** [Group-Customer-Studio](https://github.com/dlg309/Group-Customer-Studio)  
**Status:** Shared scope and technical plan. Local integration is checked. Ownership and customer agreements await team review (December 6, 2026).

**Existing baseline:** [`1b74a48`](https://github.com/dlg309/Group-Customer-Studio/commit/1b74a48e8b6fc8b858590a03225c46ea96de1f7d)

## Project record and planning history

This specification consolidates the team's original planning document, *Group Customer Studio - IS218*, including its review roadmap, proposed technical plan and member-specific agent briefs. The original plan preceded or accompanied initial development; this revision is being prepared after Member B's initial implementation. It does not establish that every decision was approved before coding began.

- [Shared project record, setup and Reviews 2–4](README.md)
- [Simulated customer agreement and proposed interface contract](customer-kit/CUSTOMER-NOTES.md)
- [Harbor Helpers scenario and acceptance requirements](customer-kit/scenarios/volunteer-coordination.md)
- [Customer interview instructions](customer-kit/AGENTS.md)
- [Group project requirements](https://keithwilliams.org/is218-studio/projects/group.html) and [project record guidance](https://keithwilliams.org/is218-studio/templates/project-record.html)

Use **Proposed** for unapproved decisions, **Agreed** only after an actual team/customer decision, **Implemented** for code that exists, and **Checked** for executed verification with evidence. The customer notes hold the actual simulation agreements. The README remains the evolving implementation and review record; link to evidence rather than duplicate it here.

## 1. Review 1 — Plan

### Problem, audience and scope

Harbor Helpers needs a small system that distinguishes a volunteer's interest in a shift from an actual confirmed place. The coordinator needs to review requests without exceeding available capacity. The scenario is fictional; it is not evidence of research with a real volunteer organization.

- **Dream:** A clear, accessible volunteer coordination experience where volunteers understand their requests and staff can manage limited places.
- **Promise:** A locally runnable workflow that accepts a valid synthetic request, stores it as Pending review, displays it in the coordinator queue, permits a valid decision, rejects invalid actions and preserves records after restart.
- **Experiment:** Compare the existing conditional status-transition rules with a small State-pattern alternative. Retain the simpler solution if the alternative adds complexity without a useful benefit.

### Customer scope alternatives

| Option | Approach | Tradeoff |
| --- | --- | --- |
| A — Coordinator-assisted requests | Staff enter requests received in person and review them in one queue. | Fewer user-facing views and less complexity, but volunteers do not submit their own requests. |
| B — Volunteer intake plus coordinator review | A separate intake form collects requests; staff decide through the same stored queue. | A clearer volunteer-facing journey and receipt, but additional interface and validation work. Public hosting would require tested server-side authorization. |

**Proposed selection:** Option B's separate intake and coordinator views, demonstrated locally with synthetic records in a trusted environment. This matches the current implementation and the original planning direction. It is not a public service. Team and simulated-customer agreement on this local arrangement remains pending in the customer notes.

### Scope boundaries

Use exactly three fixed synthetic shifts, each with two places. Existing fixture labels are Pantry packing, Garden crew and Supply sorting. The local workflow includes intake, coordinator decisions and a receipt with stored history. Scope excludes shift creation, calendars, notifications, email, real contact information, live opportunities, payments, cancellation, external integrations and complex accounts. Public access requires coordinator-only server-side permissions and a private queue. The current runtime is a trusted local demo.

### Proposed user flows and design comparison

**Volunteer:** Open intake → select one of the three shifts → enter fictional label → submit → backend validates → receive request reference and Pending review explanation. Invalid submissions return a useful error and create no record. A pending request reserves no place.

**Coordinator:** Open dashboard → inspect capacity and pending queue → select a request → confirm if space remains or decline → see the stored result and updated capacity. Full-shift confirmations and repeated terminal decisions are rejected without changing records.

**Result/handoff:** Open the same request receipt after a decision → read the stored status and its meaning. Restart the server using the existing database → verify the same decisions and capacity.

| Intake design | Benefits | Costs |
| --- | --- | --- |
| A — Existing dropdown and compact form | Simple native control, short implementation, already wired to the backend. | Shift options and availability are less visible before selection. |
| B — Selectable shift cards and compact form | Makes three choices and remaining places visible together; can clarify the distinction between availability and confirmation. | Requires responsive layout, accessible selection controls and a read-only capacity query. |

**Proposed Member A direction:** Improve the existing intake page using shift cards backed by current capacity data, with one compact request form and a clear pending message. Preserve the existing routes and backend rules. Use native labeled radio controls or an equivalently accessible selection mechanism. A full shift is not automatically a reason to reject a request; only confirmation consumes a place. Do not imply a waitlist promise. Compare against the baseline through task checks and teammate feedback, not three separate complete applications. Final layout selection remains pending team review.

| Receipt design | Benefits | Costs |
| --- | --- | --- |
| A — Existing compact receipt | Simple, already displays the stored current status and its meaning. | Limited information hierarchy; no visible history. |
| B — Detailed receipt with status progression and history | Makes the request reference, current outcome and actual recorded events easier to understand. | Requires a scoped layout, a read-only history query and additional tests. |

**Jasdeep (Member C) original design proposal, now implemented locally:** Improve the existing receipt using the same branding and route, with a clear status summary, submitted/pending stage and one alternative terminal outcome (Confirmed or Declined), and actual history timestamps. Do not imply that a coordinator has actively begun reviewing a pending request, invent history, or present Confirmed and Declined as consecutive steps. Use accessible text and responsive layout; preserve the stored state and existing database. Compare against the baseline with actual checks and feedback. Team review of the integrated result remains pending.

### User stories and acceptance criteria (proposed for agreement)

These four stories follow the customer kit. Build/verify them in the order shown; persistence is part of each stored operation, not an optional later feature.

| ID / story | Expected success | Failure and boundary checks | Owner / reviewer | Dependency |
| --- | --- | --- | --- | --- |
| S1 — Request: intake user submits a known shift and valid fictional label. | Unique request ID, stored Pending review record and receipt; no place reserved. | Blank/whitespace-only, 41-character, unknown shift and active normalized duplicate submissions create no request or history. Labels of 1 and 40 characters succeed. A declined request may be submitted again. | A (intake), C (receipt display) / C reviews intake; B reviews receipt | Shared shift IDs, schema and submission contract |
| S2 — Review: coordinator finds requests and available capacity. | Correct request, shift, status and confirmed count; reload and restart retain them. | Empty queue is understandable; pending requests do not consume capacity. | B / A | S1 and existing shared store |
| S3 — Decide: coordinator confirms or declines a pending request. | Confirmation succeeds with capacity; decline succeeds even when full; decision and history saved together. | Third confirmation for a two-place shift fails; repeated terminal action, invalid target and missing request are rejected. Concurrent attempts for one remaining place cannot both succeed. | B (decision UI/routes and shared transaction rules) / A | S1–S2 and transaction contract |
| S4 — Explain the result: user reads the receipt and coordinator sees the same state. | Pending, Confirmed and Declined meanings match the stored record; status and capacity persist across restart. | Unknown receipt ID returns not found; rejected actions leave status and counts unchanged. | C (receipt UI, history retrieval and durability checks) / B | S1–S3 |

## 2. Technical design

### Stack and alternatives

| Approach | Tradeoffs |
| --- | --- |
| Flask + SQLite + HTML/Jinja + CSS (selected in existing baseline; team approval pending) | Lightweight local setup, familiar Python tooling, built-in SQLite support and an existing working implementation. Minimal JavaScript may be used for progressive enhancement but is not required. |
| Node.js + Express + SQLite | JavaScript across the stack is possible, but replacing the working Flask foundation adds development and integration effort without an identified customer need. |

Both can run locally without paid hosting. Keep the existing Flask approach to reduce rework. Use Python 3.11 as documented, Git/GitHub for collaboration, pytest for automated Python tests, Playwright for browser tests, Ruff for linting/static code checks and formatting, Prettier for CSS formatting, and GitHub Actions for CI. Do not treat linting as a complete security assessment.

### Architecture and module responsibilities

```mermaid
flowchart LR
    V[Volunteer intake and receipt] --> VR[Flask volunteer routes]
    C[Coordinator dashboard] --> CR[Flask coordinator routes]
    VR --> S[Shared store and workflow rules]
    CR --> S
    S --> DB[(SQLite requests, shifts and history)]
```

| Existing module | Responsibility |
| --- | --- |
| `harbor_helpers/__init__.py` | App factory, configuration, blueprint registration and demo initialization command. |
| `harbor_helpers/volunteer.py` | Intake/receipt HTTP routes, form handling and error responses. |
| `harbor_helpers/coordinator.py` | Dashboard and coordinator decision HTTP routes. |
| `harbor_helpers/forms.py` | Shared CSRF token generation and validation. |
| `harbor_helpers/store.py` | Persistent reads/writes, submission validation, duplicate prevention and atomic decision rules. |
| `harbor_helpers/demo_schema.sql`, `demo.py` | Database schema and reproducible synthetic fixtures. |
| `harbor_helpers/templates/`, `static/` | Presentation and accessible interaction; no authoritative capacity or approval decisions. |
| `tests/` | Route, store and browser behavior checks. |

Single-responsibility separation keeps display changes from altering stored rules. The app factory accepts an injected store (`create_app(store=...)`), supporting testing and integration without requiring a second production database implementation. Keep existing interfaces stable and agree on shared-file edits before implementation.

### Data, state and interface contract

The detailed proposed schema, form field names and routes already exist in the [customer notes](customer-kit/CUSTOMER-NOTES.md#coordinator-handoff-contract). The following summarizes the contract; resolve discrepancies with the team before editing shared code.

| Data | Existing/proposed representation |
| --- | --- |
| Shifts | `shifts(id, label, maximum_capacity)`; three fixed IDs, capacity 2 each. |
| Requests | `volunteer_requests(id, volunteer_label, shift_id, status)`; generated ID provides creation order. |
| History | `request_status_history(id, request_id, from_status, to_status, changed_at)`; creation event has no previous status. |
| Status | `pending` → Pending review; `approved` → Confirmed; `rejected` → Declined. |

The label must contain 1–40 characters after trimming surrounding whitespace. Active requests are pending or approved; compare normalized labels case-insensitively for the same shift. Declined requests are inactive. Only approved requests count against capacity. Remaining places equal maximum capacity minus approved count. The server enforces these rules, not the page's controls.

| Current status | Confirm | Decline | Move to Pending |
| --- | --- | --- | --- |
| Pending review | Allowed only if a place remains | Allowed even when full | Rejected |
| Confirmed | Rejected | Rejected | Allowed if no duplicate active request exists |
| Declined | Rejected | Rejected | Allowed if no duplicate active request exists |

Moving a Confirmed or Declined request back to Pending review reopens it and records a new history event without reserving capacity. Require the status shown when the coordinator opened the queue so stale forms cannot overwrite newer decisions.

Use parameterized SQL, foreign keys and an atomic transaction for status and history updates. The existing adapter uses `BEGIN IMMEDIATE` to serialize writers before checking capacity. Rejected operations must leave stored records unchanged. Use the same database for receipt and queue reads.

Preserve `GET/POST /shifts/` (`volunteer_label`, `shift_id`, `csrf`), `GET /shifts/requests/<id>`, `GET /coordinator/` and the coordinator transition POST route. Preserve `submit`, `receipt`, `shifts`, `dashboard` and `transition` store behavior. A proposes extending the read-only shift information to include capacity/confirmed counts; C implemented read-only receipt/history retrieval using the existing history table. A, B and C should coordinate changes to shared routes, stylesheet and store interfaces. B owns complicated shared transaction or infrastructure fixes. Avoid a separate competing store or schema migration unless a verified need arises.

### Design pattern experiment

**Checked December 6.** Member B's local integration contains an isolated State comparison and the retained production conditional logic. See the [actual experiment, results and tradeoff](README.md#state-pattern-comparison). The following records the original plan.

**Problem:** Decide whether separating status-specific behavior helps the small terminal-state workflow.

- Approach A: retain the existing conditional checks in `transition` as the baseline.
- Approach B: try a small State-pattern alternative with explicit pending/terminal state handlers in an isolated test or experiment, without rewriting the production transaction or database.
- Compare both using independent expected results: pending with space confirms; pending at capacity refuses and stays pending; pending can decline at capacity; terminal states reject further decisions; unsupported actions reject. For the retained production implementation, also check transaction/history atomicity.
- Predicted result: both approaches enforce the same rules; the conditional approach may be simpler for only three states. This is a hypothesis, not a test result.
- Proposed owner: B, with A reviewing the comparison. Record code tried, actual results, benefit/cost and keep/refactor/remove decision in the shared record. Do not count the existing conditional logic alone as a completed pattern experiment.

## 3. Development ownership and team process

| Member | Proposed ownership and checks | Cross-review |
| --- | --- | --- |
| A — Anabhayan | Redesign the volunteer intake page and selectable shift cards; display database-backed availability; improve existing submission, validation and error feedback; check mobile and keyboard accessibility; expand intake route and browser tests; document design decisions and actual contributions. | B's coordinator dashboard, approval UX and pattern comparison. |
| B — Diego G. | Coordinator dashboard, approval/decline and capacity enforcement, atomic history writes, shared transaction fixes, the State pattern experiment and integration checks. Current evidence is linked from the README. | C's receipt, history retrieval and durability changes. |
| C — Jasdeep Nagra | Receipt/status detail, stored progression/history reads, missing-request handling, persistence and receipt accessibility/tests. The receipt and shared specification are implemented, with evidence in the README and C's contribution record. | A's intake and validation changes. |

The team shares one application, schema and project record. Contribution credit follows the actual commits and reported checks. B supplied the initial shared foundation and provisional intake/store, and C added the receipt/history implementation and specification. Anabhayan implemented the intake redesign and reported checks at `5b2d99b`; it is integrated with B's decisions and C's receipt/history. The earlier brief assigns C broader rules/history writes, while this proposal assigns C the reads and B the decision transaction. Team confirmation remains pending. Current implementation and review status lives in the [shared record](README.md#owners-and-cross-review).

All members contribute research/design reasoning, functional code, tests, review of another member's work, integration and documentation. Use one shared repository and individual feature branches from the common baseline. Compare proposed design alternatives before implementing, compare actual diffs/tests before merging, and select the integrated version together. No requirement to duplicate an entire working application three times.

Use GitHub issues for actual observations, with task, expected/observed behavior, owner response (act, investigate, defer or decline), linked fix/check and reviewer retest. Use pull requests for feature changes; do not overwrite teammates' changes. Record actual AI assistance, human inspection, decisions and limitations. Each person must be able to trace their own code and a teammate's change they reviewed.

## 4. Verification plan

| Layer | Planned checks and example synthetic data | Tools |
| --- | --- | --- |
| Unit / rule | Label boundaries (empty, spaces, 1, 40, 41 characters), normalized `Lark` versus ` lARK ` on the same shift, allowed/blocked transitions, capacity at 0/1/2 confirmed. | pytest, small isolated rule/pattern checks |
| Integration | Valid POST creates one pending request and initial history; invalid/duplicate/forged status or missing CSRF cannot create an improper record; queue and receipt match; terminal/full-shift actions fail without writes; concurrent confirmation and history rollback; restart preserves records. | Flask test client, pytest, temporary SQLite files |
| End-to-end | Select a shift, submit label, see receipt, find it in queue, confirm/decline, observe refusal at capacity and revisit receipt. Test desktop and phone widths; check no horizontal overflow and keyboard-only selection/submission. | Playwright Chromium, manual browser checks |
| Human usability | Give a real classmate an uncoached task, record completion without help, time and observed confusion. Compare before/after a meaningful fix. | Manual observation sheet / GitHub issue |

**Privacy and accessibility:** Only invented labels; no personal contact data or credentials in Git. Preserve CSRF checks, server-side validation and parameterized queries. Keep the demo bound to loopback. Check semantic labels, visible focus, error announcements, keyboard operation, readable contrast and responsive layout. Use current database values rather than hardcoded availability; pending requests do not reduce open places.

**Individual test ownership (proposed):** A covers intake, availability, valid/invalid/duplicate submissions and mobile/keyboard selection; B covers decisions, capacity, transaction invariants and the pattern comparison; C covers pending/confirmed/declined receipts, actual ordered history, nonexistent request IDs, matching queue/receipt state, restart persistence and mobile/keyboard receipt use. All members retain the existing regression suite and coordinate any shared test changes.

### Local checks and CI

The shared README provides [Windows and macOS/Linux setup](README.md#run-in-the-vs-code-terminal), [reproducible checks and actual results](README.md#reproduce-the-checks), and the [team demo](README.md#live-demo-trace). The workflow runs the entire project suite on pushes and pull requests.

Current integration evidence includes intake, coordinator and receipt checks, the State-pattern comparison, race/rollback behavior and restart persistence. Human reviews and real classmate observations have their own status in the shared record.

## 5. Reviews and handoff

Keep actual results in the existing README sections below, updating the shared links rather than writing duplicate reports.

| Checkpoint | Required evidence / next action |
| --- | --- |
| Review 1 — Plan (originally Nov 12, 2:30 p.m.) | This specification; team and simulated-customer decisions; owner/reviewer agreement; real plan review issue, response and retry. |
| [Review 2 — First Working Slice](README.md#review-2) | Stored request → pending queue → restart; positive/negative checks; actual pattern comparison; each member's contribution and real review. |
| [Review 3 — Integrated Build](README.md#review-3) | Full request/decision/receipt workflow; rejected action; persistence; integration checks; simulated customer change decision and separate peer observation. |
| [Review 4 — Improve and Hand Off](README.md#review-4) | Reproducible setup; selected revision; real classmate issue, meaningful fix and observed retry; actual tests; simulated acceptance and remaining limits. |

The kit's bounded change is a coordinator queue filter for one shift at a time. It would affect query/filter behavior, dashboard UI and filter tests, but should not alter records, capacity, permissions or within-shift order. The protected finishing week was Nov 30–Dec 4; the original plan required new scope to be frozen before it. If the change was not reached in time, proposed response: defer it to protect the existing workflow and finish-week requirements. Confirm this in actual customer mode and record the decision in [customer notes](customer-kit/CUSTOMER-NOTES.md#change-request-not-introduced). Do not claim it was requested, accepted or deferred by the customer until the conversation occurs.

For final simulated acceptance, show two confirmations for one shift, the refusal of a third, unchanged capacity after refusal and a restart preserving the records; explain the difference between a request and a confirmed place. Record acceptance only against actual evidence. A simulated customer cannot substitute for real peer feedback.

### Submission and demo

Reviews 2–4 are due Monday, December 7, 2026 at 2:30 p.m. Eastern. Each member submits the shared direct review-section link and a truthful personal contribution line. Review 1 uses the shared plan/project record link plus a personal line. Final presentations are December 7 or 10 in the assigned slot; the final portfolio article URL is due December 10 at 3:50 p.m. Eastern per the supplied Canvas instructions.

Each member's article links the actual app/run instructions, code, individual contribution, test evidence, issue/fix/retest and a design decision. During the demo, trace one stored request from intake through coordinator decision and receipt, show failure behavior and persistence, and explain personal work and a teammate's reviewed change. Slides are optional.

## 6. Current decisions and next steps

| Item | Status |
| --- | --- |
| Scenario, initial local Flask/SQLite app and three synthetic shifts | Selected in planning / implemented in B's baseline |
| Shared scope and stories, technical interface, owners and reviewers | Proposed; team and customer confirmation pending |
| Intake and receipt design improvements | A's intake, B's coordinator and C's receipt integrated; 73 local tests passed |
| Actual State-pattern comparison | Implemented and checked locally; [results](README.md#state-pattern-comparison) |
| Simulated discovery, change decision and final acceptance | Pending unless recorded with evidence in customer notes |
| Real plan/application feedback, issues, fixes and retests | Pending |
| Final integrated revision, CI and individual contribution evidence | A+B+C integrated and checked locally; finishing CI, team agreement and remaining personal walkthroughs tracked in README |

**Changed:** Consolidated the shared planning document into a reviewable specification; aligned the proposal with the customer kit and existing repository instead of replacing the working baseline. December 6 revision proposes Jasdeep as Member C, assigns the receipt and history interface to C, and assigns the pattern experiment and complicated shared transaction fixes to B.

**Checked:** Compared the written plan against the scenario requirements, current routes, store interfaces, existing README and configured CI. No new application tests or peer sessions were performed as part of this documentation draft.

**Next:** Confirm the team contract and owners, review the checked integrated revision, and record the human review and simulated-customer evidence in the shared README and customer notes.

## 7. Member C receipt enhancements — December 8, 2026

**Proposed by Jasdeep Nagra (Member C).** [Issue #12](https://github.com/dlg309/Group-Customer-Studio/issues/12) covers the receipt, status tracking, and volunteer handoff. This plan builds on the shared specification and receipt from [PR #1](https://github.com/dlg309/Group-Customer-Studio/pull/1) and [PR #2](https://github.com/dlg309/Group-Customer-Studio/pull/2). The review baseline is `c8c86fa`, which matched GitHub `main` and the starting point of `jasdeep/receipt-enhancements`.

### 7.1 Browser demo receipt progression

**Observed.** The receipt in `docs/app.mjs` displays the request ID, fictional volunteer label, shift, current status explanation, and timestamped history. It has no progression section like the Flask receipt. The static demo reads and saves its simulation in `sessionStorage`. A customer can submit, switch to Admin to record a decision, and switch back to open the same receipt. `docs/demo.mjs` only allows decisions from Pending review, with confirmation subject to capacity.

**Design.** A badge and history take less space, but leave the next step implicit. A progress bar would suggest a measurable amount of work or a fixed outcome. Adapt the Flask receipt's two-stage list for the existing browser receipt. Show Pending review as current with Decision next. Once decided, show Pending review as complete and only the recorded outcome as current. Keep the history separate so the list explains the workflow and the history records what happened.

**Acceptance.** A labeled Status progression section has exactly one `aria-current="step"` and a visible Current label. Pending explains that a coordinator decision is awaited and no place is reserved. Confirmed explains that a place is reserved. Declined explains that the demo decision is closed and no place is reserved. Confirmed and Declined are alternative outcomes. The list fits at 320 px and desktop widths, including a 40-character label and timestamp, with readable contrast and no horizontal overflow. Opening the receipt by keyboard moves focus to the receipt heading. **Back to requests** returns focus to the corresponding **View status** button. After reloading and entering the customer view again, the volunteer can reopen the saved request from **Your requests**. Details, recorded timestamps, role switching, reset, and 30-minute inactivity expiry still work. All state stays in the existing browser session. The demo keeps its existing decision rules.

**Expected files.** `docs/app.mjs` and `docs/style.css` for receipt markup and scoped styling. `docs/demo.mjs` supplies the existing labels, data, and rules. Use the existing Node suite and plan browser coverage in `tests/test_browser.py` or a dedicated static-demo Playwright module if needed to keep the two setups independent.

### 7.2 Flask receipt after a coordinator reopens a request

**Observed.** [PR #11](https://github.com/dlg309/Group-Customer-Studio/pull/11) allows both Confirmed and Declined requests to return to Pending review. Only Confirmed counts toward capacity, so reopening a confirmation frees a place and reopening a decline leaves the count unchanged. `receipt_with_history()` already returns the request and every event for that ID in a single SQLite read snapshot, ordered by event ID. The template can already display a transition back to Pending review. The mismatch is in the status copy and progression. A reopened request looks newly submitted, a current decision is called final, and “No place was reserved” can misstate a decline after a previous confirmation.

**Contract differences.** The current state table in §2 allows reopening, while the original receipt prose in §1 and the older terminal-action wording in §4 predate that workflow. The state table also describes ordinary confirmation only. The Flask coordinator supports a separate explicit overbooking confirmation, as covered by `test_overbooking_requires_explicit_second_step`. §2 calls for an expected status on coordinator forms. The current route passes it through when supplied and the store checks for a stale state in that case. The receipt will consume the saved outcome under the existing rules. Coordinator forms, transaction behavior, and capacity policy stay with Member B.

**Design.** Updating the badge copy alone would leave reopened pending indistinguishable from first-time pending. Turning every event into a progression step would duplicate history and get longer with each cycle. Keep a short current-stage list and the full timeline. Use the latest recorded transition into pending from Confirmed or Declined to identify a currently reopened request. Explain that it is awaiting another decision and currently has no reserved place. A current confirmation means a place is reserved. A current decline means no place is currently reserved. Use “Decision recorded” for a current outcome. In history, label stored transitions back to pending as reopening and retain the previous and new status. If a record has no history, show the stored current status and the existing empty-history message.

**Acceptance.** The same receipt URL shows the correct request and exactly one current stage through initial pending, confirmation or decline, reopening from either outcome, and a subsequent confirmation or decline. Repeated cycles remain legible. Each event appears once in saved order with its own saved UTC timestamp, including after restart. Only an actual stored reopening event supports reopened wording. A new request submitted after a decline has its own ID and begins at **Pending review** with a submission event. Other requests' events stay out of the receipt. The existing helpful 404, responsive layout, and keyboard return to intake still work.

**Expected files.** `harbor_helpers/templates/receipt.html`, with `harbor_helpers/volunteer.py` only if a small presentation value is needed and receipt-scoped `harbor_helpers/static/coordinator.css` only if needed for wrapping. Reuse `harbor_helpers/store.py` for its existing read snapshot. Extend coverage later in `tests/test_receipt.py` and `tests/test_browser.py`.

### 7.3 Flask intake success link

**Observed.** A successful `POST /shifts/` saves the ID, flashes a plain-text success notice, and sends a 303 back to intake. The receipt route still works, but the notice has no link and the existing Playwright path reconstructs the URL from the stored ID. The shift cards, form, and field-specific errors are part of Member A's intake design.

**Design.** A direct redirect to the receipt is easy to find but changes the intake flow. A persistent list of receipts on intake would add new state and interface work. Keep the 303 to `/shifts/` and add a native **View request status** link to the existing success notice. Carry the saved request ID in the success-only flash payload and generate the href with `url_for('volunteer.receipt', request_id=...)`. Render the link with Jinja's normal escaping. Preserve the plain-text coordinator notices and the existing dismissal behavior.

**Acceptance.** The redirected intake page announces the saved request and presents one keyboard-focusable link with a visible focus style. Enter opens the correct `/shifts/requests/<id>` and shows that submission's details and Pending review when no decision has been made. Two successful submissions link to their respective IDs. The link works without JavaScript. The notice retains its one-time flash behavior after a reload. Blank or overlong labels, invalid shifts or CSRF, and active duplicates keep their existing errors and create neither a success link nor additional request or history records. Existing intake layout, selection, and validation are preserved.

**Expected files.** `harbor_helpers/volunteer.py` and the notice renderer in `harbor_helpers/templates/base.html`. Preserve the form in `harbor_helpers/templates/shifts.html`. Use the existing notice and focus styles where possible. Extend coverage later in `tests/test_intake.py` and `tests/test_browser.py`.

### Implementation order for the next stage

1. Add and verify the status progression in the browser demo, including keyboard focus and the existing decision rules.
2. Update the Flask receipt using its existing history snapshot. Verify the reopened and subsequent decision states before changing the intake handoff.
3. Add the Flask success link. Run the full regression checks and record the results under Issue #12. Ask Member A to review the intake handoff and Member B to review the receipt wording and demo overlap before integration.

### Regression testing after implementation

| Area | Planned checks |
| --- | --- |
| Browser demo | Run `node --test tests/demo.test.mjs`. In a served static demo, submit fictional requests, exercise both admin decisions and full-shift refusal, switch roles, and view each receipt again. Check current-step markup, displayed timestamps, keyboard focus on entry and return, no horizontal overflow at 320 px and 1280 px, reload, isolated sessions, reset, and expiry. Smoke-check the Pages deployment when available. |
| Flask receipt and durability | With a temporary SQLite database, check Confirmed → Pending review → Declined and Declined → Pending review → Confirmed. Include a repeated reopening, rejection of a stale or duplicate action, capacity counts, event order and exact timestamps, empty history and helpful 404s. Restart with the same database and compare the receipt and coordinator queue. Existing `test_receipt.py` reopens the database to check durability. `test_workflows.py` covers coordinator reopening of requests, capacity, duplicate and stale actions, and overbooking. Add receipt assertions for the reopened state and subsequent outcomes. |
| Flask intake and shared checks | Follow the actual success link in Playwright on phone and desktop widths, using Tab and Enter and checking visible focus. Verify the 303 destination, success link target, one-time notice, invalid/duplicate submissions, and unchanged coordinator notices. Run the full pytest suite with Chromium, Ruff lint and format, and the repository's Flask stylesheet Prettier check. |

### Teammate changes and integration overlap

- [PR #8](https://github.com/dlg309/Group-Customer-Studio/pull/8) added the separate browser demo and its rule tests. [PR #9](https://github.com/dlg309/Group-Customer-Studio/pull/9) added shift schedules, overlap warnings, demand sorting, and coordinator analytics. Those features use the same demo modules as the receipt and should be included in the regression walkthrough.
- Diego's open [PR #10](https://github.com/dlg309/Group-Customer-Studio/pull/10) lists `docs/app.mjs`, `docs/demo.mjs`, and `docs/style.css`. All three resulting file versions in its current diff match `main` at `c8c86fa`, and it has the same head commit as merged PR #9. The planned receipt changes would touch two of those files. Recheck PR #10 before final integration and preserve any new scheduling or analytics changes if its head moves.
- Anabhayan's open [PR #5](https://github.com/dlg309/Group-Customer-Studio/pull/5) and [PR #7](https://github.com/dlg309/Group-Customer-Studio/pull/7) both edit `SPEC.md` and `README.md`. PR #7 is based on PR #5's branch and carries forward the evidence from superseded [PR #6](https://github.com/dlg309/Group-Customer-Studio/pull/6). Preserve their earlier review record and this dated addendum if the documents are combined. PR #5 describes a receipt redirect in S1. Reconcile that wording with the current intake redirect and proposed explicit receipt link before final integration.
- **Baseline checks.** In the [live GitHub Pages demo](https://dlg309.github.io/Group-Customer-Studio/), a fictional Supply sorting request showed Pending review and one timestamped event. Switching to Admin, confirming it, and returning to Customer showed Confirmed and both events on the same receipt. Neither receipt view had a progression section. On the local baseline, 70 non-browser pytest cases and four Node rule tests passed. The local Playwright suite stopped at Chromium launch because of a macOS permission error. These are baseline observations and checks. Human feedback, team approval, and verification of the proposed changes are pending.

## 8. Member C volunteer dashboard and receipts — December 9, 2026

**Proposed by Jasdeep Nagra on `jasdeep/volunteer-dashboard` from `9280076`.** The baseline includes the weekly scheduling and simulated accounts from [PR #13](https://github.com/dlg309/Group-Customer-Studio/pull/13), planning and shift negotiation from [PR #14](https://github.com/dlg309/Group-Customer-Studio/pull/14), and receipt tracking and the Flask intake handoff from [PR #15](https://github.com/dlg309/Group-Customer-Studio/pull/15). Section 7 records the earlier work in its original context.

Jasdeep approved Section 8 and the Member C contribution plan before implementation. [Issue #16](https://github.com/dlg309/Group-Customer-Studio/issues/16) tracks the approved work. The current implementation scope covers Stages 1 and 2.

### Current scope and data

| Surface | Existing source and scope |
| --- | --- |
| Public browser demo | The current simulated account is stored in `sessionStorage`. Accounts, requests and history persist in `localStorage` in that browser profile. My Requests and receipt lookup use `ownRequests()`. Shift dates come from the saved demo's start date and slot offsets, with slot times and locations from `docs/demo.mjs`. Coordinator decisions on completed requests stay final in this demo. |
| Flask | The planner scopes requests to its browser session, while ordinary intake uses fictional labels and links to individual receipts. Improve those receipts using the existing SQLite read snapshot and the fixed schedule in `SHIFT_DETAILS`. Preserve the planner, direct receipt routes and the intake redirect. Confirmed or declined requests may be reopened through the existing coordinator workflow. |

Reuse the theme, data, routes and controls. Keep this work at the presentation layer apart from a read-only receipt lookup for existing proposal data if needed. Keep the current storage formats, database schema, timestamps, validation, capacity and decision rules. Use the existing dependencies and local/browser capabilities.

### Stage 1 — Public My Requests dashboard

**Design.** A table makes fields easy to compare on desktop but gives the existing proposal and editing controls little room on phones. Keep responsive cards, with activity, status, request ID and schedule easy to scan. Keep receipt access visible and group secondary actions and history within each card.

**Acceptance.** Show Total, Pending review, Confirmed, Declined and Withdrawn counts for the signed-in volunteer's full request list. Each request counts in one status, with Withdrawn taking precedence over its stored declined status. Add a labeled status selector and a labeled search that accepts IDs such as `5`, `#5` and `Request #5`, or a case-insensitive activity name or fragment. ID searches match the whole ID. Search and status filters work together and leave totals intact. Keep the current request ordering and distinguish a new account with no requests from a search with no matches. Offer **Request a shift** in the first case and **Clear filters** in the second. Keep filters while viewing a receipt and returning, and clear them when changing accounts. Preserve keyboard focus while filtering, and restore focus to the receipt button on return when visible, with the dashboard heading as a fallback.

### Stage 2 — Public and Flask receipts

**Design.** A single progression with a step for every event grows with each change. Keep the two-step current progression and use a separate compact timeline with event descriptions and timestamps. Place the status and schedule together, let history use the available width, and stack sections on narrow screens.

**Acceptance.** Show request ID, volunteer label, activity, Eastern date and time, and location from the current surface's own schedule. Show available fields when metadata is incomplete and give a clear fallback for missing details. Keep exactly one visible and programmatic current step. Explain that a current active confirmation reserves a place and that pending, declined, withdrawn and reopened-pending requests have no current reservation. Identify any active alternate shift as a proposal awaiting a response, and keep its date/time distinct from the selected shift. Preserve historical proposal actions and replacement links from saved data. A replacement has its own status and starts pending under the existing rules. Label reopening only for recorded Flask transitions, and preserve the event order and exact timestamps from each history source. Keep the existing Flask success link, missing-receipt response and keyboard navigation.

### Stage 3 — Optional print and calendar export

Each stretch goal can be deferred independently. Neither is a condition for completing or merging the dashboard and receipt changes.

- **Print or save as PDF.** Use the browser print dialog and receipt-scoped print styles. Include the request, schedule, current status and visible history. Hide site navigation and interactive controls on paper. Check print preview for a receipt that spans more than one page.
- **Calendar download.** Offer a single downloadable `.ics` event only for an active confirmed request with a valid date, start and end time on a supported surface. Interpret schedule times in `America/New_York` and export equivalent UTC start and end values so the event imports correctly in other time zones and across daylight saving time. Use a stable event ID and include the activity and existing location where available. Omit the download for pending, declined, withdrawn, reopened-pending or invalid schedules. Verify imported start/end times using winter and summer examples before shipping.

### Regression and merge checkpoints

- **Dashboard.** Cover mixed statuses, two accounts, combined filters, ID and activity searches, and both empty states. Verify saved requests after reload, existing edit/withdraw and proposal accept/decline flows, and links to replacements. Check keyboard focus and overflow at 320 px and desktop widths.
- **Receipts.** Cover pending, confirmed, declined, withdrawn, proposals and replacements in the supported flows. In Flask, exercise reopen and subsequent decisions, restart with a temporary SQLite database, verify old or incomplete schedule data, and keep intake success and 404 checks. Check timeline order, timestamps, focus, wrapping and reservation copy.
- Review and verify Stage 1 and Stage 2 as separate changes, each ready to merge on its own. Prioritize those two stages for the December 10 presentation. Run the relevant Playwright checks, both existing suites (`python -m pytest -q` and `node --test tests/demo.test.mjs`), Ruff, applicable Prettier and `git diff --check` before proposing a merge. If time is short, stop at the last verified stage.

## 9. My Schedule summaries and calendar export

Jasdeep approved this specification and the contribution plan before implementation. Schedule summaries and calendar export will be verified as separate stages. Downloaded calendar events are snapshots. Later changes to a request do not update an imported event.

[PR #17](https://github.com/dlg309/Group-Customer-Studio/pull/17) added the public demo's My Schedule view. It uses `ownRequests()`, maps saved requests to the existing shift definitions and dates, and shows pending and confirmed entries on the weekly calendar. Keep that calendar, its week and day navigation, and the existing planning and decision flows. The public demo can read dates, times and locations from the corresponding shift definition. Flask receipts continue to use the visible SQLite receipt data and `SHIFT_DETAILS`. Flask's session-based volunteer planner is a separate surface.

### Schedule summaries

- Show **Confirmed shifts**, **Pending shifts**, and **Confirmed scheduled volunteer hours** above the public weekly calendar. Calculate counts from the signed-in volunteer's active requests across their schedule, independent of the week shown. Exclude withdrawn and declined requests. Add the elapsed time of confirmed shifts with valid schedule times. When a confirmed shift lacks usable timing, explain that its hours are unavailable. These are scheduled hours. Keep past scheduled hours distinct from any claim of completed service.
- Show **Next confirmed shift** with the activity, Eastern date, time and available location. Choose the earliest valid confirmed shift whose start is at or after the current time, with request ID as the tie-breaker. Show a clear empty message if none qualifies. Pending, declined and withdrawn entries never qualify.

### Calendar downloads

- Provide a one-event `.ics` download on eligible public and Flask receipts. Use the confirmed, active request shown on the receipt and its existing schedule. Keep public account ownership and the existing Flask receipt access model. Add no lookup that enumerates other volunteers' records.
- Provide one `.ics` file from public My Schedule with one event per upcoming, active, confirmed request owned by the signed-in volunteer, independent of the week shown. Upcoming starts at or after the export time. Exclude pending, declined, withdrawn and reopened-pending requests, and skip entries with missing or invalid start/end times. If none qualify, explain the empty state and omit the download.
- Use the saved scheduled date, start and end in `America/New_York`. Validate local times before converting to UTC, including DST transition days. Skip ambiguous or nonexistent local times when the saved data cannot resolve them. The individual and bulk exports use the same stable event UID for the same request within each application. Include activity and location where available, escape calendar text, and omit volunteer labels and account identifiers from event text. Use existing platform capabilities with no external services, dependencies or schema changes.

### Acceptance and regression checks

- Test an account with a mix of confirmed, pending, declined and withdrawn requests. Confirm counters, scheduled duration and next shift selection for unordered requests, identical start times, missing location or timing, past shifts, and an empty account. Confirm another account's shifts stay out of counts, next shift, and downloads. Check keyboard use and narrow layouts.
- Check single and bulk file contents, stable UIDs, one event per eligible request, and the lack of personal labels in the event. Cover winter and summer Eastern offsets, DST gaps and repeated times, and a viewer in another time zone. Import a sample into a calendar and verify the displayed start and end. Exercise a withdrawn original and its pending replacement, plus a reopened Flask request.
- Verify My Schedule still shows pending and confirmed entries, preserves week/day navigation and inspection, and updates after coordinator decisions. Retest proposals, batch requests, availability, counts, receipt printing, and browser account switching.
