# Member B walkthrough

Diego G. · Harbor Helpers · FA26-IS218003

Prepared with Codex assistance from the integrated source and executed checks. Use this to rehearse the actual code. Personal delivery and teammate agreement remain to be recorded in the shared README and customer notes.

## One approval transaction

Start at [the coordinator POST route](harbor_helpers/coordinator.py). The form supplies the request ID, target status and CSRF token. The server validates the filter and CSRF token, then calls the shared store's transition operation.

In [CoordinatorStore.transition](harbor_helpers/store.py), BEGIN IMMEDIATE acquires SQLite's writer reservation before reading the request or counting approved rows. Other decision writers wait. The operation validates the target, checks that the request exists and is pending, and counts approved requests for its shift. Pending requests consume zero places.

If a place remains, the operation updates the request and inserts a pending → approved history event on the same connection. The transaction context commits both writes together. Any exception rolls both back. A full shift returns a DecisionError with HTTP 409. The request remains pending and gains no decision event. Decline also writes status and history together and is allowed while the shift is full.

The route redirects with HTTP 303 and a success message after a commit. A refused action renders a visible error with its HTTP status. Confirmed and Declined are terminal in this workflow.

## The last-place race

Open [test_last_spot_race](tests/test_decisions.py). One request is approved before the race, leaving one of two places. Two worker threads wait on a barrier and then call transition for different pending requests.

Each call opens its own database connection. SQLite serializes the writers before either capacity check. The first transaction takes the last place and commits. The second reads the updated approved count and refuses confirmation. The assertions require one winner, one pending request, two total approvals and exactly one new decision event from the racing operations.

The same file forces history insertion to fail and checks that the status update rolls back. These cover both concurrency and a partial-write failure.

## Why retain conditional rules

Open [the pattern comparison](tests/test_pattern_comparison.py). Eleven explicit expected outcomes are applied to a conditional function, an isolated State implementation and the actual SQLite transition operation. That makes 33 comparison cases.

Both prototypes handle pending decisions, full capacity, unsupported targets and terminal states. The production cases also verify history. All expectations passed. The conditional production operation keeps this three-state workflow and its transaction readable in one place. The State prototype introduces a context, two state classes and dispatch without adding a needed behavior. The experiment stays in tests.

## Jasdeep's receipt and history

Open [receipt_with_history](harbor_helpers/store.py), then [the receipt route](harbor_helpers/volunteer.py) and [receipt template](harbor_helpers/templates/receipt.html).

Jasdeep added a read transaction that retrieves the request and only its history rows from one SQLite snapshot. History is ordered by event ID, preserving insertion order even when clock values differ. The receipt uses the same STATUS_LABELS mapping as the coordinator view.

The page displays Pending review until a decision commits, then shows Confirmed or Declined and the actual stored events. It handles unknown IDs, oversized IDs and absent history. The existing receipt method remains available to callers. Receipt tests check the three states, isolation between requests, reopening persistence and keyboard/mobile behavior.

## Rehearse the complete team flow

1. Follow the [shared setup](README.md#run-in-the-vs-code-terminal). Submit a new fictional volunteer using Anabhayan's intake. Save the generated receipt URL and read Pending review.
2. Find that request in the coordinator queue. Show unchanged available capacity before a decision. Confirm it and explain the transaction above.
3. Reopen Jasdeep's receipt. Show the same request ID, Confirmed and the added event.
4. Fill a shift, then attempt one more confirmation. Read the refusal and compare the unchanged pending receipt and capacity. Decline the pending request and show its final receipt.
5. Restart Flask using the same database. Compare the saved request IDs, statuses, capacity and history.
6. Explain one test assertion yourself and state which parts were AI-assisted. Record the date, revision and observed result of your own rehearsal.

## Evidence and remaining participation

The integrated suite passed 73 tests, including Chromium, intake, decisions, race, rollback, receipt and pattern cases. See the [shared verification record](README.md#reproduce-the-checks) for actual local/CI evidence.

The [classmate session record](README.md#real-classmate-usability) awaits an actual uncoached task and observed retest. The [customer notes](customer-kit/CUSTOMER-NOTES.md) hold the simulated change and acceptance conversation. These require the participants' actual responses.
