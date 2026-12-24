"""The behaviour kit's cells stage, the spy library, the probe host and the pins: fake spies, a fake kernel and a fake process (no ``src`` import, no host)."""
from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any, Dict, List

import pytest

from tools.rpg_measure.behaviour_probes import cell_probe
from tools.rpg_measure.behaviour_probes import spies as spy_lib
from tools.test_architecture.behaviour_kit import death_table, config as config_mod
from tools.test_architecture.behaviour_kit import spy_pins
from tools.test_architecture.behaviour_kit.cells_stage import TWIN_CAUSES, CellsStage, first_diff, params_sha
from tools.test_architecture.behaviour_kit.model import FINDINGS, PASS, STOP
from tools.test_architecture.behaviour_kit.static_stage import Context

REPO = Path(__file__).resolve().parents[2]


class Thing:
    @staticmethod
    def act() -> int:
        return 1


class Lonely:
    @staticmethod
    def act() -> int:
        return 1


TARGETS = {"fake.mod.Thing.act": (Thing, "act"), "fake.mod.Lonely.act": (Lonely, "act")}


def fake_resolve(dotted: str):
    if dotted not in TARGETS:
        raise LookupError(f"{dotted}: no importable module")
    return TARGETS[dotted]


class ProcessPoolExecutorFake:
    pass


class FakeKernel:
    def __init__(self, bodies: int = 2, pool: bool = False) -> None:
        self.state = SimpleNamespace(n=0, entities={i: object() for i in range(bodies)})
        self._executor = ProcessPoolExecutorFake() if pool else object()

    def tick_once(self) -> None:
        self.state.n += 1
        Thing.act()


def hasher(state: Any) -> str:
    return f"h{state.n}"


SPY_FILES = {
    "good_patch": 'NAME="good_patch"\nKIND="patch"\nPATCH_TARGETS=("fake.mod.Thing.act",)\nclass H:\n    c=0\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): self.c+=1\n    def on_end(self,ctx): return []\n    def records(self): return {"seen": self.c}\ndef make_hooks(): return H()\n',
    "blind_patch": 'NAME="blind_patch"\nKIND="patch"\nPATCH_TARGETS=("fake.mod.Lonely.act",)\nclass H:\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return []\n    def records(self): return {}\ndef make_hooks(): return H()\n',
    "unresolved": 'NAME="unresolved"\nKIND="patch"\nPATCH_TARGETS=("fake.mod.Gone.act",)\nclass H:\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return []\n    def records(self): return {}\ndef make_hooks(): return H()\n',
    "exempt": 'NAME="exempt"\nKIND="patch"\nPATCH_TARGETS=("fake.mod.Lonely.act",)\nEXEMPT_WORLDS={"w2": "no predators in w2"}\nclass H:\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return []\n    def records(self): return {}\ndef make_hooks(): return H()\n',
    "empty_reader": 'NAME="empty_reader"\nKIND="reader"\nclass H:\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return []\n    def records(self): return {}\ndef make_hooks(): return H()\n',
    "raiser": 'NAME="raiser"\nKIND="reader"\nclass H:\n    def on_tick(self,ctx,tick): raise ValueError("boom")\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return [1]\n    def records(self): return {"x": 1}\ndef make_hooks(): return H()\n',
    "perturb": 'NAME="perturb"\nKIND="reader"\nclass H:\n    def on_tick(self,ctx,tick):\n        if ctx.world == "w2" and tick == 3: ctx.kernel.state.n += 100\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return [1]\n    def records(self): return {"x": 1}\ndef make_hooks(): return H()\n',
    "live": 'NAME="live"\nKIND="reader"\nclass H:\n    def on_tick(self,ctx,tick): self.o = ctx.kernel\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return [1]\n    def records(self): return {"o": self.o}\ndef make_hooks(): return H()\n',
    "reads_run_dir": 'NAME="reads_run_dir"\nKIND="reader"\nclass H:\n    def on_tick(self,ctx,tick): pass\n    def on_call(self,ctx,t,a,k,r): pass\n    def on_end(self,ctx): return [str(ctx.run_dir)]\n    def records(self): return {}\ndef make_hooks(): return H()\n',
}
SUMMARIES = {"good_patch": "def summarise(cells):\n    return [f'{k}: {v[\"seen\"]} seen' for k, v in sorted(cells.items())]\n"}


@pytest.fixture
def spy_dir(tmp_path: Path) -> Path:
    d = tmp_path / "spies"
    d.mkdir()
    shutil_state = spy_lib.HERE
    for name in ("state_hash", "state_hash_summary"):
        (d / f"{name}.py").write_text((shutil_state / f"{name}.py").read_text(encoding="utf-8"), encoding="utf-8")
    for name, text in SPY_FILES.items():
        (d / f"{name}.py").write_text(text, encoding="utf-8")
    for name, text in SUMMARIES.items():
        (d / f"{name}_summary.py").write_text(text, encoding="utf-8")
    return d


# ----------------------------------------------------------------------------------------------------------------------------- the spy API
def test_available_lists_spies_not_summaries(spy_dir):
    assert "state_hash" in spy_lib.available(spy_dir) and "good_patch_summary" not in spy_lib.available(spy_dir)


def test_the_built_in_state_hash_spy_loads_and_the_real_directory_lists_every_spy():
    assert spy_lib.load("state_hash").kind == "reader" and spy_lib.available() == ["hunger", "predation", "state_hash"]


@pytest.mark.parametrize("body, message", [
    ('NAME="x"\nKIND="patch"\nPATCH_TARGETS=()\ndef make_hooks(): pass', "needs PATCH_TARGETS"),
    ('NAME="x"\nKIND="reader"\nPATCH_TARGETS=("a.b",)\ndef make_hooks(): pass', "no PATCH_TARGETS"),
    ('NAME="other"\nKIND="reader"\ndef make_hooks(): pass', "NAME must equal"),
    ('NAME="x"\nKIND="odd"\ndef make_hooks(): pass', "KIND"),
    ('NAME="x"\nKIND="reader"\n', "make_hooks"),
    ('NAME="x"\nKIND="patch"\nPATCH_TARGETS=("a.b",)\nMIN_CALLS=0\ndef make_hooks(): pass', "hides a blind spy"),
    ('NAME="x"\nKIND="patch"\nPATCH_TARGETS=("a.b",)\nEXEMPT_WORLDS={"w": " "}\ndef make_hooks(): pass', "non-empty reason"),
])
def test_a_spy_file_that_breaks_the_api_is_refused(tmp_path, body, message):
    (tmp_path / "x.py").write_text(body, encoding="utf-8")
    with pytest.raises(spy_lib.SpyError, match=message):
        spy_lib.load("x", tmp_path)


def test_a_missing_spy_and_a_bad_name_are_refused(tmp_path):
    with pytest.raises(spy_lib.SpyError):
        spy_lib.load("nope", tmp_path)
    with pytest.raises(spy_lib.SpyError):
        spy_lib.load("../x", tmp_path)


def test_summary_modules_import_without_src():
    code = "import sys; sys.modules['src']=None; import importlib.util as u, pathlib; " \
           "p=pathlib.Path(sys.argv[1]); s=u.spec_from_file_location('m',p); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.summarise({}))"
    for path in sorted(spy_lib.HERE.glob("*_summary.py")):
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(path)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr


# --------------------------------------------------------------------------------------------------------------------------- the probe host
def run(spy_dir: Path, names: List[str], kernel: FakeKernel = None, world: str = "w1", ticks: int = 6, every: int = 2, run_dir=None) -> Dict[str, Any]:
    decls = [spy_lib.load(n, spy_dir) for n in ("state_hash", *names)]
    return cell_probe.run_cell(kernel or FakeKernel(), decls, world, 42, ticks, hasher, every, run_dir, fake_resolve)


def test_the_hash_spy_records_every_n_ticks_and_one_json_serialisable_doc_comes_back(spy_dir):
    doc = run(spy_dir, [])
    assert doc["spies"]["state_hash"]["records"]["hashes"] == [[2, "h2"], [4, "h4"], [6, "h6"]]
    assert doc["final_hash"] == "h6" and doc["schema"] == 1 and doc["blind"] == []
    json.dumps(doc)


def test_a_patch_spy_counts_calls_and_restores_the_target(spy_dir):
    original = Thing.act
    doc = run(spy_dir, ["good_patch"])
    assert doc["spies"]["good_patch"]["calls"] == {"fake.mod.Thing.act": 6} and doc["spies"]["good_patch"]["records"] == {"seen": 6}
    assert Thing.act is original


def test_a_blind_patch_spy_an_unresolved_target_and_an_empty_reader_land_in_blind(spy_dir):
    doc = run(spy_dir, ["blind_patch", "unresolved", "empty_reader"])
    assert {(b["spy"]) for b in doc["blind"]} == {"blind_patch", "unresolved", "empty_reader"}
    assert any("did not resolve" in b["reason"] for b in doc["blind"] if b["spy"] == "unresolved")


def test_a_reader_spy_on_an_empty_cell_is_not_blind(spy_dir):
    assert run(spy_dir, ["empty_reader"], FakeKernel(bodies=0))["blind"] == []


def test_an_exempt_world_makes_a_silent_spy_a_note_not_blind_and_other_worlds_stay_blind(spy_dir):
    quiet = run(spy_dir, ["exempt"], world="w2")
    assert quiet["blind"] == [] and quiet["exempt"][0]["exempt"] == "no predators in w2"
    assert run(spy_dir, ["exempt"], world="w1")["blind"][0]["spy"] == "exempt"


def test_a_spy_exception_is_counted_with_its_text_never_swallowed(spy_dir):
    rec = run(spy_dir, ["raiser"], ticks=3, every=1)["spies"]["raiser"]
    assert rec["errors"] == 3 and "ValueError: boom" in rec["error_texts"][0]


def test_a_record_that_holds_a_live_object_cannot_become_a_cell_json(spy_dir):
    with pytest.raises(TypeError):
        run(spy_dir, ["live"])


def test_the_executor_class_and_pool_kind_are_in_the_cell_json(spy_dir):
    doc = run(spy_dir, [], FakeKernel(pool=True))
    assert doc["pool_kind"] == "process" and doc["executor"].endswith("ProcessPoolExecutorFake")
    assert run(spy_dir, [])["pool_kind"] == "none"


def test_one_ctx_shape_reaches_on_end_with_the_run_dir(spy_dir, tmp_path):
    doc = run(spy_dir, ["reads_run_dir"], run_dir=tmp_path / "rd")
    assert doc["blind"] == []


# ---------------------------------------------------------------------------------------------------------------------------------- pins
def make_tree(root: Path, body: str = "x = 1\n") -> Path:
    (root / "pkg").mkdir(parents=True, exist_ok=True)
    (root / "pkg" / "mod.py").write_text(body, encoding="utf-8")
    (root / "pkg" / "sub").mkdir(exist_ok=True)
    (root / "pkg" / "sub" / "__init__.py").write_text("y = 1\n", encoding="utf-8")
    return root


def test_resolve_target_finds_a_module_a_class_method_and_a_package_init(tmp_path):
    tree = make_tree(tmp_path)
    assert spy_pins.resolve_target(tree, "pkg.mod.func") == tree / "pkg" / "mod.py"
    assert spy_pins.resolve_target(tree, "pkg.mod.Cls.meth") == tree / "pkg" / "mod.py"
    assert spy_pins.resolve_target(tree, "pkg.sub.func") == tree / "pkg" / "sub" / "__init__.py"
    with pytest.raises(LookupError):
        spy_pins.resolve_target(tree, "pkg.gone.func")


def test_pins_pass_when_unchanged_and_stop_when_a_spy_file_or_a_target_module_changed(tmp_path):
    tree, spy = make_tree(tmp_path / "t"), tmp_path / "spy.py"
    spy.write_text("a", encoding="utf-8")
    pins = {"s": spy_pins.pin_for(tree, spy, ["pkg.mod.func"])}
    assert spy_pins.compare(pins, tree, {"s": spy}, {"s": ["pkg.mod.func"]}) == ([], [])
    spy.write_text("b", encoding="utf-8")
    assert "spy file of s differs" in spy_pins.compare(pins, tree, {"s": spy}, {"s": ["pkg.mod.func"]})[0][0]
    spy.write_text("a", encoding="utf-8")
    (tree / "pkg" / "mod.py").write_text("x = 2\n", encoding="utf-8")
    assert "target module pkg/mod.py" in spy_pins.compare(pins, tree, {"s": spy}, {"s": ["pkg.mod.func"]})[0][0]


def test_a_patch_spy_without_a_pin_is_a_stop_and_a_reader_spy_without_one_is_a_note(tmp_path):
    tree, spy = make_tree(tmp_path / "t"), tmp_path / "spy.py"
    spy.write_text("a", encoding="utf-8")
    stops, notes = spy_pins.compare({}, tree, {"p": spy, "r": spy}, {"p": ["pkg.mod.func"], "r": []})
    assert len(stops) == 1 and "spy p has no pin" in stops[0] and "must be pinned" in stops[0]
    assert len(notes) == 1 and "spy r has no pin" in notes[0]
    assert spy_pins.compare({"other": {}}, tree, {"r": spy}, {})[0] == []


def test_a_git_reader_pins_the_same_bytes_as_the_tree_reader(tmp_path):
    tree, spy = make_tree(tmp_path / "t"), tmp_path / "spy.py"
    spy.write_text("a", encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
        subprocess.run(["git", "-C", str(tree), *cmd], check=True, capture_output=True)
    sha = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    (tree / "pkg" / "mod.py").write_text("changed after the commit\n", encoding="utf-8")  # the pin reads the commit, not the working tree
    from_git = spy_pins.pin_with(spy_pins.git_reader(tree, sha), spy, ["pkg.mod.func", "pkg.gone.func"])
    assert from_git["modules"]["pkg/mod.py"] == __import__("hashlib").sha256(b"x = 1\n").hexdigest()
    assert from_git["modules"]["unresolved:pkg.gone.func"] == "missing"


# --------------------------------------------------------------------------------------------------------------------------------- config
def cfg_with(**cells: Any) -> str:
    text = (config_mod.DEFAULT_CONFIG).read_text(encoding="utf-8")
    for key, value in cells.items():
        text = text.replace("cells:\n", f"cells:\n  {key}: {json.dumps(value)}\n", 1) if f"  {key}:" not in text else text.replace(
            [ln for ln in text.splitlines() if ln.startswith(f"  {key}:")][0], f"  {key}: {json.dumps(value)}", 1)
    return text


@pytest.mark.parametrize("cells, message", [
    ({"spies": ["nope"]}, "unknown spy nope"),
    ({"spies": "state_hash"}, "must be a"),
    ({"spies": ["state_hash"]}, "always on"),
    ({"hash_every": 0}, "positive integer"),
])
def test_bad_cells_spies_and_hash_every_are_refused(cells, message):
    with pytest.raises(config_mod.ConfigError, match=message):
        config_mod.parse(cfg_with(**cells))


def test_the_default_config_has_no_extra_spies_and_a_hash_cadence():
    cfg = config_mod.load()
    assert cfg.spies == () and cfg.hash_every == 100 and cfg.pins == {}


@pytest.mark.parametrize("pins", [{"state_hash": {"spy_file": "a"}}, {"other": {"spy_file": "a", "modules": {}}}, {"state_hash": {"spy_file": 1, "modules": {}}}, {"state_hash": {"spy_file": "a", "modules": {"p": 1}}}, ["x"]])
def test_a_malformed_pin_is_refused(pins):
    with pytest.raises(config_mod.ConfigError, match="cells.pins"):
        config_mod.parse(cfg_with(pins=pins))


def test_a_well_formed_pin_for_state_hash_is_accepted():
    assert config_mod.parse(cfg_with(pins={"state_hash": {"spy_file": "a", "modules": {}}})).pins["state_hash"]["spy_file"] == "a"


def death(eid: int, cause: str = "COMBAT", victim: str = "human/town", killer: Any = None) -> Dict[str, Any]:
    species, culture = victim.split("/")
    return {"type": "death", "tick": 1, "eid": eid, "cause": cause, "species": species, "culture": culture, "killer": killer}


def write_record(directory: Path, footer: bool = True, deaths: Any = None, dropped: int = 0) -> None:
    """A minimal whole cause record, as the kernel leaves it after shutdown."""
    body = [death(1)] if deaths is None else deaths
    rows = [{"type": "header", "tick": 0, "schema_version": 1}, *body]
    if footer:
        rows.append({"type": "footer", "tick": 1, "rows_enqueued": len(rows), "rows_written": len(rows), "dropped": dropped})
    (directory / "cause_record_x.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


# ----------------------------------------------------------------------------------------------------------------------------- the stage
class FakeProbe:
    """Stands in for ``run_process``: runs the real ``run_cell`` on a fake kernel and writes the json and the ``.out`` the probe would."""

    def __init__(self, spy_dir: Path, fail_on: str = "", pool: bool = False) -> None:
        self.spy_dir, self.fail_on, self.pool = spy_dir, fail_on, pool
        self.calls: List[List[str]] = []

    def writes_record(self, path: str) -> bool:
        return True

    def __call__(self, argv, cwd, env, out, stdin=None, timeout=0) -> int:
        argv = list(argv)
        self.calls.append(argv)
        assert env["PYTHONHASHSEED"] == "0" and "-B" in argv and env["PYTHONPATH"] == str(cwd)
        world, seed, ticks, path = argv[3], int(argv[4]), int(argv[5]), argv[6]
        names = argv[argv.index("--spies") + 1].split(",") if "--spies" in argv else []
        every, psha = int(argv[argv.index("--hash-every") + 1]), argv[argv.index("--params-sha") + 1]
        cause_dir = Path(argv[argv.index("--cause-record") + 1]) if "--cause-record" in argv else None
        if self.fail_on and self.fail_on in path:
            out.write_text("Traceback\n", encoding="utf-8")
            return 1
        kernel = FakeKernel(pool=self.pool)
        close = (lambda: write_record(cause_dir)) if cause_dir is not None and self.writes_record(path) else None
        with contextlib.chdir(cwd):  # the real probe runs inside the tree it measures
            doc = cell_probe.run_cell(kernel, [spy_lib.load(n, self.spy_dir) for n in ("state_hash", *names)], world, seed, ticks, hasher, every, None, fake_resolve, close=close, cause_dir=cause_dir)
        doc["params_sha"], doc["runner"] = psha, "PINNED"
        Path(path).write_text(json.dumps(doc), encoding="utf-8")
        out.write_text(f"cell_probe: ok world={world} seed={seed} ticks={ticks} final_hash={doc['final_hash']} blind={len(doc['blind'])}\n", encoding="utf-8")
        return 0


def make_ctx(tmp_path: Path, process, spies=(), worlds=("w1", "w2"), seeds=(42, 7), pins="auto", gate=lambda: 0, ticks=6, hash_every=2, **settings: Any) -> Context:
    trees = {}
    for side in ("base", "head"):
        trees[side] = make_tree(tmp_path / side)
        module = trees[side] / "src" / "observability" / "cause_record.py"  # a tree new enough to write a record
        module.parent.mkdir(parents=True, exist_ok=True)
        module.write_text("", encoding="utf-8")
    if pins == "auto":  # what `behaviour_kit job` renders: a pin for state_hash and each listed spy
        spy_dir = tmp_path / "spies"
        pins = {n: spy_pins.pin_for(trees["head"], d.path, d.patch_targets, spy_lib.pinned_extras(d)) for n in ("state_hash", *spies) if (spy_dir / f"{n}.py").is_file() for d in [spy_lib.load(n, spy_dir)]}
    base_cfg = config_mod.load()
    cfg = type(base_cfg)(**{**base_cfg.__dict__, "worlds": worlds, "seeds": seeds, "ticks": ticks, "spies": tuple(spies), "hash_every": hash_every, "pins": pins or {}, **settings})
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return Context(REPO, "/venv/bin/python", "b" * 40, "h" * 40, trees, out, cfg, process, lambda argv: "", gate)


def stage(spy_dir: Path) -> CellsStage:
    return CellsStage(spy_dir)


def test_a_clean_run_passes_runs_every_cell_and_one_twin_per_world(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, spies=["good_patch"]))
    assert res.status == PASS and res.stops == []
    assert len(probe.calls) == 2 * 2 * 2 + 2  # base+head x worlds x seeds, plus one twin per world
    assert sum(1 for c in probe.calls if "--spies" not in c) == 2
    assert any("good_patch: cells_head_w1_s42: 6 seen" in n for n in res.notes) and any(n.startswith("state_hash: state_hash cells_head_w1_s42") for n in res.notes)
    assert any("twin of w1 s42" in n and "equal" in n for n in res.notes) and res.notes[-1].startswith("cells: 8 cells")


def test_the_cell_commands_carry_the_params_sha_and_the_summary_pass_rule(tmp_path, spy_dir):
    ctx = make_ctx(tmp_path, FakeProbe(spy_dir), spies=["good_patch"])
    res = stage(spy_dir).run(ctx)
    assert all(c.passed for c in res.commands) and len(res.commands) == 10
    doc = json.loads((ctx.out / "cells" / "cells_head_w1_s42.json").read_text(encoding="utf-8"))
    assert doc["schema"] == 1 and doc["params_sha"] == params_sha(ctx, ["good_patch"])


def test_a_blind_spy_is_a_stop_naming_the_spy_and_the_cell(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["blind_patch"]))
    assert res.status == STOP and any("blind spy blind_patch on cells_head_w1_s42" in s and "0 calls" in s for s in res.stops)


def test_a_blind_stop_on_a_process_pool_says_the_target_may_run_in_worker_processes(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir, pool=True), spies=["blind_patch"]))
    assert any("target may run in worker processes" in s for s in res.stops)


def test_an_unresolved_target_and_an_empty_reader_are_stops(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["unresolved", "empty_reader"]))
    assert any("blind spy unresolved" in s and "did not resolve" in s for s in res.stops) and any("blind spy empty_reader" in s for s in res.stops)


def test_an_exempt_world_is_a_note_with_the_reason_and_the_other_world_is_a_stop(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["exempt"]))
    assert any("silent spy exempt on cells_head_w2_s42 is exempt: no predators in w2" in n for n in res.notes)
    assert any("blind spy exempt on cells_head_w1_s42" in s for s in res.stops) and not any("cells_head_w2" in s for s in res.stops)


def test_a_spy_error_is_a_stop_with_its_text(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["raiser"], seeds=(42,), worlds=("w1",)))
    assert any("spy raiser raised" in s and "ValueError: boom" in s for s in res.stops)


def test_a_spy_that_perturbs_one_world_is_caught_by_that_worlds_twin_naming_the_tick(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["perturb"]))
    twin_stops = [s for s in res.stops if "twin of" in s]
    assert len(twin_stops) == 1 and "twin of w2 s42" in twin_stops[0] and "first differ at tick 4" in twin_stops[0]
    cells = tmp_path / "out" / "cells"  # a twin mismatch leaves neither of its two cells resumable
    assert [(cells / f"cells_{k}_w2_s42.passed").read_text(encoding="utf-8") for k in ("head", "twin")] == ["failed", "failed"]
    assert (cells / "cells_twin_w1_s42.passed").read_text(encoding="utf-8") != "failed"


def test_a_final_hash_difference_alone_is_a_stop(tmp_path, spy_dir):
    stage_ = stage(spy_dir)
    stops: List[str] = []
    res = SimpleNamespace(stops=stops, notes=[])
    stage_._compare_twin(res, "w1", 42, {"final_hash": "a", "spies": {"state_hash": {"records": {"hashes": [[2, "x"]]}}}}, {"final_hash": "b", "spies": {"state_hash": {"records": {"hashes": [[2, "x"]]}}}})
    assert stops == [f"cells: twin of w1 s42: the final hashes differ{TWIN_CAUSES}"]


def test_a_pin_mismatch_stops_before_any_cell_runs(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    ctx = make_ctx(tmp_path, probe, spies=["good_patch"])  # pins rendered from the files as reviewed
    (spy_dir / "good_patch.py").write_text(SPY_FILES["good_patch"] + "# edited\n", encoding="utf-8")
    res = stage(spy_dir).run(ctx)
    assert res.status == STOP and probe.calls == [] and "spy file of good_patch differs" in res.stops[0]


def test_a_patch_spy_with_no_pins_is_a_stop_before_any_cell_runs(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, spies=["good_patch"], pins={}))
    assert res.status == STOP and probe.calls == [] and any("spy good_patch has no pin" in s and "must be pinned" in s for s in res.stops)


def test_reader_spies_only_with_no_pins_run_with_a_note(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, spies=["empty_reader"], pins={}, worlds=("w1",), seeds=(42,)))
    assert any("spy state_hash has no pin" in n for n in res.notes) and probe.calls


def test_a_hash_cadence_longer_than_the_run_is_a_stop(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, ticks=6, hash_every=7))
    assert res.status == STOP and probe.calls == [] and "hash_every 7 is larger than ticks 6" in res.stops[0]


def test_a_twin_that_compared_zero_hashes_is_a_stop():
    stops: List[str] = []
    empty = {"final_hash": "a", "spies": {"state_hash": {"records": {"hashes": []}}}}
    CellsStage._compare_twin(SimpleNamespace(stops=stops, notes=[]), "w1", 42, empty, empty)
    assert len(stops) == 1 and "compared nothing" in stops[0]


def test_a_target_module_difference_between_base_and_head_is_a_note_not_a_stop(tmp_path, spy_dir):
    (spy_dir / "tgt.py").write_text('NAME="tgt"\nKIND="patch"\nPATCH_TARGETS=("pkg.mod.func",)\nclass H:\n    def on_tick(self,c,t): pass\n    def on_call(self,*a): pass\n    def on_end(self,c): return []\n    def records(self): return {}\ndef make_hooks(): return H()\n', encoding="utf-8")
    ctx = make_ctx(tmp_path, FakeProbe(spy_dir), spies=["tgt"])
    (ctx.trees["base"] / "pkg" / "mod.py").write_text("x = 2\n", encoding="utf-8")  # the pin was rendered from head, so only base differs
    res = stage(spy_dir).run(ctx)
    assert any("target module of tgt pkg.mod.func differs base vs head" in n for n in res.notes) and not any("pins" in s for s in res.stops)


def test_a_cell_json_with_the_wrong_schema_or_params_sha_is_a_stop(tmp_path, spy_dir):
    class Bad(FakeProbe):
        def __call__(self, argv, cwd, env, out, stdin=None, timeout=0):
            rc = super().__call__(argv, cwd, env, out)
            doc = json.loads(Path(argv[6]).read_text(encoding="utf-8"))
            doc["schema"] = 2
            Path(argv[6]).write_text(json.dumps(doc), encoding="utf-8")
            return rc

    res = stage(spy_dir).run(make_ctx(tmp_path, Bad(spy_dir)))
    assert res.status == STOP and "schema 2" in res.stops[0]


def test_a_cell_that_crashes_ends_the_stage_as_a_stop_with_the_reason(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir, fail_on="cells_head_w1_s42")
    res = stage(spy_dir).run(make_ctx(tmp_path, probe))
    assert res.status == STOP and "does not end in its summary line" in res.stops[0] and not any(c for c in probe.calls if "cells_head_w2" in c[6])


def test_resume_skips_a_cell_with_the_same_params_sha_and_lists_it(tmp_path, spy_dir):
    ctx = make_ctx(tmp_path, FakeProbe(spy_dir), spies=["good_patch"], seeds=(42,), worlds=("w1",))
    stage(spy_dir).run(ctx)
    again = FakeProbe(spy_dir)
    res = stage(spy_dir).run(Context(**{**ctx.__dict__, "process": again}))
    assert again.calls == [] and any(n.startswith("resumed cells") and "cells_head_w1_s42" in n for n in res.notes)


def test_a_restart_over_cells_with_a_summary_stop_ends_in_stop_again(tmp_path, spy_dir):
    (spy_dir / "good_patch_summary.py").write_text("def summarise(cells):\n    return {'stops': ['rows do not add up: ' + ', '.join(sorted(cells))]}\n", encoding="utf-8")
    ctx = make_ctx(tmp_path, FakeProbe(spy_dir), spies=["good_patch"], seeds=(42,), worlds=("w1",))
    first = stage(spy_dir).run(ctx)
    again = FakeProbe(spy_dir)
    second = stage(spy_dir).run(Context(**{**ctx.__dict__, "process": again}))
    assert again.calls == [] and first.status == second.status == STOP
    assert first.stops == second.stops and any("good_patch: rows do not add up" in s for s in second.stops)


def test_a_different_params_sha_reruns_the_cell(tmp_path, spy_dir):
    ctx = make_ctx(tmp_path, FakeProbe(spy_dir), spies=["good_patch"], seeds=(42,), worlds=("w1",))
    stage(spy_dir).run(ctx)
    again = FakeProbe(spy_dir)
    other = Context(**{**ctx.__dict__, "process": again, "head": "c" * 40})
    stage(spy_dir).run(other)
    assert len(again.calls) == 3


def test_a_busy_host_between_cells_is_a_host_busy_stop(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    seen = iter([0, 9])
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, gate=lambda: next(seen, 9)))
    assert res.host_busy and res.status == STOP and len(probe.calls) == 1


def test_an_unknown_spy_in_the_stage_is_a_stop(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), spies=["not_there"]))
    assert res.status == STOP and "not_there" in res.stops[0]


def test_the_registry_wires_the_cells_stage():
    from tools.test_architecture.behaviour_kit.stages import registry

    assert isinstance(registry()["cells"], CellsStage)


# --------------------------------------------------------------------------------------------------------------- summaries that decide verdicts
def table_spy(spy_dir: Path, body: str, name: str = "table", extra: str = "") -> None:
    (spy_dir / f"{name}.py").write_text(f'NAME="{name}"\nKIND="reader"\n{extra}class H:\n    def on_tick(self,c,t): pass\n    def on_call(self,*a): pass\n    def on_end(self,c): return [1]\n    def records(self): return {{"x": 1}}\ndef make_hooks(): return H()\n', encoding="utf-8")
    (spy_dir / f"{name}_summary.py").write_text(body, encoding="utf-8")


def one_cell(tmp_path: Path, spy_dir: Path, process=None, **kw: Any):
    ctx = make_ctx(tmp_path, process or FakeProbe(spy_dir), spies=["table"], worlds=("w1",), seeds=(42,), **kw)
    return stage(spy_dir).run(ctx)


def test_a_summary_finding_makes_the_stage_findings_and_a_plain_list_stays_notes(tmp_path, spy_dir):
    table_spy(spy_dir, 'def summarise(cells):\n    return {"notes": ["row"], "findings": ["new starver"]}\n')
    res = one_cell(tmp_path, spy_dir)
    assert res.status == FINDINGS and res.findings == ["table: new starver"] and "table: row" in res.notes and res.stops == []
    table_spy(spy_dir, 'def summarise(cells):\n    return ["new starver"]\n')
    (tmp_path / "b").mkdir()
    again = one_cell(tmp_path / "b", spy_dir)
    assert again.status == PASS and again.findings == [] and "table: new starver" in again.notes


def test_a_summary_stop_is_a_stage_stop(tmp_path, spy_dir):
    table_spy(spy_dir, 'def summarise(cells):\n    return {"stops": ["goblins extinct on head"]}\n')
    res = one_cell(tmp_path, spy_dir)
    assert res.status == STOP and res.stops == ["cells: table: goblins extinct on head"]


@pytest.mark.parametrize("body", [
    'def summarise(cells):\n    raise KeyError("day")\n',
    'def summarise(cells):\n    return None\n',
    'def summarise(cells):\n    return {"finding": ["typo"]}\n',
    'def summarise(cells):\n    return {"findings": "not a list"}\n',
])
def test_a_summary_that_raises_or_returns_another_shape_is_a_stop_naming_the_spy(tmp_path, spy_dir, body):
    table_spy(spy_dir, body)
    res = one_cell(tmp_path, spy_dir)
    assert res.status == STOP and "summary of spy table raised" in res.stops[0]


def test_a_summary_that_does_not_load_stops_before_the_first_cell(tmp_path, spy_dir):
    table_spy(spy_dir, "def summarise(:\n")
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, spies=["table"], pins={}))
    assert res.status == STOP and probe.calls == [] and "SyntaxError" in res.stops[0]


def test_an_incomplete_matrix_gets_no_tables_and_no_findings(tmp_path, spy_dir):
    table_spy(spy_dir, 'def summarise(cells):\n    return {"findings": ["extinct"]}\n')
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir, fail_on="cells_head_w2_s42"), spies=["table"]))
    assert res.status == STOP and res.findings == [] and any(n.startswith("tables skipped") for n in res.notes)


def test_each_pair_gets_its_first_differing_tick(tmp_path, spy_dir):
    res = stage(spy_dir).run(make_ctx(tmp_path, FakeProbe(spy_dir), worlds=("w1",), seeds=(42,)))
    assert "first tick where base and head state hashes differ: None (w1_s42, hashed every 2 ticks)" in res.notes
    doc = lambda rows: {"spies": {"state_hash": {"records": {"hashes": rows}}}}
    assert first_diff(doc([[2, "a"], [4, "b"]]), doc([[2, "a"], [4, "c"]])) == 4
    assert first_diff(doc([[2, "a"]]), doc([[2, "a"], [4, "c"]])) == 4


# ------------------------------------------------------------------------------------------------------------------------------- pins of extras
@pytest.mark.parametrize("changed", ["table_summary.py", "bars.json"])
def test_a_changed_summary_or_data_file_stops_before_any_cell(tmp_path, spy_dir, changed):
    (spy_dir / "bars.json").write_text("{}", encoding="utf-8")
    table_spy(spy_dir, "def summarise(cells):\n    return []\n", extra='DATA_FILES=("bars.json",)\n')
    probe = FakeProbe(spy_dir)
    ctx = make_ctx(tmp_path, probe, spies=["table"])
    (spy_dir / changed).write_text((spy_dir / changed).read_text(encoding="utf-8") + " ", encoding="utf-8")
    res = stage(spy_dir).run(ctx)
    assert res.status == STOP and probe.calls == [] and f"file {changed} differs" in res.stops[0]


def test_a_data_file_that_is_missing_or_outside_the_directory_is_refused(tmp_path, spy_dir):
    for entry in ("gone.json", "../bars.json"):
        table_spy(spy_dir, "def summarise(cells):\n    return []\n", extra=f'DATA_FILES=("{entry}",)\n')
        with pytest.raises(spy_lib.SpyError, match="DATA_FILES"):
            spy_lib.load("table", spy_dir)


# ------------------------------------------------------------------------------------------------------------------------------- the settings
@pytest.mark.parametrize("cells, field, value", [
    ({"recording": "off"}, "recording", False),
    ({"recording": True}, "recording", True),
    ({"cause_record": "on"}, "cause_record", True),
    ({"twin_all": True}, "twin_all", True),
])
def test_the_switches_parse_in_both_spellings(cells, field, value):
    assert getattr(config_mod.parse(cfg_with(**cells)), field) is value


def test_a_bad_switch_is_refused():
    with pytest.raises(config_mod.ConfigError, match="on or off"):
        config_mod.parse(cfg_with(recording="maybe"))


def test_twin_all_twins_every_head_cell(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, twin_all=True))
    assert res.status == PASS and len(probe.calls) == 8 + 4


def test_recording_off_reaches_every_cell_and_the_default_adds_no_argument(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    stage(spy_dir).run(make_ctx(tmp_path, probe, recording=False))
    assert probe.calls and all(c[c.index("--recording") + 1] == "off" for c in probe.calls)
    plain = FakeProbe(spy_dir)
    (tmp_path / "b").mkdir()
    stage(spy_dir).run(make_ctx(tmp_path / "b", plain))
    assert plain.calls and not any("--recording" in c for c in plain.calls)
    assert all(("--cause-record" in c) == ("cells_twin" not in c[6]) for c in plain.calls)  # on by default, never on a twin


def test_every_cell_and_no_twin_gets_its_own_cause_record_directory(tmp_path, spy_dir):
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, cause_record=True))
    dirs = [c[c.index("--cause-record") + 1] for c in probe.calls if "--cause-record" in c]
    assert res.status == PASS and len(dirs) == 8 == len(set(dirs))


@pytest.mark.parametrize("record", ["none", "no_footer"])
def test_a_missing_or_incomplete_record_is_a_stop_naming_side_and_cell_and_a_rerun_uses_a_fresh_directory(tmp_path, spy_dir, record):
    class Old(FakeProbe):
        def writes_record(self, path):
            if record == "no_footer":
                argv = self.calls[-1]
                write_record(Path(argv[argv.index("--cause-record") + 1]), footer=False)
            return False

    needing_spy(spy_dir)
    ctx = make_ctx(tmp_path, Old(spy_dir), spies=["needs"], cause_record=True)
    res = stage(spy_dir).run(ctx)
    assert res.status == STOP and len(ctx.process.calls) == 1 and "cells_base_w1_s42: no usable cause record on the base side" in res.stops[0]
    again = FakeProbe(spy_dir)
    second = stage(spy_dir).run(Context(**{**ctx.__dict__, "process": again}))
    assert second.status == PASS and again.calls[0][again.calls[0].index("--cause-record") + 1].endswith("cells_base_w1_s42.1")


def needing_spy(spy_dir: Path) -> None:
    (spy_dir / "needs.py").write_text('NAME="needs"\nKIND="reader"\nNEEDS_CAUSE_RECORD=True\nclass H:\n    def on_tick(self,c,t): pass\n    def on_call(self,*a): pass\n    def on_end(self,c): return [1]\n    def records(self): return {"x": 1}\ndef make_hooks(): return H()\n', encoding="utf-8")


def test_a_spy_that_needs_the_record_with_it_off_stops_before_the_first_cell(tmp_path, spy_dir):
    table_spy(spy_dir, "def summarise(cells):\n    return []\n", extra="NEEDS_CAUSE_RECORD=True\n")
    probe = FakeProbe(spy_dir)
    res = stage(spy_dir).run(make_ctx(tmp_path, probe, spies=["table"], cause_record=False))
    assert res.status == STOP and probe.calls == [] and "needs the cause record" in res.stops[0]


def test_a_spy_that_needs_the_record_reads_it_after_the_kernel_closed(tmp_path, spy_dir):
    (spy_dir / "reader_of_record.py").write_text('NAME="reader_of_record"\nKIND="reader"\nNEEDS_CAUSE_RECORD=True\nclass H:\n    n=None\n    def on_tick(self,c,t): pass\n    def on_call(self,*a): pass\n    def on_end(self,c):\n        self.n=len(c.cause_rows.of("death")); return [self.n]\n    def records(self): return {"deaths": self.n}\ndef make_hooks(): return H()\n', encoding="utf-8")
    directory = tmp_path / "rec"
    directory.mkdir()
    decls = [spy_lib.load(n, spy_dir) for n in ("state_hash", "reader_of_record")]
    doc = cell_probe.run_cell(FakeKernel(), decls, "w1", 42, 4, hasher, 2, None, fake_resolve, close=lambda: write_record(directory), cause_dir=directory)
    assert doc["spies"]["reader_of_record"]["records"] == {"deaths": 1} and doc["blind"] == [] and doc["cause_record"]["bytes"] > 0
    empty = tmp_path / "none"
    empty.mkdir()
    bad = cell_probe.run_cell(FakeKernel(), decls, "w1", 42, 4, hasher, 2, None, fake_resolve, cause_dir=empty)
    assert "older than the cause record" in bad["cause_record"]["error"] and bad["blind"][0]["spy"] == "reader_of_record"


# ------------------------------------------------------------------------------------------------------------------------- deaths by killer
class Records(FakeProbe):
    """A probe whose record, on each side, is what the test says: deaths, no footer, lost rows or no file."""

    def __init__(self, spy_dir: Path, how: Dict[str, Dict[str, Any]]) -> None:
        super().__init__(spy_dir)
        self.how = how

    def writes_record(self, path: str) -> bool:
        side = "base" if "cells_base" in path else "head"
        if side not in self.how:
            return True
        if self.how[side]:
            argv = self.calls[-1]
            write_record(Path(argv[argv.index("--cause-record") + 1]), **self.how[side])
        return False


def record_run(tmp_path: Path, spy_dir: Path, how: Dict[str, Dict[str, Any]], **settings: Any):
    ctx = make_ctx(tmp_path, Records(spy_dir, how), worlds=("w1",), seeds=(42,), **settings)
    return ctx, stage(spy_dir).run(ctx)


DEATHS = [death(1, killer={"eid": 9, "species": "wolf", "culture": "wild"}), death(2, cause="STARVATION"),
          death(3, killer={"eid": 8, "species": None, "culture": None}), death(4, cause="REMOVED", victim="wolf/wild")]


def test_the_table_lists_joint_rows_with_base_beside_head_and_its_sums_equal_the_readers(tmp_path, spy_dir):
    ctx, res = record_run(tmp_path, spy_dir, {"base": {"deaths": DEATHS}, "head": {"deaths": []}})
    text = "\n".join(res.tables)
    assert res.status == PASS and "measured: 2 of 2 cells" in text
    assert "| w1 | 42 | COMBAT | human/town | wolf/wild | 1 | 0 |" in text
    assert "| w1 | 42 | COMBAT | human/town | unknown | 1 | 0 |" in text
    assert "| w1 | 42 | STARVATION | human/town | none | 1 | 0 |" in text
    assert "| w1 | 42 | REMOVED (left alive, not a death) | wolf/wild | none | 1 | 0 |" in text
    assert "| w1 | 42 | total |  |  | 4 | 0 |" in text
    doc = json.loads((ctx.out / "cells" / "cells_base_w1_s42.json").read_text(encoding="utf-8"))
    record = next((ctx.out / "cause_record" / "cells_base_w1_s42").glob("*.jsonl"))
    reader = cell_probe._load_reader()
    theirs = reader.deaths(reader.load(str(record)))
    assert all(doc["cause_record"]["deaths"][k] == theirs[k] for k in ("total", "by_cause", "by_victim", "by_killer"))


def test_a_tally_that_does_not_add_up_is_a_stop(tmp_path, spy_dir):
    ctx, _ = record_run(tmp_path, spy_dir, {})
    path = ctx.out / "cells" / "cells_head_w1_s42.json"
    docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ctx.out / "cells").glob("cells_*.json")}
    docs[path.stem]["cause_record"]["deaths"]["rows"][0][3] += 1
    _, stops = death_table.build(docs, ["w1"], [42], True)
    assert stops and all("cells_head_w1_s42" in s for s in stops)


@pytest.mark.parametrize("broken,reason", [({"footer": False}, "footer"), ({"dropped": 1}, "drop"), ({}, "no record file")])
def test_a_bad_record_without_a_needing_spy_reads_not_measured_and_does_not_stop(tmp_path, spy_dir, broken, reason):
    _, res = record_run(tmp_path, spy_dir, {"base": broken})
    text = "\n".join(res.tables)
    assert res.status == PASS and res.stops == []
    assert "measured: 1 of 2 cells" in text and "| total |  |  | not measured | 1 |" in text
    assert "cells_base_w1_s42: NOT MEASURED: record missing or refused" in text and reason in text.lower()


def test_a_tree_without_the_record_reads_too_old_and_a_cell_that_did_not_run_says_so(tmp_path, spy_dir):
    ctx = make_ctx(tmp_path, Records(spy_dir, {"base": {}}), worlds=("w1",), seeds=(42,))
    (ctx.trees["base"] / "src" / "observability" / "cause_record.py").unlink()
    res = stage(spy_dir).run(ctx)
    assert res.status == PASS and "cells_base_w1_s42: not measured (tree too old)" in "\n".join(res.tables)
    lines, stops = death_table.build({}, ["w1"], [42], True)
    assert stops == [] and "measured: 0 of 2 cells" in lines and "- cells_head_w1_s42: not measured: cell did not run" in lines


def test_with_the_record_off_the_section_is_one_line(tmp_path, spy_dir):
    _, res = record_run(tmp_path, spy_dir, {}, cause_record=False)
    assert res.tables == [death_table.OFF_LINE]


def test_a_restart_fills_the_table_from_the_jsons_after_the_record_files_moved(tmp_path, spy_dir):
    ctx, first = record_run(tmp_path, spy_dir, {"base": {}})
    (ctx.out / "cause_record").rename(ctx.out / "moved_aside")
    again = FakeProbe(spy_dir)
    second = stage(spy_dir).run(Context(**{**ctx.__dict__, "process": again}))
    assert again.calls == [] and second.tables == first.tables


@pytest.mark.parametrize("record,required,expected", [
    ({"deaths": {}}, True, True), ({"error": "x"}, False, True), ({"error": "x"}, True, False), ({"file": "f"}, False, False), (None, False, False)])
def test_which_cell_jsons_a_restart_keeps(record, required, expected):
    doc = {} if record is None else {"cause_record": record}
    assert CellsStage._reusable(doc, True, required) is expected and CellsStage._reusable(doc, False, required) is True


def test_the_record_is_on_by_default_and_can_still_be_turned_off():
    assert config_mod.load().cause_record is True
    assert config_mod.parse(cfg_with(cause_record="off")).cause_record is False


# ------------------------------------------------------------------------------------------------------------------------- by-name importers (N7)
def fake_module(monkeypatch, name: str, **globals_: Any) -> ModuleType:
    module = ModuleType(name)
    module.__dict__.update(globals_)
    monkeypatch.setitem(sys.modules, name, module)
    return module


def patched(monkeypatch, spy_dir: Path, importer: str, exempt: str = "") -> Dict[str, Any]:
    def func() -> int:
        return 1

    owner = fake_module(monkeypatch, "src._kit_owner", func=func)
    if importer:
        fake_module(monkeypatch, importer, renamed=func)
    body = SPY_FILES["good_patch"].replace("good_patch", "named").replace("fake.mod.Thing.act", "src._kit_owner.func") + exempt
    (spy_dir / "named.py").write_text(body, encoding="utf-8")

    class Calls(FakeKernel):
        def tick_once(self) -> None:
            self.state.n += 1
            owner.func()

    doc = cell_probe.run_cell(Calls(), [spy_lib.load("named", spy_dir)], "w1", 42, 3, hasher, 1, None, lambda dotted: (owner, "func"))
    assert owner.func is func
    return doc


def test_a_module_that_imported_the_target_by_name_makes_the_spy_blind_even_in_an_exempt_world(tmp_path, spy_dir, monkeypatch):
    doc = patched(monkeypatch, spy_dir, "src._kit_importer", 'EXEMPT_WORLDS={"w1": "quiet"}\n')
    assert doc["exempt"] == [] and "src._kit_importer.renamed" in doc["blind"][0]["reason"]
    assert sys.modules["src._kit_importer"].renamed() == 1 and doc["spies"]["named"]["calls"] == {"src._kit_owner.func": 3}  # never rebound


def test_an_owner_only_function_and_a_holder_outside_src_pass(tmp_path, spy_dir, monkeypatch):
    assert patched(monkeypatch, spy_dir, "")["blind"] == []
    assert patched(monkeypatch, spy_dir, "srcfoo_kit")["blind"] == []


def test_a_class_method_target_is_not_scanned():
    assert cell_probe.by_name_importers(Thing, Thing.act) == []


# ------------------------------------------------------------------------------------------------------------------------------- probe set-up
def test_the_cell_environment_drops_an_inherited_record_directory_and_sets_off(monkeypatch, tmp_path):
    for key in (*cell_probe.CAUSE_ENV, *cell_probe.OFF_ENV):
        monkeypatch.setenv(key, "inherited")
    cell_probe.apply_settings(True, None)
    assert not any(k in os.environ for k in cell_probe.CAUSE_ENV) and os.environ["SIM_OBS_MODE"] == "inherited"
    cell_probe.apply_settings(False, tmp_path)
    assert os.environ["OBS_CAUSE_RECORD_DIR"] == str(tmp_path) and os.environ["SIM_OBS_MODE"] == os.environ["RPG_OBS_MODE"] == "OFF"
