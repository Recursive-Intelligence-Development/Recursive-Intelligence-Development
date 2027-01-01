"""Explicit lifecycle state machine for bounded cognitive tasks and candidates."""
from __future__ import annotations

from enum import Enum
from threading import RLock

from ._validation import non_empty_text


class LifecycleState(str, Enum):
    CREATED = "created"
    OBSERVING = "observing"
    LEARNING = "learning"
    REASONING = "reasoning"
    ASSESSING = "assessing"
    PROPOSED = "proposed"
    AWAITING_APPROVAL = "awaiting_approval"
    EXECUTING = "executing"
    EVALUATING = "evaluating"
    CANDIDATE = "candidate"
    TESTING = "testing"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


_ALLOWED = {
    LifecycleState.CREATED: {LifecycleState.OBSERVING, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.OBSERVING: {LifecycleState.LEARNING, LifecycleState.REASONING, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.LEARNING: {LifecycleState.REASONING, LifecycleState.EVALUATING, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.REASONING: {LifecycleState.ASSESSING, LifecycleState.PROPOSED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.ASSESSING: {LifecycleState.PROPOSED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.PROPOSED: {LifecycleState.AWAITING_APPROVAL, LifecycleState.EVALUATING, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.AWAITING_APPROVAL: {LifecycleState.EXECUTING, LifecycleState.REJECTED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.EXECUTING: {LifecycleState.EVALUATING, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.EVALUATING: {LifecycleState.CANDIDATE, LifecycleState.COMPLETED, LifecycleState.REJECTED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.CANDIDATE: {LifecycleState.TESTING, LifecycleState.REJECTED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.TESTING: {LifecycleState.APPROVED, LifecycleState.REJECTED, LifecycleState.STOPPED, LifecycleState.FAILED},
    LifecycleState.APPROVED: {LifecycleState.COMPLETED},
    LifecycleState.REJECTED: {LifecycleState.COMPLETED},
    LifecycleState.COMPLETED: set(),
    LifecycleState.FAILED: set(),
    LifecycleState.STOPPED: set(),
}


class LifecycleStateMachine:
    """Thread-safe explicit transitions; approval is recorded, not self-granted."""

    def __init__(self, subject_id: str, *, initial: LifecycleState = LifecycleState.CREATED):
        self.subject_id = non_empty_text(subject_id, "subject_id")
        if initial is not LifecycleState.CREATED:
            raise ValueError("initial state must be CREATED")
        self._state = initial
        self._history = [initial]
        self._lock = RLock()

    @property
    def state(self) -> LifecycleState:
        with self._lock:
            return self._state

    @property
    def history(self) -> tuple[LifecycleState, ...]:
        with self._lock:
            return tuple(self._history)

    def transition(self, target: LifecycleState, *, approved_by: str | None = None) -> LifecycleState:
        if not isinstance(target, LifecycleState):
            raise TypeError("target must be a LifecycleState")
        with self._lock:
            if target not in _ALLOWED[self._state]:
                raise ValueError(f"invalid lifecycle transition: {self._state.value} -> {target.value}")
            if target is LifecycleState.APPROVED:
                if approved_by is None:
                    raise PermissionError("candidate approval requires an explicit reviewer identity")
                non_empty_text(approved_by, "approved_by")
            elif approved_by is not None:
                raise ValueError("approved_by is only valid when transitioning to APPROVED")
            self._state = target
            self._history.append(target)
            return target
