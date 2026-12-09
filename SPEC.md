# Harbor Helpers — Shared Project Specification

**Course:** NJIT FA26-IS218003 · Group Customer Studio  
**Customer:** Luis Rivera, fictional volunteer coordinator  
**Repository:** [Group-Customer-Studio](https://github.com/dlg309/Group-Customer-Studio)  
**Status:** Review 1 plan documented retrospectively. Ownership is agreed. Simulated customer agreement, Review 1 sign-off on the State-pattern experiment, and real peer evidence are pending.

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

Use exactly three fixed synthetic shifts, each with two places. Existing fixture labels are Pantry packing, Garden crew and Supply sorting. Excluded scope includes shift creation, scheduling calendars, notifications, email, real contact information, live opportunities, payments, cancellation, external integrations, complex accounts, and advanced analytics. The receipt includes stored status history on its existing page. Public deployment would require server-side coordinator authorization and a private queue. The [weekly scheduling prototype](prototypes/harbor-week.html) is an isolated future proposal outside Review 1 scope. It has no Flask or SQLite integration.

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
| S1 — Request: intake user submits a known shift and valid fictional label. | Unique request ID, stored Pending review record and receipt redirect. No place reserved. | Blank, whitespace-only, 41-character, unknown-shift, invalid-CSRF and active normalized duplicate submissions create no request or history. Labels of 1 and 40 characters succeed. A declined request may be submitted again. | Anabhayan / Jasdeep | Shared shift IDs, schema, submission contract and receipt route |
| S2 — Review: coordinator finds requests and available capacity. | Correct request, shift, status and confirmed count. Reload and restart retain them. | Empty queue is understandable. Pending requests do not consume capacity. | Diego / Anabhayan | S1 and shared store reads |
| S3 — Decide: coordinator confirms or declines a pending request. | Confirmation succeeds with capacity. Decline succeeds even when full. Decision and history save together. | Third confirmation for a two-place shift fails. Repeated terminal action, invalid target and missing request are rejected. Concurrent attempts for one remaining place cannot both succeed. | Diego / Anabhayan | S1–S2 and transaction contract |
| S4 — Explain the result: user reads the receipt and coordinator sees the same state. | Pending, Confirmed and Declined agree with the stored record. History is ordered and status and capacity persist across restart. | Unknown receipt ID returns not found. Rejected actions leave state and history unchanged. | Jasdeep / Diego | S1–S3 and read-only request/history retrieval |

## 2. Technical design

### Stack and alternatives

| Approach | Tradeoffs |
| --- | --- |
| Flask + SQLite + HTML/Jinja + CSS (selected in existing baseline; team approval pending) | Lightweight local setup, familiar Python tooling, built-in SQLite support and an existing working implementation. Minimal JavaScript may be used for progressive enhancement but is not required. |
| Node.js + Express + SQLite | JavaScript across the stack is possible, but replacing the working Flask foundation adds development and integration effort without an identified customer need. |

Both can run locally without paid hosting. Keep the existing Flask approach to reduce rework. Use Python 3.11 as documented, Git/GitHub for collaboration, pytest for automated Python tests, Playwright for browser tests, Ruff for linting/static code checks and formatting, Prettier for CSS formatting, and GitHub Actions for CI. Do not treat linting as a complete security assessment.

**Costs and hosting.** The local demo uses free, open-source development tools and built-in SQLite. It requires no purchased server, API subscription, or database service. GitHub hosts source and runs CI under the repository’s existing account. No paid CI or hosting plan has been selected. Keep Flask on `127.0.0.1` with synthetic data. Public hosting would be a separate decision requiring authenticated coordinator-only routes, a private queue, HTTPS, managed secrets, and a durable database with a backup plan.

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

**SOLID application.** Single responsibility separates HTTP, presentation, and transactional storage. Dependency inversion is supported by injecting the store at the app boundary. Any replacement must preserve the same observable route and transaction behavior (substitutability). Keep consumers using the operations they need (interface segregation), and add read-only capabilities without changing existing callers where practical (open/closed). These are design constraints for changes, with no new abstraction or substitute store required for this scope.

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
- Diego owns the experiment and Anabhayan reviews it. Later integration includes the executed comparison and retains the simpler conditional implementation. Review 1 sign-off on the State-pattern experiment remains pending.

## 3. Development ownership and team process

| Member | Agreed ownership and checks | Cross-review |
| --- | --- | --- |
| A — Anabhayan Ahruran | Redesign the volunteer intake page and selectable shift cards; display database-backed availability; improve existing submission, validation and error feedback; check mobile and keyboard accessibility; expand intake route and browser tests; document design decisions and actual contributions. | B's coordinator dashboard, approval UX and pattern comparison. |
| B — Diego G. | Coordinator dashboard, approval/decline and capacity enforcement, atomic history writes, shared transaction fixes, the State pattern experiment and integration checks. Current evidence is linked from the README. | C's receipt, history retrieval and durability changes. |
| C — Jasdeep Nagra | Receipt/status detail, stored progression/history reads, missing-request handling, persistence and receipt accessibility/tests. The receipt and shared specification are implemented, with evidence in the README and C's contribution record. | A's intake and validation changes. |

The team shares one application, schema and project record. Contribution credit follows the actual commits and reported checks. B supplied the initial shared foundation and provisional intake/store, and C added the receipt/history implementation and specification. Anabhayan implemented the intake redesign and reported checks at `5b2d99b`; it is integrated with B's decisions and C's receipt/history. The earlier brief assigns C broader rules/history writes, while agreed ownership assigns Jasdeep the receipt and history reads and Diego the shared infrastructure and decision transaction. Approval for new shared interfaces remains pending. Current implementation and review status lives in the [shared record](README.md#owners-and-cross-review).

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

**Keyboard and mobile acceptance.** At 390 px and 1280 px, Tab to the radio group, choose a shift with arrow keys, enter a fictional label, and submit without a pointer. Focus must stay visible, errors must identify their controls, and the layout must have no horizontal overflow. Verify receipt navigation and coordinator actions by keyboard. Screen-reader confirmation of error announcements is pending.

**Proposed measurable usability goal.** An uncoached classmate can find an open shift, submit a fictional label, and say that the pending receipt reserves no place, all within 90 seconds without assistance. Measure from opening intake through the explanation. Record actual time, prompts and errors on the first attempt and the same measures when the reviewer retests. No result has been recorded.

**Test owners.** Anabhayan covers intake, availability and keyboard/mobile selection. Diego covers decisions, transaction invariants and the pattern comparison. Jasdeep covers receipt states, ordered history, missing IDs, restart persistence and receipt keyboard/mobile checks.

### Local checks and CI

The shared README provides [Windows and macOS/Linux setup](README.md#run-in-the-vs-code-terminal), [reproducible checks and actual results](README.md#reproduce-the-checks), and the [team demo](README.md#live-demo-trace). The workflow runs the entire project suite on pushes and pull requests.

Current integration evidence includes intake, coordinator and receipt checks, the State-pattern comparison, race/rollback behavior and restart persistence. Human reviews and real classmate observations have their own status in the shared record.

## 5. Reviews and handoff

Keep actual results in the existing README sections below, updating the shared links rather than writing duplicate reports.

### Real peer feedback and issue disposition

| Evidence | Status |
| --- | --- |
| Uncoached Review 1 peer walkthrough and observed issue | Pending. No qualifying issue found in the [repository issue tracker](https://github.com/dlg309/Group-Customer-Studio/issues). |
| Owner response and accepted change | Pending. Record the peer’s observation, owner’s decision and rationale, then link any accepted change’s PR or commit. |
| Reviewer retest | Pending. Ask the same reviewer to repeat the task and record elapsed time, assistance, and whether the expected result was reached. |

[Plan PR #1](https://github.com/dlg309/Group-Customer-Studio/pull/1), [receipt PR #2](https://github.com/dlg309/Group-Customer-Studio/pull/2), and [intake PR #3](https://github.com/dlg309/Group-Customer-Studio/pull/3) track repository changes. Anabhayan’s [dashboard cross-review](MEMBER-A-HANDOFF.md#coordinator-dashboard-cross-review) records technical findings. Neither merge history nor that technical review supplies the outstanding classmate observation or retest.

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
| Owners and reviewers | Agreed and listed above |
| Shared scope, stories and new interfaces | Proposed; simulated customer agreement and interface approval pending |
| Weekly scheduling calendar | Isolated future prototype; production integration outside original scope |
| Intake and receipt design improvements | A's intake, B's coordinator and C's receipt integrated; 73 local tests passed |
| State-pattern experiment | Review 1 sign-off pending; later integration comparison [implemented and checked](README.md#state-pattern-comparison) |
| Simulated discovery, change decision and final acceptance | Pending unless recorded with evidence in customer notes |
| Real plan/application feedback, issues, fixes and retests | Pending |
| Final integrated revision, CI and individual contribution evidence | A+B+C integrated and checked locally; finishing CI, team agreement and remaining personal walkthroughs tracked in README |

**Changed:** Consolidated the shared planning document into a reviewable specification; aligned the proposal with the customer kit and existing repository instead of replacing the working baseline. The agreed owners are Anabhayan for intake, Diego for the dashboard and shared infrastructure, and Jasdeep for receipt and history.

**Checked:** Compared the written plan against the scenario requirements, current routes, store interfaces, existing README and configured CI. No new application tests or peer sessions were performed as part of this documentation draft.

**Next:** Confirm the pending interfaces and simulated scope, review the checked integrated revision, and record the human review and simulated-customer evidence in the shared README and customer notes.
