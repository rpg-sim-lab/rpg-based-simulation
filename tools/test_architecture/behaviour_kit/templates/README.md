# Host job template

`python -m tools.test_architecture.behaviour_kit job --base <sha> --head <sha> --kit-head <sha> --stages static,tests [--roots tests/unit/a,tests/unit/b] --out-dir <dir> --repo <checkout> --python <interpreter> --host-gate <busy_gate script>` writes `<dir>/kit.sh` and `<dir>/params.json` from `host_job.sh.tmpl`. The host paths may come from `BEHAVIOUR_KIT_REPO`, `BEHAVIOUR_KIT_PYTHON` and `BEHAVIOUR_KIT_HOST_GATE`; they live in `params.json` only, never in the tracked template.

Names: `base` and `head` are the change under test. `kit_head` is the kit code that runs; the queue's `HEAD_WANT`, when set, must equal it or the job exits 76.

The template holds every guard once: the `HEAD_WANT` check, a detached worktree with a trap removal, a stages config built with yaml and then re-loaded through `config.load` with its `stages` compared to the request in order, the qid snippet, the busy gate before the kit, `/usr/bin/time -v`, `python -B`, and the `kit_rc=` and `HOST JOB ENDED rc=` lines.

## Reviewing a rendered kit

1. The first lines of `kit.sh` print the template sha256 and the params sha256. The template sha must equal the sha of `host_job.sh.tmpl` on main.
2. Read `params.json` (the change under test, the kit head, the stages, the roots, the host paths).
3. Run `python -m tools.test_architecture.behaviour_kit job --check <dir>`. It names the template it compared against and the HEAD of the tree it ran from, and exits 1 with a diff on any hand edit of `kit.sh`, an edited `params.json`, or a template that changed since the render. Exit 2 = a missing or unreadable file.
