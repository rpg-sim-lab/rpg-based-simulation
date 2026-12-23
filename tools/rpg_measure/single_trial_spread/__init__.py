"""One-off measurement kit for SINGLE-TRIAL-200T AC2: how far do the grade-anchor runs spread when only the runtime seed changes.

Evidence-branch kit (``evidence/single-trial-spread-kit``): never part of a main PR. The modules are flat (siblings import each other by module name) because the run
driver runs them from a scratch tree that does not contain this directory. Nothing here edits ``tools/calibrate_simq.py``: the perturbation is a patch installed in the
child process only (``perturb.install``).

Positive control signals: the engine fingerprint, the pillar vector and the canon dump. The engine fingerprint (``state.fingerprint()["state_hash"]``) is a light one: it does not
see social memory, bond contents, biology or cognition memory (TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY). A seed-copy mask on the dump was asked
for and then dropped by agreement with the lead (2026-12-08): those paths are compile-time values equal to the anchor, identical for every k, so masking could only hide real
differences.
"""
