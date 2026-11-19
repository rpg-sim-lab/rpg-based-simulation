---
status: active
layer: world
authority: P1
audience: agent
artifact_type: report
ticket_id: TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
date: 2026-11-19
tags: []
---

# Births: baseline edits under codebase/ (for codebase-planner's ruling and the PR limits)

Branch rpg-ubuntu-wild-births-impl, local head add9f0624 (merged with main 025be2faf). Command: `git diff origin/main...add9f0624 -- codebase/`.
Stat: 3 files, 19 insertions, 19 deletions. Every row is a rename: the old row names `reproduction_humanoid` and the new row names `births`. Births replaced the humanoid reproduction path with BirthService (25f01b17d) and renamed the SystemCadence field `reproduction_humanoid` to `births`.
These edits need codebase-planner's explicit yes (lead-planner's rule: a net-zero swap still counts as a baseline change). They must be listed verbatim in the births PR limits.

## Verbatim diff (changed lines only)

```
--- a/codebase/baselines/mypy_baseline.txt
+++ b/codebase/baselines/mypy_baseline.txt
+src/config/profiles.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/config/profiles.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/config/profiles.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/config/profiles.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/config/profiles.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/config/profiles.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/config/profiles.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/config/profiles.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/apply.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/apply.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/domain/cognition.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/domain/cognition.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/pipeline.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/pipeline.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/policy.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/policy.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/town_resolution.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/town_resolution.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/engine/world_dynamics.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/engine/world_dynamics.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/perf/profiles.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/perf/profiles.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/strategy/role_model_phase.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/strategy/role_model_phase.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
+src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
-src/systems/strategic_systems/intelligence.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
+src/systems/strategic_systems/redirection.py:0: error: Missing named argument "births" for "SystemCadence"  [call-arg]
-src/systems/strategic_systems/redirection.py:0: error: Missing named argument "reproduction_humanoid" for "SystemCadence"  [call-arg]
--- a/codebase/structure/import_layers_baseline.txt
+++ b/codebase/structure/import_layers_baseline.txt
+src.engine.world_dynamics -> src.world.births
-src.engine.world_dynamics -> src.world.reproduction_humanoid
--- a/codebase/structure/importlinter.toml
+++ b/codebase/structure/importlinter.toml
+    "src.engine.world_dynamics -> src.world.births",
-    "src.engine.world_dynamics -> src.world.reproduction_humanoid",
```
