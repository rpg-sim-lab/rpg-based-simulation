"""The stage registry. A stage whose ticket has not landed reports "not yet automated: hand step"; the report lists it for the PR body."""
from __future__ import annotations

from typing import Dict, Protocol

from tools.test_architecture.behaviour_kit.model import NOT_AUTOMATED, StageResult
from tools.test_architecture.behaviour_kit.static_stage import Context, StaticStage


class Stage(Protocol):
    name: str

    def run(self, ctx: Context) -> StageResult: ...


class NotAutomated:
    def __init__(self, name: str, ticket: str, hand_step: str) -> None:
        self.name, self.ticket, self.hand_step = name, ticket, hand_step

    def run(self, ctx: Context) -> StageResult:
        return StageResult(self.name, NOT_AUTOMATED, hand_step=f"not yet automated: hand step ({self.ticket}): {self.hand_step}")


def registry() -> Dict[str, Stage]:
    return {
        "static": StaticStage(),
        "cells": NotAutomated("cells", "kit ticket 2, cell probes", "hashes, the four per-day hunger rows and predation pairs by hand (the q92/q94 kit scripts)"),
        "tests": NotAutomated("tests", "kit ticket 3, @slow-aware selector", "touched-domain tests including @slow, collected vs ran, reds compared by test id against base"),
        "simq": NotAutomated("simq", "kit ticket 4, SimQ k0", "`simq_audit_rows` over the anchor sample on head, then `simq_pillar_compare`"),
    }
