# Harbor Helpers — Shared Project Specification

**Course:** NJIT FA26-IS218003 · Group Customer Studio  
**Customer:** Luis Rivera, fictional volunteer coordinator  
**Repository:** [Group-Customer-Studio](https://github.com/dlg309/Group-Customer-Studio)  
**Status:** Review 1 planning consolidation — revised ownership proposed for team review (December 6, 2026)  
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

Use exactly three fixed synthetic shifts, each with two places. Existing fixture labels are Pantry packing, Garden crew and Supply sorting. No shift creation, calendars, notifications, email, real contact information, live opportunities, payments, cancellation, external integrations or complex accounts. A separate marketing homepage, separate history screens and advanced analytics are not required. A compact history section on the existing receipt is proposed. A publicly accessible application would require coordinator-only server-side permissions and a private queue; those features are outside the proposed local-demo scope. The public GitHub repository does not make the local Flask service public.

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

**Jasdeep (Member C) proposed direction:** Improve the existing receipt using the same branding and route, with a clear status summary, submitted/pending stage and one alternative terminal outcome (Confirmed or Declined), and actual history timestamps. Do not imply that a coordinator has actively begun reviewing a pending request, invent history, or present Confirmed and Declined as consecutive steps. Use accessible text and responsive layout; preserve the stored state and existing database. Compare against the baseline with actual checks and feedback. Final layout selection remains pending team review.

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

| Current status | Confirm | Decline |
| --- | --- | --- |
| Pending review | Allowed only if a place remains | Allowed even when full |
| Confirmed | Rejected | Rejected |
| Declined | Rejected | Rejected |

Use parameterized SQL, foreign keys and an atomic transaction for status and history updates. The existing adapter uses `BEGIN IMMEDIATE` to serialize writers before checking capacity. Rejected operations must leave stored records unchanged. Use the same database for receipt and queue reads.

Preserve `GET/POST /shifts/` (`volunteer_label`, `shift_id`, `csrf`), `GET /shifts/requests/<id>`, `GET /coordinator/` and the coordinator transition POST route. Preserve `submit`, `receipt`, `shifts`, `dashboard` and `transition` store behavior. A proposes extending the read-only shift information to include capacity/confirmed counts; C proposes read-only retrieval of receipt history using the existing history table. A, B and C should coordinate changes to shared routes, stylesheet and store interfaces. B owns complicated shared transaction or infrastructure fixes. Avoid a separate competing store or schema migration unless a verified need arises.

### Design pattern experiment

**Checked December 6.** Member B's local integration contains an isolated State comparison and the retained production conditional logic. See the [actual experiment, results and tradeoff](README.md#state-pattern-comparison). The following records the original plan.

**Problem:** Decide whether separating status-specific behavior helps the small terminal-state workflow.

- Approach A: retain the existing conditional checks in `transition` as the baseline.
- Approach B: try a small State-pattern alternative with explicit pending/terminal state handlers in an isolated test or experiment, without rewriting the production transaction or database.
- Compare both using independent expected results: pending with space confirms; pending at capacity refuses and stays pending; pending can decline at capacity; terminal states reject further decisions; unsupported actions reject. For the retained production implementation, also check transaction/history atomicity.
- Predicted result: both approaches enforce the same rules; the conditional approach may be simpler for only three states. This is a hypothesis, not a test result.
- Proposed owner: B, with A reviewing the comparison. Record code tried, actual results, benefit/cost and keep/refactor/remove decision in the shared record. Do not count the existing conditional logic alone as a completed pattern experiment.

## 3. Development ownership and team process

| Member | Proposed remaining implementation and checks | Cross-review |
| --- | --- | --- |
| A — teammate (name to confirm) | Redesign the volunteer intake page and selectable shift cards; display database-backed availability; improve existing submission, validation and error feedback; check mobile and keyboard accessibility; expand intake route and browser tests; document design decisions and actual contributions. | B's coordinator dashboard, approval UX and pattern comparison. |
| B — Diego G. | Refine the existing coordinator dashboard; maintain approval, decline and capacity enforcement; own complicated shared database/transaction fixes if needed; complete the State pattern experiment; run coordinator checks and support integration. Preserve and identify the initial baseline work already completed. | C's receipt, history retrieval and durability changes. |
| C — Jasdeep Nagra | Redesign the existing receipt/status detail page; display actual stored status progression and history; improve read-only retrieval and missing-request error handling; verify persistence; check mobile and keyboard accessibility; expand receipt route, database and browser tests; document design decisions and actual contributions. Jasdeep also contributed the shared specification. | A's intake and validation changes. |

This is a proposed division based on the original document and the existing baseline. B already built the shared foundation and provisional intake/store for integration; those commits must not be credited to A or C as newly authored work. The revised proposal assigns C both the receipt UI and read-only receipt/history retrieval. A owns intake and its read-only availability data; B owns shared decision transactions and complicated infrastructure fixes. A and C each have a user-facing workflow, backend reads or validation, accessibility and tests. B has lighter remaining implementation because of the existing baseline. Rebalance if needed; identical time or AI-credit consumption is not guaranteed. The revised assignment still requires team agreement.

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

Windows setup is in the [README](README.md). Equivalent macOS setup from the repository root (use Python 3.11 where installed):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m flask --app harbor_helpers init-demo
python -m flask --app harbor_helpers run --host 127.0.0.1 --port 5182
```

Open `http://127.0.0.1:5182/shifts/` and `http://127.0.0.1:5182/coordinator/`. Run checks in another terminal with the same environment activated:

```bash
python -m pytest -q
ruff check .
ruff format --check .
npx --yes prettier@3.6.2 --check harbor_helpers/static/coordinator.css
```

Node/npm is needed for the Prettier command. If new CSS files are added, include them in the formatting check and CI by agreement. The [existing GitHub Actions workflow](.github/workflows/checks.yml) runs Python 3.11, installs Chromium, and runs these checks on pushes and pull requests. Investigate failing checks, fix the cause and rerun the relevant checks before merging. Manual keyboard, actual server restart, human review and simulated acceptance evidence remain separate from automated CI.

**Existing evidence:** Member B's README reports 22 passing local pytest cases, lint/format checks and manual browser/restart checks on the provisional baseline. The baseline [GitHub Actions run](https://github.com/dlg309/Group-Customer-Studio/actions/runs/47594156971) succeeded; the specification branch checks also succeeded before this revision. This revision does not report new application tests. Review 1 plan peer review is also still pending.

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
| Intake and receipt design improvements | C's receipt implemented and checked in local integration; A's improvements pending |
| Actual State-pattern comparison | Implemented and checked locally; [results](README.md#state-pattern-comparison) |
| Simulated discovery, change decision and final acceptance | Pending unless recorded with evidence in customer notes |
| Real plan/application feedback, issues, fixes and retests | Pending |
| Final integrated revision, CI and individual contribution evidence | B+C integration checked locally; publication, team sign-off and individual walkthroughs pending |

**Changed:** Consolidated the shared planning document into a reviewable specification; aligned the proposal with the customer kit and existing repository instead of replacing the working baseline. December 6 revision proposes Jasdeep as Member C, assigns the receipt and history interface to C, and assigns the pattern experiment and complicated shared transaction fixes to B.

**Checked:** Compared the written plan against the scenario requirements, current routes, store interfaces, existing README and configured CI. No new application tests or peer sessions were performed as part of this documentation draft.

**Next:** Confirm the team contract and owners, link this plan from the README/customer notes, record actual customer and plan-review decisions, then implement the individual slices and update the shared review evidence.
