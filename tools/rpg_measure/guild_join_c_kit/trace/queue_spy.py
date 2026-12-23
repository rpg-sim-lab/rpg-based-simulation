"""Read-only spy of the strategic work queue and of evaluate_strategic_intent. install(out_dir) wraps both and reads their frames at return (sys.setprofile); nothing is changed.
queue.jsonl: one row per StrategicWorkQueue.build call; evals.jsonl: one row per evaluate_strategic_intent call, with the source line it returned at."""
import json, sys
from src.engine.cadence import should_run
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem as S
from src.systems.strategic_systems.work_queue import StrategicWorkQueue as Q

TIERS = ("tier1", "tier2", "tier3", "tier4", "tier5", "tier6", "tier6b", "tier7")


def _framed(fn, code, on_return):
    def call(*a, **k):
        old = sys.getprofile()
        def prof(frame, event, arg):
            if event == "return" and frame.f_code is code:
                on_return(frame, arg)
        sys.setprofile(prof)
        try:
            return fn(*a, **k)
        finally:
            sys.setprofile(old)
    return call


def install(out):
    q, e = (out / "queue.jsonl").open("w"), (out / "evals.jsonl").open("w")

    def built(f, result):
        l = f.f_locals
        q.write(json.dumps({"tick": l["state"].tick, "caller": f.f_back.f_back.f_code.co_name, "budget": l["budget"], "sweep": l["sweep_interval"], "full_scan": "tier1" not in l,
                            "eligible": len(l["eligible_ids"]), "tiers": {t: list(l[t]) for t in TIERS if t in l}, "served": list(result or ()),
                            "due": [i for i in l["eligible_ids"] if should_run(l["state"].tick, i, 20)]}) + "\n")

    def evaluated(f, result):
        e.write(json.dumps({"tick": f.f_locals["state"].tick, "id": f.f_locals["entity"].id, "line": f.f_lineno}) + "\n")

    build, ev = Q.build, S.evaluate_strategic_intent
    Q.build = staticmethod(_framed(build, build.__code__, built))
    S.evaluate_strategic_intent = staticmethod(_framed(ev, ev.__code__, evaluated))
    return q, e
