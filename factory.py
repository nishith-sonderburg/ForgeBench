"""Generate five tasks from a clean local Click clone and observed pytest nodes."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import textwrap
import tempfile

from operators import BASE, URL, RULES
from policy import compose
from relations import instantiate
from verify import suite

HERE = Path(__file__).resolve().parent

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(value, str):
        value = json.dumps(value, indent=2, sort_keys=True) + "\n"
    path.write_text(value, encoding="utf-8", newline="\n")
    if path.suffix == ".sh":
        path.chmod(0o755)

def candidates(repo):
    """Index the actual classes, check anchors, and veto name collisions."""
    classes, defined = {}, set()
    for path in sorted((repo/"src/click").rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        defined.update(n.name for n in ast.walk(tree)
                       if isinstance(n, (ast.FunctionDef,ast.AsyncFunctionDef)))
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                for child in node.body:
                    if isinstance(child,ast.FunctionDef):
                        classes[path.stem,node.name,child.name] = path,source,node,child
    for bit, (module,cls,anchor,method,*pieces) in enumerate(RULES):
        key = module,cls,anchor
        if key in classes and method not in defined:
            yield bit, method, pieces, classes[key]

def build(repo, out, logs, mask):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()
    if git("rev-parse","HEAD") != BASE or git("status","--porcelain"):
        raise ValueError("Expected a clean Click 8.5.1 checkout at " + BASE)
    matches = list(candidates(repo))
    if len(matches) != 5:
        raise ValueError("Missing anchors or upstream feature collision")
    print("Baseline:", BASE, flush=True)
    logs.mkdir(exist_ok=True,parents=True)
    reg = suite(repo,logs,"baseline",repo/"tests")
    passed = [n for n,v in reg.items() if v == "passed"]
    skipped = [n for n,v in reg.items() if v == "skipped"]
    if not passed or len(reg) != len(passed)+len(skipped):
        raise ValueError("Baseline failed. See baseline.log")
    print(f"Baseline: {len(passed)} pass, {len(skipped)} skip", flush=True)
    manifest = []
    for bit, method, pieces, (path, source, cls, anchor) in matches:
        rich = bool(mask & (1 << bit))
        contract, impl, tests = compose(method,*pieces) if rich else pieces
        tests += instantiate(cls, method)
        relative = path.relative_to(repo).as_posix()
        lines = source.splitlines(keepends=True)
        i = cls.end_lineno
        changed = "".join(lines[:i])+"\n"+textwrap.indent(impl,"    ")+"\n"+"".join(lines[i:])
        compile(changed,relative,"exec")
        patch = "".join(difflib.unified_diff(lines,changed.splitlines(True),"a/"+relative,"b/"+relative))
        task = out/method
        write(task/"instruction.md",f"# Extend {cls.name} in Click\n\n{contract}\n\nWork in /app. Preserve existing behavior. Do not modify tests or test configuration.\n")
        write(task/"solution/feature.patch",patch)
        write(task/"solution/solve.sh","#!/bin/bash\nset -eu\ncd /app\ngit apply /solution/feature.patch\n")
        write(task/"tests/test_feature.py",tests)
        feat = suite(repo,logs,method,task/"tests/test_feature.py")
        if set(feat.values()) != {"failed"}:
            raise ValueError("Invalid fail-to-pass suite: "+method)
        write(task/"tests/fail_to_pass.json",list(feat))
        write(task/"tests/pass_to_pass.json",passed)
        write(task/"tests/baseline_skips.json",skipped)
        write(task/"tests/base.txt",BASE+"\n")
        write(task/"tests/test.sh","#!/bin/bash\nset -eu\ncd /app\npython /tests/verify.py\n")
        for name in ("verify.py","probe.py"):
            write(task/"tests"/name,(HERE/name).read_text())
        write(task/"environment/Dockerfile",(HERE/"Dockerfile").read_text())
        write(task/"task.toml",f'''schema_version = "1.4"
[metadata]
repository = "{URL}"
base_commit = "{BASE}"
license = "BSD-3-Clause"
category = "software-engineering"
tags = ["python", "click", "feature-development"]
[verifier]
timeout_sec = 300.0
[agent]
timeout_sec = 600.0
[environment]
build_timeout_sec = 600.0
network_mode = "no-network"
cpus = 2
memory_mb = 2048
storage_mb = 4096
''')
        record = dict(task=method, anchor=f"{relative}:{anchor.lineno} {cls.name}.{anchor.name}",
                      feature=cls.name+"."+method, policy=rich, base_commit=BASE,
                      probes=len(feat), regressions=len(passed), skips=len(skipped),
                      patch_sha256=hashlib.sha256(patch.encode()).hexdigest())
        manifest.append(record)
        print(f"{record['anchor']} -> {method} | {len(feat)} failing probes",flush=True)
    write(out/"manifest.json",manifest)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("/app"))
    p.add_argument("--output",type=Path,default=Path("generated"))
    p.add_argument("--logs",type=Path,default=Path("evidence/generation"))
    p.add_argument("--mask",type=int,choices=range(32),default=31)
    a = p.parse_args()
    if a.output.exists():
        p.error("Output already exists. Choose a new directory.")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        out = Path(tmp).resolve()/"batch"
        build(a.repo.resolve(),out,a.logs.resolve(),a.mask)
        out.rename(a.output)
