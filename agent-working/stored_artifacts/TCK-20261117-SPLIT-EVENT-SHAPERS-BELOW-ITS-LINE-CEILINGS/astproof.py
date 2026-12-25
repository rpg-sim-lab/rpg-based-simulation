import ast, pathlib, subprocess
"""Run from the repo root: python3 astproof.py [<base-ref>]. Every class and helper of the base module exists, unchanged, in the split modules."""
import sys

root = pathlib.Path(".").resolve()
BASE = sys.argv[1] if len(sys.argv) > 1 else "7aa3d1424"
RENAMED = {"_current_leads": "current_leads", "_current_projects": "current_projects"}
def defs(text):
    d = {}
    for n in ast.parse(text).body:
        if isinstance(n, (ast.Import, ast.ImportFrom)) or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)):
            continue
        k = getattr(n, "name", None) or ast.unparse(n.targets[0] if isinstance(n, ast.Assign) else n.target if isinstance(n, ast.AnnAssign) else n)
        assert k not in d, k
        d[k] = (ast.dump(n), ast.get_source_segment(text, n))
    return d
base = defs(subprocess.check_output(["git", "-C", str(root), "show", f"{BASE}:src/observability/event_shapers.py"], text=True))
new = {}
for p in [root / "src/observability/event_shapers.py", *sorted((root / "src/observability/shapers").glob("*.py"))]:
    for k, v in defs(p.read_text()).items():
        assert k not in new, ("duplicate", k)
        new[k] = v
for old, name in RENAMED.items():
    node, text = new.pop(name)
    new[old] = (node.replace(f"name='{name}'", f"name='{old}'"), text.replace(f"def {name}(", f"def {old}("))
print("base", len(base), "new", len(new), "added", sorted(set(new) - set(base)), "missing", sorted(set(base) - set(new)))
print("ast differs", [k for k in base if k in new and base[k][0] != new[k][0]])
print("source text differs", [k for k in base if k in new and base[k][1] != new[k][1]])
