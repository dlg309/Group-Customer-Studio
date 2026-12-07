# Our simulated customer agreement

This is fictional customer practice, not a real client interview. One file per
team. Replace Pending only after a real team decision or observed result.

- Shared repository and owners are recorded in the [project record](../README.md).
- Selected scenario from the team brief is [Harbor Helpers](scenarios/volunteer-coordination.md), with fictional coordinator Luis Rivera.
- Current stage is local integration of the shared intake, coordinator and receipt workflows. Team contract confirmation is pending.
- The [shared project record](../README.md) carries implementation and check evidence. Jasdeep's [specification](../SPEC.md) carries the proposed stories and team plan.
- The shared specification records the protected finishing week as November 30–December 4. On December 6 this period has begun. The change decision below is prepared for the actual simulated-customer conversation.

## Discovery and scope

- A coordinator needs to allocate limited volunteer places and distinguish requests from confirmed places.
- Planning comparison recorded. [Option A and Option B](../SPEC.md#customer-scope-alternatives) compare a staff-only queue with a separate volunteer form and receipt.
- Option B is implemented for the local synthetic demo. The separate volunteer flow makes request status visible but adds validation and interface work. Formal scope agreement with the simulated customer is pending.
- Four [planned stories and checks](../SPEC.md#user-stories-and-acceptance-criteria-proposed-for-agreement) are documented. Simulated customer agreement is pending.
- The supplied brief specifies pending decisions, approved-only capacity and synthetic local use. The scenario fixes three shifts of two places each. The route, column and label mapping below awaits team sign-off.
- Local demo scope excludes public hosting, live personal data, payments, external services and notifications. Public use requires server-side authorization and a private coordinator queue.
- Assumptions explicitly agreed, with who agreed: Pending.
- Open questions: Pending.
- See [owners and review status](../README.md#owners-and-cross-review).

<a id="coordinator-handoff-contract"></a>

## Shared workflow contract

- **Proposed** for all three teammates to confirm. Store `pending`, `approved`, `rejected`; display “Pending review”, “Confirmed”, “Declined”. Only pending → approved or pending → rejected is valid. A full shift can still decline a pending request.
- **Proposed** SQLite columns are `shifts(id, label, maximum_capacity)`, `volunteer_requests(id, volunteer_label, shift_id, status)` and `request_status_history(id, request_id, from_status, to_status, changed_at)`. IDs give creation order. Initial history has a null source. See the [demo schema](../harbor_helpers/demo_schema.sql).
- **Proposed** read interface is `dashboard(status)`, returning shift totals and matching queue rows in ID order. Decision interface is `transition(request_id, target_status)`; a refusal raises `DecisionError`. See the [adapter](../harbor_helpers/store.py).
- **Proposed** coordinator routes are `GET /coordinator/?status=all|pending|approved|rejected` (default pending) and `POST /coordinator/requests/<int:request_id>/transition`. The **Confirm** button sends `target_status=approved`, and **Decline** sends `target_status=rejected`. Both forms include `csrf` and preserve the active filter. The receipt, queue and filter tabs use the display labels above.
- **Implemented** local intake for the demo uses `GET/POST /shifts/` with `volunteer_label`, `shift_id` and `csrf`. It creates the request and initial pending history together. The receipt at `GET /shifts/requests/<int:request_id>` reads the current stored status. A and C still need to confirm the shared interface.
- **Implemented** in the shared decision operation, originally supplied by B. The transaction checks the current status and occupied places, writes the decision and appends its history. A failed decision rolls back. The full queue uses fictional labels.
- **Checked** against the local adapter. See [Review 3](../README.md#review-3) for reproducible evidence.
- **Implemented** C's `receipt_with_history(request_id)` returns a request row and its ordered history in one read transaction. B's existing `transition()` supplies atomic status/history writes. See the [cross-review](../README.md#member-b-cross-review-of-jasdeep).
- **Agreed ownership** assigns Anabhayan Ahruran volunteer intake, Diego G. the dashboard and shared infrastructure, and Jasdeep Nagra the receipt and request history. [Ownership and review assignments](../README.md#owners-and-cross-review).
- **Proposed** team contract awaits members A, B and C reviewing this proposal. The optional handoff interface remains proposed until its user, purpose and acceptance criteria are settled.

## Change request: Not introduced

- Shared workflow and check links are in [Reviews 2–3](../README.md#review-2--first-working-slice).
- Change introduced / team impact estimate: Pending.
- Implement / defer decision and reason: Pending.
- Customer's simulated scope agreement: Pending.
- Actual implementation / check evidence: Not yet evidenced.

### Prepared change decision

- **Proposed** defer the optional per-shift coordinator queue filter. The selected workflow already supports status filters, decisions, capacity checks and receipts. The finishing period prioritizes verification and handoff. The filter adds query/UI/test work to the fixed three-shift workflow.
- This proposal awaits the user's response and simulated customer review. No customer quote, team agreement or completed change conversation has been recorded.
- The separate scheduling prototype added by A is a design exploration. The tested Flask application still uses the three fixed synthetic shifts.

## Final acceptance: Pending

- Chosen team-approved revision: Pending. The integrated code combines main at `476fdf4` with the B integration branch. Reproducible setup and the finishing revision are linked from the shared README.
- **Checked** local intake, decision, receipt, refusal and restart behavior. The integrated A+B+C suite passed 73 cases. Two independent Flask processes produced identical database rows and receipt HTML after two confirmations, full-shift refusal and a decline. See [Review 4](../README.md#review-4).
- Simulated customer's acceptance / remaining gaps: Pending.
- Real peer evidence is tracked separately in the [project record](../README.md#real-classmate-usability).
- Each member's actual contribution and AI/starter help: Pending.

### Prepared acceptance evidence

The executed checks support the fictional expectations for pending submission, approved-only capacity, two-place limits, atomic decisions/history, refusal without added history and persisted receipt outcomes. Final simulated acceptance awaits the actual conversation. Personal walkthroughs, approval of new shared interfaces, and real classmate evidence remain open.

Keep proposed, agreed, implemented and checked distinct. A recorded agreement
is not a passing test. A passing test is not evidence of a real human review.
