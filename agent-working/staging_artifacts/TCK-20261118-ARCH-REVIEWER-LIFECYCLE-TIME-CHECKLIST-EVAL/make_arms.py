"""Build the two arm files from the live agent file. A1 = A0 + the 8-item checklist, nothing else."""
import hashlib, pathlib, re
HERE = pathlib.Path(__file__).parent
LIVE = HERE.parents[2] / ".claude/agents/architecture-reviewer.md"
CHECKLIST = """### Lifecycle and time checklist (for each new or changed durable field, record or time-dependent gate)

1. Creation: who creates it, under what condition, and is creation idempotent across two consecutive passes?
2. Update: does an update merge or replace? What survives a replace (suppression, counters, timestamps)?
3. Exit: does every non-terminal state have a way out (expiry, completion, abandon)? What bounds how many can exist?
4. Clearing: is the value cleared or reset after a successful step, and is there a test of the value after success?
5. Writers and meaning: how many code paths write it, and does it carry exactly one meaning?
6. Clock: which clock does each reader use (raw tick, world_time, derived phase)? Do fixtures cover more than one phase?
7. Window: for a gate, bar or scenario with a time window, can the case under test occur inside it given current durations?
8. Layers: does a lower layer's give-up or reset reach the layer that re-chooses?

"""
text = LIVE.read_text()
body = text.split("---", 2)[2].lstrip("\n")          # drop the frontmatter: arms are appended to the system prompt
anchor = "### Mechanics Bible Compliance"
assert body.count(anchor) == 1
(HERE / "arm_A0.md").write_text(body)
(HERE / "arm_A1.md").write_text(body.replace(anchor, CHECKLIST + anchor))
for n in ("arm_A0.md", "arm_A1.md"):
    print(n, hashlib.sha256((HERE / n).read_bytes()).hexdigest()[:16])
print("live agent file sha256", hashlib.sha256(text.encode()).hexdigest()[:16])
