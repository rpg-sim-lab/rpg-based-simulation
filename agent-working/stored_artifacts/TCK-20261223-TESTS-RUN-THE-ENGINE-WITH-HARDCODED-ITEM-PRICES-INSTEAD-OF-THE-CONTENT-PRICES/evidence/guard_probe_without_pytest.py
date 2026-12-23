# no pytest: load a conftest file, import src, install its item table as the fixture does, call the guard
import sys, importlib.util
sys.path.insert(0, ".")
spec = importlib.util.spec_from_file_location("root_conftest", sys.argv[1]); c = importlib.util.module_from_spec(spec); sys.modules["root_conftest"]=c; spec.loader.exec_module(c)
import tests.unit.core.test_item_table_is_the_content_table as g
c._restore_canonical_registry()
try:
    g.test_the_item_table_in_a_test_is_the_table_of_a_command_line_run(); print(sys.argv[1], "PASS")
except AssertionError as e: print(sys.argv[1], "FAIL", str(e)[:900])
print({n: len(g.ItemRegistry._items) for n in ["items"]}, len(c._SNAPSHOT.backup))
