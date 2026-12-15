"""Compile/t0 snapshot for 8a0: identity of the 3 gate worlds at s42, and the byte image of every certification/campaign body builder. No kernel run."""
import dataclasses, hashlib, json, os, sys
sys.path.insert(0, ".")
from src.core.state import AuthoritativeState
from src.certification.scenarios import PressureInjector, ArenaInjector, GameplayInjector
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository

def img(o):
    return json.dumps(dataclasses.asdict(o) if dataclasses.is_dataclass(o) else o, sort_keys=True, default=repr)

out = {"worlds": {}, "scenarios": {}}
for w in ("urban_political", "frontier_living_world", "crowded_frontier"):
    spec, ctx = WorldRepository(os.path.join("data", "worlds")).load_world_with_context(w)
    state, _ = WorldCompiler.compile(spec, 42, context=ctx)
    rows = sorted((e.id, int(e.identity.role), int(e.identity.faction)) for e in state.entities.values())
    out["worlds"][w] = {"identity_sha": hashlib.sha256(json.dumps(rows).encode()).hexdigest(), "bodies": len(rows),
                        "state_entities_sha": hashlib.sha256("".join(img(state.entities[k]) for k in sorted(state.entities)).encode()).hexdigest()}
base = AuthoritativeState(tick=0, seed=1, entities={})
cases = {"inject_entities": lambda: PressureInjector.inject_entities(base, 3)}
for n in ("build_team_battle", "build_progression_test", "build_mortality_test", "build_tactical_test", "build_social_test", "build_quest_battle", "build_regional_control_test"):
    cases[n] = (lambda n=n: getattr(ArenaInjector, n)(base))
for n in ("build_movement_test", "build_harvest_test", "build_integrated_loop"):
    cases[n] = (lambda n=n: getattr(GameplayInjector, n)(base))
for n, f in cases.items():
    try:
        s = f()
        out["scenarios"][n] = hashlib.sha256("".join(img(s.entities[k]) for k in sorted(s.entities)).encode()).hexdigest()
    except Exception as e:
        out["scenarios"][n] = "ERR " + type(e).__name__ + ": " + str(e)[:80]
print(json.dumps(out, indent=1, sort_keys=True))
