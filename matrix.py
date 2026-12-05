"""Run actual Harbor trials. Require complete node-level evidence in addition to reward."""
from pathlib import Path
import json
import subprocess
import sys
import shutil
import time
import importlib.metadata

def run(tasks, evidence, jobs):
    assert importlib.metadata.version("harbor").startswith("0.25.")
    rows = []
    for item in json.loads((tasks/"manifest.json").read_text()):
        name = item["task"]
        for agent, expected in (("nop",0.0),("oracle",1.0)):
            env = jobs/name/agent
            if env.exists():
                raise RuntimeError("Use fresh job paths")
            start = time.monotonic()
            subprocess.run(["harbor","run","-p",str(tasks/name),"-a",agent,"-k","1",
                            "-o",str(env),"--no-delete","-y"],check=True)
            rewards = list(env.rglob("reward.txt"))
            if len(rewards) != 1:
                for p in env.rglob("exception.txt"):
                    print(p.read_text()[-2000:])
                raise RuntimeError(f"{name}/{agent}: missing or ambiguous reward")
            logs = rewards[0].parent
            output = evidence/name/agent
            output.mkdir(parents=True,exist_ok=True)
            for filename in ("regression.log","feature.log","reward.txt","feature.json","regression.json"):
                shutil.copy(logs/filename,output/filename)
            result = json.loads((logs.parent/"result.json").read_text())
            fields = ("id","task_name","task_checksum","started_at","finished_at","verifier_result","exception_info")
            (output/"trial.json").write_text(json.dumps({k:result[k] for k in fields if k in result},indent=2))
            reward = result["verifier_result"]["rewards"]["reward"]
            assert not result.get("exception_info") and reward == float(rewards[0].read_text())
            reg = json.loads((logs/"regression.json").read_text())
            feat = json.loads((logs/"feature.json").read_text())
            tests = tasks/name/"tests"
            def manifest(key):
                return set(json.loads((tests/(key+".json")).read_text()))
            assert set(reg)==manifest("pass_to_pass")|manifest("baseline_skips")
            assert all(reg[k]=="passed" for k in manifest("pass_to_pass"))
            assert set(reg.values()) <= {"passed","skipped"}
            assert set(feat)==manifest("fail_to_pass")
            assert set(feat.values())==({"passed"} if expected else {"failed"}), (name,feat)
            assert reward==expected
            row = dict(task=name,agent=agent,reward=reward,probes=len(feat),
                       passed=sum(v=="passed" for v in reg.values()),
                       skipped=sum(v=="skipped" for v in reg.values()),
                       seconds=round(time.monotonic()-start,2),trial=str(logs.parent.name))
            rows.append(row)
            print("TRIAL",row,flush=True)
            (evidence/"matrix.json").write_text(json.dumps(rows,indent=2)+"\n")

if __name__ == "__main__":
    run(*map(Path,sys.argv[1:]))
