"""Run independently of the factory. Only the verifier holds the test manifests."""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def suite(repo, logs, name, target):
    report = logs / (name + ".json")
    report.unlink(missing_ok=True)
    with (logs/(name + ".log")).open("wb") as stream:
        run = subprocess.run([sys.executable, "-B", str(HERE/"probe.py"),
                              str(target), str(report)], cwd=repo, stdout=stream,
                             stderr=subprocess.STDOUT,
                             env={**os.environ, "PYTHONPATH":str(repo/"src"),
                                  "PYTEST_DISABLE_PLUGIN_AUTOLOAD":"1", "PYTEST_ADDOPTS":""})
    if run.returncode not in (0, 1) or not report.exists():
        raise RuntimeError(f"{name}: pytest failed to run. See {stream.name}")
    nodes = json.loads(report.read_text())
    if not nodes or (run.returncode and not set(nodes.values()) & {"error","failed"}):
        raise RuntimeError(f"{name}: incomplete run")
    return nodes

def score(reg, feat, required, skipped, probes):
    if not required or not probes or set(reg) != set(required) | set(skipped):
        return 0.0
    if any(reg[n] != "passed" for n in required):
        return 0.0
    if any(reg[n] not in ("passed", "skipped") for n in skipped):
        return 0.0
    if set(feat) != set(probes):
        return 0.0
    return sum(feat[n] == "passed" for n in probes) / len(probes)

def verify(repo, logs):
    def load(key):
        return json.loads((HERE/(key+".json")).read_text())
    logs.mkdir(exist_ok=True, parents=True)
    reward = logs/"reward.txt"
    reward.unlink(missing_ok=True)
    base = (HERE/"base.txt").read_text().strip()
    if subprocess.run(["git","diff","--quiet",base,"--","tests","pyproject.toml"],cwd=repo).returncode:
        reward.write_text("0.0")
        return
    reg = suite(repo,logs,"regression",repo/"tests")
    feat = suite(repo,logs,"feature",HERE/"test_feature.py")
    value = score(reg,feat,load("pass_to_pass"),load("baseline_skips"),load("fail_to_pass"))
    reward.write_text(str(value))
    print(f"reward={value:.3f}")

if __name__ == "__main__":
    verify(Path.cwd(), Path("/logs/verifier"))
