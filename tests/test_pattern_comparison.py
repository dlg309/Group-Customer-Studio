"""Isolated State experiment and production behavior on the same expected cases."""

from dataclasses import dataclass

import pytest

from harbor_helpers.store import DecisionError


@dataclass
class RequestContext:
    status: str = "pending"
    remaining: int = 2


class PendingState:
    def decide(self, context, target):
        if target not in ("approved", "rejected"):
            raise DecisionError("Unsupported decision")
        if target == "approved" and context.remaining == 0:
            raise DecisionError("Full")
        context.status = target
        context.remaining -= int(target == "approved")


class TerminalState:
    def decide(self, context, target):
        raise DecisionError("Final decision")


def state_decision(context, target):
    states = {
        "pending": PendingState(),
        "approved": TerminalState(),
        "rejected": TerminalState(),
    }
    states[context.status].decide(context, target)


def conditional_decision(context, target):
    if target not in ("approved", "rejected") or context.status != "pending":
        raise DecisionError("Invalid transition")
    if target == "approved" and context.remaining == 0:
        raise DecisionError("Full")
    context.status = target
    context.remaining -= int(target == "approved")


# Explicit expectations are shared by both experiments and the real SQLite operation.
CASES = [
    ("pending", 2, "approved", "approved", 1, False),
    ("pending", 1, "approved", "approved", 0, False),
    ("pending", 0, "approved", "pending", 0, True),
    ("pending", 0, "rejected", "rejected", 0, False),
    ("pending", 2, "rejected", "rejected", 2, False),
    ("pending", 2, "pending", "pending", 2, True),
    ("pending", 2, "unknown", "pending", 2, True),
    ("approved", 1, "approved", "approved", 1, True),
    ("approved", 1, "rejected", "approved", 1, True),
    ("rejected", 2, "approved", "rejected", 2, True),
    ("rejected", 2, "rejected", "rejected", 2, True),
]


@pytest.mark.parametrize("implementation", ["conditional", "state", "production"])
@pytest.mark.parametrize(
    "status,remaining,target,expected_status,expected_remaining,refused", CASES
)
def test_shared_decision_expectations(
    store,
    implementation,
    status,
    remaining,
    target,
    expected_status,
    expected_remaining,
    refused,
):
    context = RequestContext()
    assert context.status == "pending"
    context.status, context.remaining = status, remaining
    if implementation == "production":
        request_id = store.submit("Pattern volunteer", 3)
        if status != "pending":
            store.transition(request_id, status)
        existing = int(status == "approved")
        for i in range(2 - remaining - existing):
            store.transition(store.submit(f"Pattern filler {i}", 3), "approved")
        before = store.receipt_with_history(request_id)
        before_history = [tuple(row) for row in before[1]]

        def decide():
            store.transition(request_id, target)
    else:
        operation = {"conditional": conditional_decision, "state": state_decision}[
            implementation
        ]

        def decide():
            operation(context, target)

    if refused:
        with pytest.raises(DecisionError):
            decide()
    else:
        decide()
    if implementation == "production":
        record, history = store.receipt_with_history(request_id)
        shifts, _ = store.dashboard("all")
        context.status = record["status"]
        context.remaining = shifts[2]["maximum_capacity"] - shifts[2]["approved"]
        expected_history = before_history
        if not refused:
            assert history[-1]["from_status"] == status
            assert history[-1]["to_status"] == target
            expected_history = before_history + [tuple(history[-1])]
        assert [tuple(row) for row in history] == expected_history
    assert (context.status, context.remaining) == (expected_status, expected_remaining)
