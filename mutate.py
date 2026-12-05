"""Challenge each rich task with two behaviorally wrong but executable alternatives."""
from pathlib import Path
import tempfile
import subprocess
import shutil
import sys
import json
from verify import suite

FAULTS = {
    "convert_many": [
        ("eager", "islice(values, limit)", "islice(list(values), limit)"),
        ("context-loss", "self.convert(value, param, ctx)", "self.convert(value, None, None)")],
    "invoke_checked": [
        ("ignore-output", "contains not in result.output", "False"),
        ("always-zero", "result.exit_code != expected_exit_code", "result.exit_code != 0")],
    "write_bullets": [
        ("count-empty", "islice(filter(None, items), limit)", "islice(items, limit)"),
        ("lost-indent", "subsequent_indent=prefix + ", "subsequent_indent=")],
    "ancestor_at": [
        ("falsey-default", "return default", "return default or None"),
        ("off-by-one", "range(levels)", "range(levels + 1)")],
    "commands_with_prefix": [
        ("lowercase", "name.casefold().startswith", "name.lower().startswith"),
        ("early-limit", "names = self.list_commands(ctx)", "names = self.list_commands(ctx)[:limit]")],
}

def run(repo,tasks,logs):
    rows = []
    logs.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name,faults in FAULTS.items():
            task = tasks/name
            work = root/name
            shutil.copytree(repo/"src",work/"src",ignore=shutil.ignore_patterns("__pycache__"))
            patch = task/"solution/feature.patch"
            subprocess.run(["git","apply",str(patch)],cwd=work,check=True)
            path = work/patch.read_text().splitlines()[1].removeprefix("+++ b/")
            correct = path.read_text()
            probes = task/"tests/test_feature.py"
            control = suite(work,logs,name+"-control",probes)
            assert set(control.values()) == {"passed"}
            for label,old,new in faults:
                # Operate on the generated method only. Ignore similar text elsewhere.
                start = correct.index("    def "+name+"(")
                before, tail = correct[:start], correct[start:]
                assert old in tail
                changed = before + tail.replace(old,new,1)
                compile(changed,str(path),"exec")
                path.write_text(changed)
                nodes = suite(work,logs,name+"-"+label,probes)
                assert set(nodes)==set(control) and set(nodes.values()) <= {"passed","failed"}
                failed = [n for n in nodes if nodes[n]=="failed"]
                print(f"{name} / {label}: {len(failed)} of {len(nodes)} probes failed",flush=True)
                rows.append(dict(task=name,fault=label,failed=failed,tests=len(nodes),old=old,new=new))
    (logs/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    assert all(r["failed"] for r in rows), "A deliberately wrong implementation survived"

if __name__=="__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
