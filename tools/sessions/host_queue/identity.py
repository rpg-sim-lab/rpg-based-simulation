"""Who is approving: the binding of the calling session, never SEAT (fail closed).

Identity here is the binding of the calling session (state.py bindings), not authentication: any process of that session can call
the CLI. The ext row stores both role and instance. `lifetime` arrives with the headless-implementer ticket; until the roster has
the field an absent value reads as long_lived (a known interim gap).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from tools.sessions import guard
from tools.sessions.resolve import instance_ids
from tools.sessions.roster import Role, Roster


class Refusal(Exception):  # noqa: N818 - the name is the shared vocabulary of the v5 shell tools and the tests
    """Refusal."""
    def __init__(self, rule: str, message: str) -> None:
        """Init."""
        super().__init__(f"{rule}: {message}")
        self.rule = rule


@dataclass(frozen=True)
class Approver:
    """Approver."""
    role: str
    instance: str
    function: str
    domain: str


def role_for_instance(roster: Roster, instance: str) -> Role | None:
    """Role for instance."""
    return next((r for r in roster.roles if instance in instance_ids(r.role, r.max_sessions)), None)


def lifetime_of(role: Role) -> str:
    """Lifetime of."""
    return str(getattr(role, "lifetime", "long_lived") or "long_lived")


def resolve_approver(env: Mapping[str, str], roster: Roster, state_root: Path) -> Approver:
    """Resolve approver."""
    session_id = env.get("CLAUDE_CODE_SESSION_ID", "")
    if not session_id:
        raise Refusal("approver", "CLAUDE_CODE_SESSION_ID is not set; no binding to read (SEAT is never used)")
    try:
        instance = guard.find_session_instance(state_root, session_id)
    except Exception as exc:  # noqa: BLE001 - any unreadable state refuses
        raise Refusal("approver", f"the session binding is unreadable ({type(exc).__name__})") from exc
    if not instance:
        raise Refusal("approver", f"no binding for session {session_id}")
    role = role_for_instance(roster, instance)
    if role is None:
        raise Refusal("approver", f"binding {instance} names a role that is not in the roster")
    if lifetime_of(role) == "per_ticket":
        raise Refusal("approver", f"{role.role} is a per_ticket role and cannot approve (an implementer never approves its own job)")
    return Approver(role=role.role, instance=instance, function=role.function, domain=role.domain)
