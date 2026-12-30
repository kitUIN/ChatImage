"""Run the offline CI suite and reject missing mandatory checks."""
import sys
import unittest
from pathlib import Path


def mandatory_skips(result):
    return [(str(test), reason) for test, reason in result.skipped
            if not (sys.platform != "win32" and reason == "Windows file sharing"
                    and test.id().startswith("test_runtime.Instances.test_state_"))]


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    skipped = mandatory_skips(result)
    for test, reason in skipped:
        print(f"BLOCKED {test} — {reason}", file=sys.stderr)
    sys.exit(int(not result.testsRun or not result.wasSuccessful() or bool(skipped)))
