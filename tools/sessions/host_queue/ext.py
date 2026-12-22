"""Sidecar records beside the v5 ledger. v5 never reads them.

`host_queue_ext.tsv`: one row per approved job (approver, class, path). `host_queue_standing.tsv`: one row per standing approval.
Each file starts with `#schema=1` and a column header. A missing file, an unparseable file or any other schema version reads
as "no rows" and is never written over (fail closed: no ext row means measure, which is kept and needs rpg-planner).
Writes happen under the ledger's own flock (ledger.locked); the caller holds it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tools.sessions.host_queue import ledger

SCHEMA = "#schema=1"
EXT_FILE = "host_queue_ext.tsv"
STANDING_FILE = "host_queue_standing.tsv"
AUDIT_FILE = "host_queue_audit.tsv"
CAPS_FILE = "host_queue_caps.tsv"
EXT_COLUMNS = ("id", "class", "approver_role", "approver_instance", "approval_path", "standing_id", "approved_sha", "ticket", "pruned_at", "pruned_bytes")
STANDING_COLUMNS = ("standing_id", "approver_role", "approver_instance", "wrapper_sha", "roots", "run_id", "phase", "granted_at", "expires_at", "revoked_at")

CAPS_COLUMNS = ("id", "minutes", "memory_mb", "lane", "set_by", "set_at")
AUDIT_COLUMNS = ("event", "at", "action", "job_id", "other_id", "actor_role", "actor_instance", "reason")


class SidecarUnusable(ledger.LedgerError):
    """The file exists but is not readable at this schema: it is neither read as data nor overwritten."""


def _clean(value: str) -> str:
    return (value.replace("\t", " ").replace("\n", " ")) or "-"


@dataclass(frozen=True)
class Table:
    """Table."""
    path: Path
    columns: tuple[str, ...]

    def _parse(self) -> list[dict[str, str]]:
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except (OSError, UnicodeDecodeError) as exc:
            raise SidecarUnusable(f"{self.path}: {exc}") from exc
        lines = text.split("\n")
        if len(lines) < 2 or lines[0] != SCHEMA or lines[1] != "#" + "\t".join(self.columns):
            raise SidecarUnusable(f"{self.path}: schema line or header is not the one this code writes")
        out = []
        for line in lines[2:]:
            if not line:
                continue
            fields = line.split("\t")
            if len(fields) != len(self.columns):
                raise SidecarUnusable(f"{self.path}: a row has {len(fields)} columns, expected {len(self.columns)}")
            out.append(dict(zip(self.columns, fields, strict=True)))
        return out

    def rows(self) -> list[dict[str, str]]:
        """Fail closed: an unusable file reads as no rows."""
        try:
            return self._parse()
        except SidecarUnusable:
            return []

    def get(self, key: str) -> dict[str, str] | None:
        """Get."""
        return next((r for r in self.rows() if r[self.columns[0]] == key), None)

    def upsert(self, row: dict[str, str]) -> None:
        """Caller holds the ledger lock. Raises SidecarUnusable instead of overwriting a file it cannot read."""
        current = self._parse()
        full = {c: _clean(row.get(c, "-")) for c in self.columns}
        key = self.columns[0]
        current = [r for r in current if r[key] != full[key]] + [full]
        self._write(current)

    def delete(self, key: str) -> None:
        """Delete."""
        current = self._parse()
        self._write([r for r in current if r[self.columns[0]] != key])

    def _write(self, rows: list[dict[str, str]]) -> None:
        body = [SCHEMA, "#" + "\t".join(self.columns)] + ["\t".join(r[c] for c in self.columns) for r in rows]
        ledger.atomic_write(self.path, ("\n".join(body) + "\n").encode("utf-8"))


def ext_table(root: Path) -> Table:
    """Ext table."""
    return Table(root / EXT_FILE, EXT_COLUMNS)


def standing_table(root: Path) -> Table:
    """Standing table."""
    return Table(root / STANDING_FILE, STANDING_COLUMNS)


def audit_table(root: Path) -> Table:
    """The audit record of manual exceptions (withdraw, priority move). One row per event, never rewritten."""
    return Table(root / AUDIT_FILE, AUDIT_COLUMNS)


def caps_table(root: Path) -> Table:
    """One row per approved job (v6): its time and memory cap and its lane. host_runner.sh reads the same file with awk, so the
    schema line and the header must stay byte-identical to HQ_CAPS_SCHEMA and HQ_CAPS_HEADER in v6/host_queue_common.sh."""
    return Table(root / CAPS_FILE, CAPS_COLUMNS)


def append_audit(root: Path, at: str, action: str, job_id: str, other_id: str, actor_role: str, actor_instance: str, reason: str) -> None:  # noqa: PLR0913 - the audit row's columns
    """Append one audit row. Caller holds the ledger lock."""
    table = audit_table(root)
    table.upsert({"event": f"{at}-{len(table.rows()) + 1}", "at": at, "action": action, "job_id": job_id, "other_id": other_id,
                  "actor_role": actor_role, "actor_instance": actor_instance, "reason": reason})
