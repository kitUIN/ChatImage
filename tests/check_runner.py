"""Run the offline CI suite and reject missing mandatory checks."""
import sys
import unittest
from pathlib import Path


def mandatory_skips(result):
    blocked = []
    for test, reason in result.skipped:
        if sys.platform != "win32":
            if reason == "Windows file sharing" and test.id().startswith("test_runtime.Instances.test_state_"):
                continue
            if (reason == "requires Windows file ACLs" and test.id() ==
                    "test_server_jar_store.ServerJarStore.test_immutable_links_are_separate_from_updatable_source"):
                continue
        blocked.append((str(test), reason))
    return blocked


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    skipped = mandatory_skips(result)
    for test, reason in skipped:
        print(f"BLOCKED {test} — {reason}", file=sys.stderr)
    sys.exit(int(not result.testsRun or not result.wasSuccessful() or bool(skipped)))
