"""Independent deterministic policy enforcement for registered action handlers."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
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


@dataclass(frozen=True, slots=True)
class HumanApproval:
    """One action-specific approval issued by trusted host-side interaction code.

    This receipt is bound to exactly one proposal and owner scope. The host must
    create it only after authenticating the human and obtaining explicit consent.
    """

    approval_id: str
    proposal_id: str
    owner_scope: str
    approved_by: str
    expires_at: str

    def __post_init__(self):
        for name in ("approval_id", "proposal_id", "owner_scope", "approved_by", "expires_at"):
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
        approval: HumanApproval | None = None,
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
        # A grant's approved_by field records who approved the capability;
        # it is not consent for every future action using that capability.
        # Confirmation is a separate, action-specific host-issued receipt.
        confirmation = (
            proposal.requires_confirmation
            or any(grant.require_confirmation for grant in active)
            or operation in self.ALWAYS_CONFIRM_OPERATIONS
        )
        expires_at = min(active, key=lambda item: datetime.fromisoformat(
            item.expires_at.replace("Z", "+00:00")
        )).expires_at
        if confirmation:
            if not isinstance(approval, HumanApproval):
                return PolicyDecision(
                    proposal.proposal_id, "require_confirmation", ("human-approval-required",),
                    "This action requires a separate host-issued approval bound to its proposal ID.",
                    expires_at,
                )
            approval_expiry = datetime.fromisoformat(
                approval.expires_at.replace("Z", "+00:00")
            ).astimezone(timezone.utc)
            if (
                approval.proposal_id != proposal.proposal_id
                or approval.owner_scope != owner_scope
                or approval_expiry <= current_time
            ):
                return PolicyDecision(
                    proposal.proposal_id, "require_confirmation", ("human-approval-invalid",),
                    "The approval is expired or is not bound to this exact proposal and owner scope.",
                    expires_at,
                )
        grant_ids = tuple(f"grant:{item.grant_id}" for item in active)
        if confirmation and approval is not None:
            grant_ids += (f"approval:{approval.approval_id}",)
        return PolicyDecision(
            proposal.proposal_id, "allow", grant_ids,
            "The exact host-issued capability and any required action-specific approval are valid.",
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
        self._approval_lock = Lock()
        self._used_approvals: set[str] = set()

    def execute(
        self,
        proposal: ActionProposal,
        *args: Any,
        approval: HumanApproval | None = None,
        **kwargs: Any,
    ) -> Any:
        if not isinstance(proposal, ActionProposal):
            raise TypeError("proposal must be an ActionProposal")
        if approval is not None and not isinstance(approval, HumanApproval):
            raise TypeError("approval must be a HumanApproval")
        handler = self._handlers.get(proposal.operation)
        if handler is None:
            decision = PolicyDecision(
                proposal.proposal_id, "deny", ("unregistered-handler",),
                "No host-registered handler exists for this operation.",
            )
        else:
            # Consume action-specific approvals atomically before dispatch so
            # concurrent calls cannot replay the same receipt.
            with self._approval_lock:
                if approval is not None and approval.approval_id in self._used_approvals:
                    decision = PolicyDecision(
                        proposal.proposal_id, "deny", ("approval-replay",),
                        "This action-specific approval has already been used.",
                    )
                else:
                    decision = self._policy.authorize(
                        proposal, owner_scope=self._owner_scope, approval=approval,
                    )
                    if (
                        decision.outcome == "allow"
                        and approval is not None
                        and any(rule == f"approval:{approval.approval_id}" for rule in decision.rule_ids)
                    ):
                        self._used_approvals.add(approval.approval_id)
        if self._audit is not None:
            self._audit(decision)
        if decision.outcome == "require_confirmation":
            raise ConfirmationRequired(decision.reason)
        if decision.outcome != "allow":
            raise PolicyEnforcementError(decision.reason)
        return handler(proposal, *args, **kwargs)
