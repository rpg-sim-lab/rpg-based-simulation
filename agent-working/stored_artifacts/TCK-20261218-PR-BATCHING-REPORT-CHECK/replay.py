"""AC2 replay (not product code): for each PR merged in the last N days, would the batching line flag it?
Read-only `gh api`. Uses the real track_of/is_game_code. Window: another no-code PR on the track merged <=24 h before."""
import json, subprocess, sys
from datetime import datetime, timedelta
sys.path.insert(0, ".")
from tools.gate_checks.post_close_check import is_game_code, track_of

def gh(path):
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))

def paged(path):
    out, page = [], 1
    while True:
        chunk = gh(f"{path}&per_page=100&page={page}")
        out += chunk
        if len(chunk) < 100 or page >= 6:
            return out
        page += 1

prs = [p for p in paged("repos/{owner}/{repo}/pulls?state=closed&sort=updated&direction=desc") if p.get("merged_at")]
ts = lambda p: datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00"))
newest = max(map(ts, prs)); cut = newest - timedelta(days=9)
info = {}
for p in sorted((p for p in prs if ts(p) >= cut), key=ts):
    names = [f["filename"] for f in paged(f"repos/{{owner}}/{{repo}}/pulls/{p['number']}/files?")]
    code = any(map(is_game_code, names))
    track = None if code else track_of(p["head"]["ref"], names)[0]
    info[p["number"]] = (p, code, track, "Standalone:" in (p.get("body") or ""))
print("| PR | merged | branch | game code | track | flagged | why |\n|---|---|---|---|---|---|---|")
for n, (p, code, track, standalone) in info.items():
    if code:
        res, why = "NA", "game code"
    elif standalone:
        res, why = "pass", "own Standalone:"
    elif track is None:
        res, why = "unknown", "no track"
    else:
        prior = [m for m, (q, c, t, s) in info.items() if m != n and not c and not s and t == track
                 and timedelta(0) <= ts(p) - ts(q) <= timedelta(hours=24)]
        res, why = ("flag", "prior no-code on " + track + ": " + ", ".join(f"#{m}" for m in prior)) if prior else ("pass", f"track {track}, none in 24 h before")
    print(f"| #{n} | {p['merged_at']} | {p['head']['ref']} | {code} | {track} | {res} | {why} |")
