import contextlib
import ctypes
import functools
import importlib.abc
import importlib.util
import inspect
import os
import shutil
import signal
import sys
from typing import Any, Dict, NamedTuple, Optional, Tuple

import pytest


class _SrcSnapshot(NamedTuple):
    """The canonical registry state the isolation fixtures restore, taken once, when src is first imported."""

    item_registry: Any  # src.core.items.ItemRegistry
    items: Dict[str, Any]
    resource_registry: Any
    resources: Dict[str, Any]
    registries_item_registry: Any  # src.core.registries.ItemRegistry, a distinct class from item_registry
    registries_items: Dict[str, Any]
    catalog: Tuple[Tuple[Any, str, Dict[str, Any]], ...]


_SNAPSHOT: Optional[_SrcSnapshot] = None
_SNAPSHOT_ERROR: Optional[BaseException] = None


def _take_src_snapshot() -> None:
    """Import src and capture the canonical registry state: what loading data/content leaves in each registry.

    Until TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT this ran when the conftest was imported, so every test run imported
    src. It now runs at the first import of ``src`` (see `_SnapshotBeforeFirstSrcImport`), which is still before any
    test module's own src code runs; a run that never imports src never imports it here.
    """
    global _SNAPSHOT
    # Importing src.core.registries loads data/content into every registry, as a command-line run does. The item table is
    # taken as that load left it: the content's prices and weights, and no item the content does not have.
    import src.core.registries  # noqa: F401
    from src.core.items import ItemRegistry

    # ResourceRegistry has the identical real-code hazard as ItemRegistry above:
    # src/runtime/bootstrap.py calls ResourceRegistry.bootstrap({}) (an empty dict) on the real
    # runtime bootstrap path. Any test that exercises it leaves ResourceRegistry empty for the rest
    # of the process (TCK-20260809-TEST-ISOLATION-RESOURCE-REGISTRY-RESET) -- capture the canonical
    # post-import state (full real catalog, populated by src.core.registries's own module-level
    # bootstrap above) so it can be restored the same way ItemRegistry already is.
    from src.core.registries import ResourceRegistry

    # src.core.registries.ItemRegistry is a SEPARATE, distinct class from src.core.items.ItemRegistry
    # imported above (confirmed via direct identity check: `src.core.items.ItemRegistry is not
    # src.core.registries.ItemRegistry`) -- _reset_item_registry below only ever resets the
    # src.core.items one. src/runtime/bootstrap.py also calls this OTHER ItemRegistry's own
    # .bootstrap({}) (empty dict) on the real runtime bootstrap path, the same hazard as
    # ResourceRegistry above, but with zero reset protection until now
    # (TCK-20260809-TEST-ISOLATION-ITEM-REGISTRY-STONE, found via test_registries.py::
    # test_referential_integrity failing under specific test-ordering combinations).
    from src.core.registries import ItemRegistry as RegistriesItemRegistry

    # EnemyRegistry / RecipeRegistry / ServiceRegistry / RegionRegistry have the same hazard as the
    # registries above: catalog-mode and content-mode tests (tests/unit/core/test_registry_*.py,
    # test_catalog_*.py, tests/unit/content/test_runtime_content_mode.py, ...) call their .bootstrap()
    # with the legacy 3-recipe set, or an empty/partial one, and nothing restored them. Later tests
    # then saw e.g. RecipeRegistry with 3 entries instead of the 46 the catalog bootstrap loads, which
    # failed 7 tests in tests/unit/domains/progression/ whenever they ran after any of those files.
    from src.core.registries import (
        EnemyRegistry,
        RecipeRegistry,
        RegionRegistry,
        ServiceRegistry,
    )

    catalog = tuple(
        (cls, attr, dict(getattr(cls, attr)))
        for cls, attr in (
            (EnemyRegistry, "_enemies"),
            (RecipeRegistry, "_recipes"),
            (ServiceRegistry, "_services"),
            (RegionRegistry, "_regions"),
        )
    )
    _SNAPSHOT = _SrcSnapshot(
        item_registry=ItemRegistry,
        items=dict(ItemRegistry._items),
        resource_registry=ResourceRegistry,
        resources=dict(ResourceRegistry._resources),
        registries_item_registry=RegistriesItemRegistry,
        registries_items=dict(RegistriesItemRegistry._items),
        catalog=catalog,
    )


class _SnapshotBeforeFirstSrcImport(importlib.abc.MetaPathFinder):
    """Take the canonical snapshot right after the ``src`` package itself is executed, then step aside.

    A test module imports src at its top, during collection and before any fixture runs, so the pre-bootstrap
    registry state can only be captured from an import hook. The hook hands the normal ``src`` spec back with the
    snapshot run after the package body, so the snapshot's own imports happen under the one real ``src`` module and
    whatever triggered the import (``src`` or ``src.anything``) goes on as normal. Importing inside ``find_spec``
    instead made Python execute ``src`` twice, leaving the already loaded subpackages unbound on the second module.
    """

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        if fullname != "src":
            return None
        if self in sys.meta_path:
            sys.meta_path.remove(self)
        spec = importlib.util.find_spec(fullname)
        if spec is None or spec.loader is None:
            return spec
        run_package = spec.loader.exec_module

        def run_package_then_snapshot(module: Any) -> None:
            global _SNAPSHOT_ERROR
            run_package(module)
            try:
                _take_src_snapshot()
            except Exception as exc:  # keep it, not raise: the guard fixture fails every later test with it
                _SNAPSHOT_ERROR = exc

        spec.loader.exec_module = run_package_then_snapshot
        return spec


_BLOCKED_SRC_IMPORTS: list[str] = []


class _BlockSrcImport(importlib.abc.MetaPathFinder):
    """Refuse every ``src`` import and remember it, so that a caught ImportError still fails the session.

    Set by the preflight runner, which runs tools tests outside the host queue on the promise that none reaches ``src``
    (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT). An environment variable, because the light launcher refuses ``-p``.
    """

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        if fullname != "src" and not fullname.startswith("src."):
            return None
        where = os.environ.get("PYTEST_CURRENT_TEST", "collection or session setup")
        _BLOCKED_SRC_IMPORTS.append(f"{fullname} during {where}")
        raise ImportError(f"import of {fullname} is blocked (RPG_BLOCK_SRC_IMPORT); run this test through the host queue")


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the session when a blocked ``src`` import was attempted, even if the test caught the error."""
    if _BLOCKED_SRC_IMPORTS and not exitstatus:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


def pytest_terminal_summary(terminalreporter: Any) -> None:
    """Name every blocked ``src`` import and the test that tried it."""
    for attempt in _BLOCKED_SRC_IMPORTS:
        terminalreporter.write_line(f"BLOCKED src import: {attempt}")


if os.environ.get("RPG_BLOCK_SRC_IMPORT"):
    if "src" in sys.modules:
        raise RuntimeError("RPG_BLOCK_SRC_IMPORT is set but src was already imported before tests/conftest.py")
    sys.meta_path.insert(0, _BlockSrcImport())
elif "src" in sys.modules:
    _take_src_snapshot()  # something already imported src (a plugin); the state is as it is
else:
    sys.meta_path.insert(0, _SnapshotBeforeFirstSrcImport())

try:
    import resource
except ImportError:
    resource = None

TAXONOMY_MARKERS = {
    "legacy_characterization",
    "v2_contract",
    "differential",
    "intentional_divergence",
    "regression",
    "certification"
}

def pytest_addoption(parser):
    parser.addoption(
        "--resource-budget",
        action="store",
        default="medium",
        choices=["off", "small", "medium", "large"],
        help="Enforce resource and time budgets on tests: small, medium, large, or off (default: medium)",
    )

# How often the time limit fires again after it has passed, until the test's call phase ends.
_TIME_LIMIT_REPEAT_SECONDS = 30


def timeout_handler(signum, frame):
    """Stop the test. `Failed` is not an `Exception`, so the engine's `except Exception` blocks cannot swallow it."""
    try:
        signal.alarm(_TIME_LIMIT_REPEAT_SECONDS)  # for a place that swallows even this
    except (ValueError, AttributeError):
        pass
    raise pytest.fail.Exception("Test execution exceeded the resource time limit.")

# RLIMIT_AS (below) counts reserved address space, and glibc reserves 64 MiB or more per malloc arena, one per busy thread:
# DuckDB's threads alone took the observability tests to the 4 GB cap. One arena for the test process, set at import
# because glibc reads MALLOC_ARENA_MAX only at process start.
_ARENA_MAX = 1
_M_ARENA_MAX = -8  # mallopt's parameter number (glibc malloc.h)


def _limit_malloc_arenas() -> bool:
    try:
        return ctypes.CDLL(None).mallopt(_M_ARENA_MAX, _ARENA_MAX) == 1
    except (OSError, AttributeError, TypeError):
        return False  # no mallopt here (macOS, Windows, musl): nothing to limit, the cap stands as it is


_ARENAS_LIMITED = _limit_malloc_arenas()


def pytest_runtest_setup(item):
    """
    Hook called before running every test to set strict resource and time limits.
    """
    # Profilers (e.g. Memray) inflate virtual address space — use --resource-budget off when profiling.
    budget = item.config.getoption("--resource-budget")
    if budget == "off":
        return

    # resource_budget_large: some tests (multi-trial, 500-1000 real-tick calibration
    # runs) cannot complete under any budget shorter than "large" regardless of the
    # CLI default — force it here rather than relying on callers to remember an
    # explicit --resource-budget large flag.
    # extra_slow is defined as ">60s" (pyproject.toml markers), so it gets the same treatment: CI's
    # slow job already passes --resource-budget large, and a bare local run would otherwise time
    # out at the medium 60 s budget (TCK-20261006-EXTRA-SLOW-TESTS-LOCAL-RESOURCE-BUDGET).
    if (
        item.get_closest_marker("resource_budget_large") is not None
        or item.get_closest_marker("extra_slow") is not None
    ):
        budget = "large"

    # Define limits based on selection
    if budget == "small":
        mem_limit = 1024 * 1024 * 1024  # 1 GB
        time_limit = 15                 # 15 seconds
    elif budget == "large":
        mem_limit = 8 * 1024 * 1024 * 1024  # 8 GB
        time_limit = 600                    # 600 seconds
    else:  # medium
        mem_limit = 4 * 1024 * 1024 * 1024  # 4 GB
        time_limit = 60                     # 60 seconds

    # 1. Enforce Memory Limits
    if resource is not None:
        try:
            # Lower only the SOFT limit. An unprivileged process can never raise a lowered hard limit, so setting both would
            # fix the first test's budget for every later test in the process (a large test after a medium one would keep 4 GB).
            hard = resource.getrlimit(resource.RLIMIT_AS)[1]
            soft_cap = mem_limit if hard == resource.RLIM_INFINITY else min(mem_limit, hard)
            resource.setrlimit(resource.RLIMIT_AS, (soft_cap, hard))
        except ValueError:
            pass

    # 2. Enforce Time Limits
    try:
        signal.signal(signal.SIGALRM, timeout_handler)
        signal.alarm(time_limit)
    except (ValueError, AttributeError):
        pass

def _stop_time_limit() -> None:
    try:
        signal.alarm(0)
    except (ValueError, AttributeError):
        pass


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    """The time limit ends with the call phase, so that its repeat never fires inside pytest's own reporting."""
    try:
        yield
    finally:
        _stop_time_limit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """A setup that the limit stopped has no call phase, so the repeat ends here, before the report is made."""
    if call.excinfo is not None:
        _stop_time_limit()
    yield


def pytest_runtest_teardown(item, nextitem):
    """
    Hook called after running every test to disable active timers.
    """
    _stop_time_limit()

def pytest_collection_modifyitems(config, items):
    """
    Enforces taxonomy markers for all tests in tests/parity/.
    Also enforces 'id' requirement for intentional_divergence.
    """
    errors = []
    
    for item in items:
        # Get relative path from project root
        rel_path = os.path.relpath(str(item.fspath), os.getcwd())
        
        # Only enforce for tests in tests/parity
        if rel_path.startswith("tests/parity"):
            item_markers = {m.name for m in item.iter_markers()}
            
            # 1. Check for at least one taxonomy marker
            if not (item_markers & TAXONOMY_MARKERS):
                errors.append(
                    f"Test '{item.nodeid}' in parity suite is missing a taxonomy marker. "
                    f"Must have one of: {', '.join(sorted(TAXONOMY_MARKERS))}"
                )
            
            # 2. Check for 'id' if intentional_divergence is used
            for marker in item.iter_markers(name="intentional_divergence"):
                if not marker.kwargs.get("id"):
                    errors.append(
                        f"Test '{item.nodeid}' is marked as 'intentional_divergence' but is missing an 'id' argument."
                    )
    
    if errors:
        # We raise a UsageError during collection to stop the run early
        # and provide a clear list of all non-compliant tests.
        raise pytest.UsageError("\n" + "\n".join(errors))


def _src_isolation_is_off() -> bool:
    return "src" in sys.modules and _SNAPSHOT is None


def _fail_if_src_isolation_is_off(where: str) -> None:
    if _src_isolation_is_off():
        pytest.fail(
            f"{where}: src is imported but the canonical registry snapshot was never taken, so the registry reset fixtures "
            f"do nothing and test isolation is off for the rest of this run. The snapshot failed with: {_SNAPSHOT_ERROR!r}",
            pytrace=False,
        )


@pytest.fixture(autouse=True)
def _src_snapshot_guard():
    """Fail loudly, never silently run without registry isolation (TCK-20261221-ROOT-CONFTEST-LAZY-SRC-IMPORT)."""
    _fail_if_src_isolation_is_off("before the test")
    yield
    _fail_if_src_isolation_is_off("after the test")


def _restore_canonical_registry() -> None:
    """Restore ItemRegistry to the canonical test state; nothing to do while src has not been imported."""
    snap = _SNAPSHOT
    if snap is not None:
        snap.item_registry._items = dict(snap.items)


@pytest.fixture(autouse=True)
def _reset_item_registry():
    """Restore ItemRegistry to the game's item table (data/content) before and after each test.

    A test that needs an item the content does not have declares it itself, in a function-scoped fixture.
    `ItemRegistry.bootstrap({})` leaves an empty table, in a test as in the game; this fixture undoes that after the test.
    """
    _restore_canonical_registry()
    yield
    _restore_canonical_registry()


def _restore_resource_registry() -> None:
    snap = _SNAPSHOT
    if snap is not None:
        snap.resource_registry._resources = dict(snap.resources)


@pytest.fixture(autouse=True)
def _reset_resource_registry():
    """Restore ResourceRegistry to canonical test state before and after each test.

    src/runtime/bootstrap.py calls ResourceRegistry.bootstrap({}) on the real runtime
    bootstrap path -- any test exercising it left ResourceRegistry empty for the rest of the
    process, silently failing resource-kind lookups (e.g. ResourceOpportunityProvider) in
    unrelated later tests (TCK-20260809-TEST-ISOLATION-RESOURCE-REGISTRY-RESET).
    """
    _restore_resource_registry()
    yield
    _restore_resource_registry()


def _restore_registries_item_registry() -> None:
    snap = _SNAPSHOT
    if snap is not None:
        snap.registries_item_registry._items = dict(snap.registries_items)


@pytest.fixture(autouse=True)
def _reset_registries_item_registry():
    """Restore src.core.registries.ItemRegistry to canonical test state before/after each test.

    A separate, distinct class from src.core.items.ItemRegistry (which _reset_item_registry
    above already protects) -- src/runtime/bootstrap.py also calls this ItemRegistry's own
    .bootstrap({}) (empty dict) on the real runtime bootstrap path, the same hazard as
    ResourceRegistry above, previously with zero reset protection
    (TCK-20260809-TEST-ISOLATION-ITEM-REGISTRY-STONE).
    """
    _restore_registries_item_registry()
    yield
    _restore_registries_item_registry()


def _restore_catalog_registries() -> None:
    snap = _SNAPSHOT
    if snap is not None:
        for cls, attr, canonical in snap.catalog:
            setattr(cls, attr, dict(canonical))


@pytest.fixture(autouse=True)
def _reset_catalog_registries():
    """Restore Enemy/Recipe/Service/Region registries to canonical test state before/after each test.

    Same pattern as the item and resource registry fixtures above; see `_take_src_snapshot` for the leak this closes.
    """
    _restore_catalog_registries()
    yield
    _restore_catalog_registries()


class _AfterFirstKernelImport(importlib.abc.MetaPathFinder):
    """Run `install` right after the body of ``src.engine.kernel`` has executed, once, then step aside."""

    def __init__(self, install: Any) -> None:
        self._install = install

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        if fullname != "src.engine.kernel" or self not in sys.meta_path:
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(fullname)
        if spec is None or spec.loader is None:
            return spec
        run_module = spec.loader.exec_module

        def run_module_then_install(module: Any) -> None:
            run_module(module)
            self._install(module)

        spec.loader.exec_module = run_module_then_install
        return spec


class _RunOutput:
    """Where a Kernel's run output goes while tests run: one process-wide state, set by the fixtures below."""

    bases: list = []  # redirect folders, the innermost scope last; empty = no redirect (collection, or outside a test session)
    opted_out = False  # the running test is marked real_data_runs
    redirect = False  # the last kernel drew its own run id, or a mocked rng did: a default repository goes to bases[-1]
    building = False  # inside Kernel.__init__


def _redirect_run_output(kernel_module: Any) -> None:
    """Patch, once per process, so that the run output of a Kernel on a default run id goes to the current redirect folder."""
    from unittest.mock import NonCallableMock

    from src.observability.reporting import artifact_repository as repo_module

    original_new_run_id = kernel_module.new_run_id
    original_kernel_init = kernel_module.Kernel.__init__
    original_repo_init = repo_module.RunArtifactRepository.__init__
    default_base = original_repo_init.__defaults__[0] if original_repo_init.__defaults__ else "data/runs"
    kernel_signature = inspect.signature(original_kernel_init)

    def new_run_id(rng):
        if isinstance(rng, NonCallableMock):
            _RunOutput.redirect = True
        elif not _RunOutput.building:
            _RunOutput.redirect = False
        return original_new_run_id(rng)

    @functools.wraps(original_kernel_init)
    def kernel_init(self, *args, **kwargs):
        _RunOutput.redirect = kernel_signature.bind_partial(self, *args, **kwargs).arguments.get("run_id") is None
        _RunOutput.building = True
        try:
            original_kernel_init(self, *args, **kwargs)
        finally:
            _RunOutput.building = False

    def repo_init(self, base_dir: str = default_base):
        if base_dir == default_base and _RunOutput.redirect and _RunOutput.bases and not _RunOutput.opted_out:
            base_dir = _RunOutput.bases[-1]
        original_repo_init(self, base_dir)

    kernel_module.new_run_id = new_run_id
    kernel_module.Kernel.__init__ = kernel_init
    repo_module.RunArtifactRepository.__init__ = repo_init


if "src.engine.kernel" in sys.modules:
    _redirect_run_output(sys.modules["src.engine.kernel"])
else:
    sys.meta_path.insert(0, _AfterFirstKernelImport(_redirect_run_output))


@contextlib.contextmanager
def _run_output_folder(path: Any):
    """Make `path` the redirect folder, and remove it with everything a kernel wrote there when the scope ends."""
    _RunOutput.bases.append(str(path))
    try:
        yield
    finally:
        _RunOutput.bases.pop()
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture(scope="session", autouse=True)
def _session_kernel_output_goes_to_tmp_path(tmp_path_factory):
    with _run_output_folder(tmp_path_factory.mktemp("data_runs")):
        yield


@pytest.fixture(scope="module", autouse=True)
def _module_kernel_output_goes_to_tmp_path(_session_kernel_output_goes_to_tmp_path, tmp_path_factory):
    """Covers kernels built by module-scoped fixtures, which are set up before any per-test fixture."""
    with _run_output_folder(tmp_path_factory.mktemp("module_runs")):
        yield


@pytest.fixture(autouse=True)
def _kernel_output_goes_to_tmp_path(request, tmp_path):
    """A Kernel that draws its own run id (run_id not given) writes its run output under tmp_path, never into the real data/runs.

    Such a kernel used to leave one run folder per test in the working copy. A kernel with an explicit run_id and a repository that names
    its own base_dir keep their behaviour, and a test that deliberately checks data/runs opts out with ``@pytest.mark.real_data_runs``.
    Not covered: a kernel in a subprocess, and one with observability off."""
    _RunOutput.opted_out = request.node.get_closest_marker("real_data_runs") is not None
    _RunOutput.redirect = False
    with _run_output_folder(tmp_path / "data_runs"):
        yield
    _RunOutput.opted_out = False


@pytest.fixture(scope="module")
def blows_land_at_once():
    """Every swing lasts one tick, so a blow lands in the tick it starts: for a file that does not ask about a swing's time.

    A file asks for it with `pytest.mark.usefixtures("blows_land_at_once")` in its `pytestmark`. Module scope, so that it also
    holds while the file's module-scoped fixtures run their kernels (a mark's fixtures are set up before a test's arguments).
    """
    from tests.helpers.swing import one_tick_swings  # here: this conftest must not import src

    with one_tick_swings():
        yield


@pytest.fixture(autouse=True)
def _no_gate_verdict_recording(monkeypatch):
    """Keep gate CLIs from appending to the real agent-monitoring data root during tests
    (TCK-20261006-GATE-VERDICT-RECORD-AND-HAND-SITES). A test of the recorder itself deletes this env var."""
    monkeypatch.setenv("GATE_VERDICT_NO_RECORD", "1")


@pytest.fixture(scope="session", autouse=True)
def _observability_worker_thread_sentinel():
    """Session-scoped sentinel that fails the suite if QueueDrainWorker threads accumulate.

    Counts active drain-worker threads at session start and end. Fails only if the
    count grew — pre-existing workers (before > 0) are tolerated so isolated runs
    against a warm process are not penalised.
    """
    from tests.tools.memory_probe import count_drain_workers
    before = count_drain_workers()
    yield
    after = count_drain_workers()
    leaked = after - before
    if leaked > 0:
        pytest.fail(
            f"QueueDrainWorker thread leak detected: {leaked} thread(s) remained after test session "
            f"(before={before}, after={after}). "
            "A test created a QueueDrainWorker without calling shutdown(). "
            "Check tests that create Kernel or EventRecorder instances."
        )
