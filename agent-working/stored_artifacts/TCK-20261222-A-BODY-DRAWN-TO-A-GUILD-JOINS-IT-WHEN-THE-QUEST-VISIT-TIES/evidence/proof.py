"""proof.py REPO OLD NEW: src/**/*.py equal without docstrings (comments are not in the tree); every other file under src, data, config byte-equal."""
import ast, subprocess, sys
repo, old, new = sys.argv[1:4]
git = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True).stdout
def tree(ref):
    out = {}
    for line in git("ls-tree", "-r", "-z", ref, "--", "src", "data", "config").decode().split("\0"):
        if line:
            meta, path = line.split("\t", 1); mode, _t, sha = meta.split(); out[path] = (mode, sha)
    return out
def bare(source):
    t = ast.parse(source)
    for n in ast.walk(t):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            d = n.body[0]
            if isinstance(d, ast.Expr) and isinstance(d.value, ast.Constant) and isinstance(d.value.value, str):
                n.body = n.body[1:]
    return ast.dump(t)
if __name__ == "__main__":
    a, b = tree(old), tree(new)
    bad = [("added or removed", p) for p in sorted(a.keys() ^ b.keys())]; text = []
    for p in sorted(a.keys() & b.keys()):
        if a[p] == b[p]: continue
        same = a[p][0] == b[p][0] and p.startswith("src/") and p.endswith(".py") and bare(git("cat-file", "blob", a[p][1])) == bare(git("cat-file", "blob", b[p][1]))
        (text.append(p) if same else bad.append(("CHANGED", p)))
    print(f"{old} -> {new}: {len(a)} and {len(b)} files; {sum(p.startswith('src/') and p.endswith('.py') for p in b)} .py under src")
    print("docstring or comment only:", text); print("other differences:", bad)
    # control: the same comparison must catch one changed number
    p = "src/ai/goals/scorers.py"; s = git("cat-file", "blob", b[p][1]).decode(); assert s.count("utility=0.0") > 0
    caught = bare(s) != bare(s.replace("utility=0.0", "utility=0.1", 1)); print("control, one number changed in", p, "caught:", caught)
    ok = not bad and caught; print("RESULT:", "EQUAL" if ok else "NOT EQUAL"); sys.exit(not ok)
