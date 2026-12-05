"""Run pytest once and record final per-node outcomes, including teardown errors."""
import json
import sys
from pathlib import Path
import pytest

class Ledger:
    def __init__(self):
        self.nodes = {}

    def pytest_runtest_logreport(self, report):
        key = report.nodeid
        if report.failed:
            self.nodes[key] = "failed" if report.when == "call" else "error"
        elif report.skipped or report.when == "call":
            self.nodes.setdefault(key, report.outcome)

if __name__ == "__main__":
    book = Ledger()
    target, output = map(Path, sys.argv[1:])
    root = target.resolve().parent
    status = pytest.main(["-q", "--tb=short", "-p", "no:cacheprovider",
                          "--rootdir", str(root), str(target)], plugins=[book])
    Path(output).write_text(json.dumps(book.nodes, indent=2, sort_keys=True))
    sys.exit(int(status))
