"""Compare two arms written by twin_kit.py (v2).

  python -B compare_twin.py arm_off.json arm_on.json   exit 0 = EQUAL: the arms ran the same inputs, EVERY requested tick ran in both
                                                       (tick_calls == ticks), the final hash is present in both, every sampled hash is
                                                       equal, the trace-on arm wrote a non-empty trace with 0 dropped, the trace-off arm wrote none
  python -B compare_twin.py --self-test                positive control, no src and no run: builds synthetic arms and requires the right verdict for each

v2 over v1 (kept as compare_twin.v1.py): tick_calls == ticks in both arms and a non-null final hash in both (v1 could pass an arm that ran
fewer ticks, or two None final hashes); the --self-test mode.
"""
import json
import sys


def judge(off, on):
    """Return (ok, report lines)."""
    lines, ok = [], True

    def check(label, cond, detail=""):
        nonlocal ok
        lines.append(f"{'ok  ' if cond else 'FAIL'} {label}{(' | ' + str(detail)) if detail != '' else ''}")
        ok = ok and bool(cond)

    check("same inputs", all(off.get(k) == on.get(k) for k in ("world", "seed", "ticks", "hash_every")))
    check("arms are off then on", (off.get("trace"), on.get("trace")) == ("off", "on"), (off.get("trace"), on.get("trace")))
    check("off arm ran every tick", off.get("tick_calls") == off.get("ticks"), (off.get("tick_calls"), off.get("ticks")))
    check("on arm ran every tick", on.get("tick_calls") == on.get("ticks"), (on.get("tick_calls"), on.get("ticks")))
    check("off arm has a final hash", bool(off.get("final_hash")))
    check("on arm has a final hash", bool(on.get("final_hash")))
    off_h, on_h = off.get("hashes") or {}, on.get("hashes") or {}
    check("hashes were sampled", bool(off_h) and bool(on_h), (len(off_h), len(on_h)))
    diff = {t: (off_h.get(t), on_h.get(t)) for t in sorted(set(off_h) | set(on_h), key=int) if off_h.get(t) != on_h.get(t)}
    check("every sampled hash equal", not diff, f"{len(off_h)} sampled, {len(diff)} differ {diff if diff else ''}")
    check("final hashes equal", off.get("final_hash") == on.get("final_hash"))
    goal = on.get("goal_choice_trace") or {}
    check("trace-on arm wrote a non-empty trace", bool(goal.get("file_exists")) and (goal.get("lines") or 0) > 0, (goal.get("lines"), goal.get("bytes")))
    check("trace-on arm dropped nothing", (goal.get("summary") or {}).get("records_dropped") == 0, (goal.get("summary") or {}).get("records_dropped"))
    check("trace-off arm wrote no trace", not (off.get("goal_choice_trace") or {}).get("file_exists"))
    return ok, lines


def _arm(trace, **over):
    arm = {"world": "w", "seed": 42, "ticks": 100, "hash_every": 25, "trace": trace, "tick_calls": 100, "final_hash": "h100",
           "hashes": {"25": "h25", "50": "h50", "75": "h75", "100": "h100"}, "engine_elapsed_s": 1.0,
           "goal_choice_trace": {"file_exists": False} if trace == "off" else {"file_exists": True, "lines": 10, "bytes": 999, "summary": {"records_dropped": 0}}}
    arm.update(over)
    return arm


def self_test():
    cases = [
        ("equal arms", _arm("off"), _arm("on"), True),
        ("one sampled hash differs", _arm("off"), _arm("on", hashes={"25": "h25", "50": "XX", "75": "h75", "100": "h100"}), False),
        ("trace-off arm wrote a file", _arm("off", goal_choice_trace={"file_exists": True, "lines": 1}), _arm("on"), False),
        ("an arm ran fewer ticks than requested", _arm("off", tick_calls=60), _arm("on"), False),
        ("both final hashes None", _arm("off", final_hash=None), _arm("on", final_hash=None), False),
        ("trace-on arm wrote nothing", _arm("off"), _arm("on", goal_choice_trace={"file_exists": True, "lines": 0, "summary": {"records_dropped": 0}}), False),
        ("trace-on arm dropped entries", _arm("off"), _arm("on", goal_choice_trace={"file_exists": True, "lines": 10, "summary": {"records_dropped": 2}}), False),
        ("different tick counts requested", _arm("off"), _arm("on", ticks=200, tick_calls=200), False),
    ]
    bad = 0
    for name, off, on, want in cases:
        got, _ = judge(off, on)
        verdict = "EQUAL" if got else "NOT EQUAL"
        status = "as expected" if got == want else "WRONG VERDICT"
        bad += got != want
        print(f"self-test | {name}: {verdict} ({status}; expected {'EQUAL' if want else 'NOT EQUAL'})")
    print("SELF-TEST RESULT:", "PASS" if not bad else f"FAIL ({bad} wrong)")
    return 0 if not bad else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(self_test())
    off, on = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
    ok, lines = judge(off, on)
    print("\n".join(lines))
    print("engine_elapsed_s off/on:", round(off.get("engine_elapsed_s", 0), 3), round(on.get("engine_elapsed_s", 0), 3), "(a flag, not a verdict: one run each, no repeat)")
    print("TWIN RESULT:", "EQUAL" if ok else "NOT EQUAL / INCOMPLETE")
    sys.exit(0 if ok else 1)
