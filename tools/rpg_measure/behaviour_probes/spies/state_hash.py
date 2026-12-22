"""The built-in ``state_hash`` spy: the canonical state hash every ``hash_every`` ticks. Always on; its final hash is the twin and AC2 comparison value."""
NAME = "state_hash"
KIND = "reader"
PATCH_TARGETS = ()
MIN_CALLS = 1
EXEMPT_WORLDS = {}
HASH_EVERY = 1  # the probe overrides this from --hash-every


class _Hooks:
    def __init__(self):
        self.every = HASH_EVERY
        self.rows = []

    def on_tick(self, ctx, tick):
        if tick % self.every == 0:
            self.rows.append([tick, ctx.hasher(ctx.kernel.state)])

    def on_call(self, ctx, target, args, kwargs, result):
        return None

    def on_end(self, ctx):
        return self.rows

    def records(self):
        return {"every": self.every, "hashes": self.rows}


def make_hooks():
    return _Hooks()
