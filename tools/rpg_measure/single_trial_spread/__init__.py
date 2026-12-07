"""One-off measurement kit for SINGLE-TRIAL-200T AC2: how far do the grade-anchor runs spread when only the runtime seed changes.

Evidence-branch kit (``evidence/single-trial-spread-kit``): never part of a main PR. The modules are flat (siblings import each other by module name) because the run
driver runs them from a scratch tree that does not contain this directory. Nothing here edits ``tools/calibrate_simq.py``: the perturbation is a patch installed in the
child process only (``perturb.install``).
"""
