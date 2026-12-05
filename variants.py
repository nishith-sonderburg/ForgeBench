"""Verify that removing the optional policies changes all five contracts and patches."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import shutil
import subprocess
from factory import build
from verify import suite

def check(repo,rich,logs):
    results = []
    with TemporaryDirectory() as tmp:
        alt = Path(tmp)/"alternate"
        build(repo,alt,logs,0)
        for item in json.loads((alt/"manifest.json").read_text()):
            name = item["task"]
            for file in ("instruction.md","solution/feature.patch","tests/fail_to_pass.json"):
                assert (alt/name/file).read_bytes() != (rich/name/file).read_bytes()
            work = Path(tmp)/name
            shutil.copytree(repo/"src",work/"src",ignore=shutil.ignore_patterns("__pycache__"))
            subprocess.run(["git","apply",str(alt/name/"solution/feature.patch")],cwd=work,check=True)
            control = suite(work,logs,name+"-control",alt/name/"tests/test_feature.py")
            assert set(control.values())=={"passed"}
            results.append(dict(task=name,probes=len(control),patch_sha256=item["patch_sha256"]))
    (logs/"variants.json").write_text(json.dumps(results,indent=2))

if __name__ == "__main__":
    check(*(Path(s).resolve() for s in sys.argv[1:]))
