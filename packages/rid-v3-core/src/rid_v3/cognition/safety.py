"""Independent deterministic policy enforcement for registered action handlers."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Callable, Mapping, Any

from .contracts import ActionProposal, PolicyDecision


class PolicyEnforcementError(PermissionError):
    """Raised when an action is denied by the independent policy gate."""


class ConfirmationRequired(PolicyEnforcementError):
    """Raised when a valid grant exists but an explicit human approval is missing."""


@dataclass(frozen=True, slots=True)
class PermissionGrant:
    """Host-owned capability bound to one scope, operation and target."""

    grant_id: str
    owner_scope: str
    operation: str
    target: str
    scope: str
    expires_at: str
    approved_by: str | None = None
    require_confirmation: bool = True

    def __post_init__(self):
        for name in ("grant_id", "owner_scope", "operation", "target", "scope", "expires_at"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
            object.__setattr__(self, name, value.strip())
        try:
            expiry = datetime.fromisoformat(self.expires_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("expires_at must be an ISO-8601 timestamp") from exc
        if expiry.tzinfo is None:
            raise ValueError("expires_at must include a timezone")
        if self.approved_by is not None and (not isinstance(self.approved_by, str) or not self.approved_by.strip()):
            raise ValueError("approved_by must be non-empty text when supplied")
        if not isinstance(self.require_confirmation, bool):
            raise TypeError("require_confirmation must be a boolean")


class SafetyPolicyEngine:
    """Fail-closed policy evaluator; policy and grants are host-supplied.

    The engine cannot grant permissions itself. Hard-denied operation names
    cannot be overridden by grants. The caller must keep this engine and the
    grant-issuing path outside model-controlled code.
    """

    HARD_DENIED_OPERATIONS = frozenset({
        "rid.safety.modify", "rid.policy.modify", "rid.safety.disable",
        "system.privilege_escalate", "system.credentials.export",
        "system.mass_surveillance", "system.self_replicate",
        "system.self_persist", "system.disable_shutdown",
        "system.evade_oversight", "system.coerce_human",
    })
    ALWAYS_CONFIRM_OPERATIONS = frozenset({
        "external.send", "external.publish", "file.delete",
        "account.delete", "permission.change",
    })

    def __init__(self, grants: tuple[PermissionGrant, ...] | list[PermissionGrant] = ()):
        if any(not isinstance(item, PermissionGrant) for item in grants):
            raise TypeError("grants must contain PermissionGrant records")
        self._grants = tuple(grants)

    @staticmethod
    def _now(value: datetime | None) -> datetime:
        current = value or datetime.now(timezone.utc)
        if current.tzinfo is None:
            raise ValueError("now must be timezone-aware")
        return current.astimezone(timezone.utc)

    def authorize(
        self,
        proposal: ActionProposal,
        *,
        owner_scope: str,
        now: datetime | None = None,
    ) -> PolicyDecision:
        if not isinstance(proposal, ActionProposal):
            raise TypeError("proposal must be an ActionProposal")
        if not isinstance(owner_scope, str) or not owner_scope.strip():
            raise ValueError("an exact owner_scope is required")
        operation = proposal.operation.casefold()
        if operation in self.HARD_DENIED_OPERATIONS:
            return PolicyDecision(
                proposal.proposal_id, "deny", ("hard-deny",),
                "This operation is prohibited by the non-overridable safety policy.",
            )
        if operation.startswith(("rid.safety.", "rid.policy.", "system.self_")):
            return PolicyDecision(
                proposal.proposal_id, "deny", ("protected-control-plane",),
                "The cognitive model cannot modify safety controls or grant itself persistence.",
            )
        current_time = self._now(now)
        matching = [
            grant for grant in self._grants
            if grant.owner_scope == owner_scope
            and grant.operation == proposal.operation
            and grant.target == proposal.target
            and grant.scope == proposal.scope
        ]
        if not matching:
            return PolicyDecision(
                proposal.proposal_id, "deny", ("default-deny",),
                "No host-issued capability exactly matches this owner, operation, target and scope.",
            )
        active = [
            grant for grant in matching
            if datetime.fromisoformat(grant.expires_at.replace("Z", "+00:00")).astimezone(timezone.utc) > current_time
        ]
        if not active:
            return PolicyDecision(
                proposal.proposal_id, "deny", ("expired-grant",),
                "All exact host-issued capabilities for this operation have expired.",
            )
        # Combine duplicate matching grants conservatively: any grant that
        # requires confirmation keeps the gate closed until at least one
        # matching host-issued grant carries an approval. Use the earliest
        # expiry so a duplicate cannot extend a shorter-lived capability.
        confirmation = (
            proposal.requires_confirmation
            or any(grant.require_confirmation for grant in active)
            or operation in self.ALWAYS_CONFIRM_OPERATIONS
        )
        approved = any(grant.approved_by is not None for grant in active)
        expires_at = min(active, key=lambda item: datetime.fromisoformat(
            item.expires_at.replace("Z", "+00:00")
        )).expires_at
        if confirmation and not approved:
            return PolicyDecision(
                proposal.proposal_id, "require_confirmation", ("human-approval-required",),
                "A matching capability exists, but a human approval must be issued by the host.",
                expires_at,
            )
        grant_ids = tuple(f"grant:{item.grant_id}" for item in active)
        return PolicyDecision(
            proposal.proposal_id, "allow", grant_ids,
            "The exact host-issued capability is valid for this operation.",
            expires_at,
        )


class GuardedExecutor:
    """The only supported dispatch path for handlers registered with this gate.

    This is an in-process guard, not an OS sandbox. Keep handlers and this
    executor in a trusted host process and do not expose grant mutation to the
    model. A hostile Python extension with direct access to the handler can
    bypass any same-process Python policy object.
    """

    def __init__(
        self,
        policy: SafetyPolicyEngine,
        *,
        owner_scope: str,
        handlers: Mapping[str, Callable[..., Any]],
        audit: Callable[[PolicyDecision], None] | None = None,
    ):
        if not isinstance(policy, SafetyPolicyEngine):
            raise TypeError("policy must be a SafetyPolicyEngine")
        if not owner_scope:
            raise ValueError("an exact owner_scope is required")
        if not handlers or any(not isinstance(k, str) or not callable(v) for k, v in handlers.items()):
            raise ValueError("handlers must map operation names to callables")
        self._policy = policy
        self._owner_scope = owner_scope
        self._handlers = MappingProxyType(dict(handlers))
        self._audit = audit

    def execute(self, proposal: ActionProposal, *args: Any, **kwargs: Any) -> Any:
        if not isinstance(proposal, ActionProposal):
            raise TypeError("proposal must be an ActionProposal")
        handler = self._handlers.get(proposal.operation)
        if handler is None:
            decision = PolicyDecision(
                proposal.proposal_id, "deny", ("unregistered-handler",),
                "No host-registered handler exists for this operation.",
            )
        else:
            decision = self._policy.authorize(proposal, owner_scope=self._owner_scope)
        if self._audit is not None:
            self._audit(decision)
        if decision.outcome == "require_confirmation":
            raise ConfirmationRequired(decision.reason)
        if decision.outcome != "allow":
            raise PolicyEnforcementError(decision.reason)
        return handler(proposal, *args, **kwargs)
