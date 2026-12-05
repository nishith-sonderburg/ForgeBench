# ForgeBench

**Innodata AI Hackathon 2026 · Coding Task Factory · Nishith Jambhulkar (solo)**

[Watch the walkthrough and inspect each task](https://nishith-sonderburg.github.io/ForgeBench/) · [Recorded run](https://github.com/nishith-sonderburg/ForgeBench/actions/runs/47495830952) · [Independent replay against published files](https://github.com/nishith-sonderburg/ForgeBench/actions/runs/47496381112)

What should happen when a command converts the first two values of a stream? Both a lazy converter and an eager copy can return the right tuple. Only one leaves the next value available. [This test](tasks/convert_many/tests/test_feature.py) checks the next read. [This log](evidence/mutations/convert_many-eager.log) shows the eager copy failing precisely that check.

ForgeBench generates feature requests, reference patches and executable tests for [Click 8.5.1](https://github.com/pallets/click/tree/cf19179e8e2fd54c601378cec9e0d21bb12b6fb1). Each task starts independently from the same clean Git commit. Generation uses a finite library of behavior rules and takes no model credentials.

## Results

| New API | What changes | Feature cases | Nop reward | Oracle reward | Faults detected |
|---|---|---:|---:|---:|---:|
| [ParamType.convert_many](tasks/convert_many) | Convert bounded streams without losing context | 13 | 0 | 1 | 2/2 |
| [CliRunner.invoke_checked](tasks/invoke_checked) | Check exit status and captured text | 8 | 0 | 1 | 2/2 |
| [HelpFormatter.write_bullets](tasks/write_bullets) | Wrap text and count only visible items | 12 | 0 | 1 | 2/2 |
| [Context.ancestor_at](tasks/ancestor_at) | Traverse parents with an identity-preserving fallback | 10 | 0 | 1 | 2/2 |
| [Group.commands_with_prefix](tasks/commands_with_prefix) | Match Unicode names before applying a limit | 12 | 0 | 1 | 2/2 |

All 55 cases failed on the untouched checkout and passed with the corresponding patch. Each trial kept **2,434 existing cases passing**. Click's default configuration also reported 24 skips, 1 expected failure and 31,000 deselected stress cases. The verifier groups the expected failure with skips and records all 25 IDs separately. No additional tests were deselected. See the [baseline log](evidence/generation/baseline.log).

Ten sequential Harbor invocations took 267.03 seconds total on the recorded GitHub-hosted Linux runner. This includes trial startup and excludes initial setup, generation and mutation checks. Times depend on image caching and hardware. These results measure task validity only. No coding model ran.

## Reproduce the full experiment

**Hosted run.** Fork the repository, enable Actions and run **Click task validation** from the Actions tab. It compares two fresh generations with each other and with the committed packages, checks faulty and alternate patches, and runs Harbor. Download the `benchmark` workflow artifact for the generated packages and evidence.

**Local run.** Use a Linux host or WSL2 shell with Git, Python 3.12 and an active Docker daemon with Compose v2. Setup and image builds require internet access. The verifier and feature tests run offline. Start with a fresh output directory. The script deliberately refuses to reuse a task or job directory.

```bash
git clone https://github.com/nishith-sonderburg/ForgeBench.git
cd ForgeBench
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install harbor==0.25.0
harbor --version
docker compose version
python -m unittest test_factory
docker build -t fb-click - < Dockerfile
mkdir run

# /app is a clean local Git checkout inside the image.
fb() {
  docker run --rm --network none -v "$PWD:/factory:ro" -v "$PWD/run:/out" \
    fb-click python "$@"
}
fb /factory/factory.py --repo /app --output /out/generated --logs /out/evidence/generation
fb /factory/factory.py --repo /app --output /out/repeated --logs /out/evidence/generation
diff -ru run/generated run/repeated
diff -ru tasks run/generated
fb /factory/mutate.py /app /out/generated /out/evidence/mutations
fb /factory/variants.py /app /out/generated /out/evidence/variants
# Put the trial logs in a separate host-owned directory.
python matrix.py run/generated run/trials run/jobs
```

To inspect a single published task without regeneration, activate the environment above and run both commands.

```bash
harbor run -p tasks/convert_many -a nop -k 1 -o jobs/nop --no-delete -y
harbor run -p tasks/convert_many -a oracle -k 1 -o jobs/oracle --no-delete -y
```

Harbor retains environments with these flags. Use a disposable runner or remove only the containers associated with these trials when finished. Keep the reference files away from the evaluated agent.

**Existing local clone.** With Git, less, Python 3.12, pytest 8.4.2 and an editable Click install at the pinned commit, run `python factory.py --repo /path/to/click --output generated --logs run/generation`. Keep output outside the clone. Use the Docker path above to match platform-specific skip IDs. The image tag and transitive dependencies are not immutable. Byte equality is checked on every run.

## How generation works

1. The factory checks Git HEAD and working tree status. It indexes class methods from the checkout's Python syntax trees, matches required anchors and vetoes new method names already defined in the source. The baseline suite supplies real passing and skipped node IDs. We also checked the five names against upstream main at `08b803cf32ceb2ae6a772c62d5da42757a897d44`. This checks name collisions only.
2. [Operators](operators.py) define reusable feature families and behavioral examples. [Policies](policy.py) transform method signatures and bodies and extend the instructions and tests. [Relations](relations.py) derive inputs from neighboring public method names using stable hash ordering. Some checks compare results against existing Click APIs.
3. The factory locates insertion points in the actual source, compiles the result, writes unified patches and runs the new tests on unmodified Click. Every new case must fail in the test body. It records expanded node IDs, source anchors and SHA-256 patch hashes. It publishes the batch from a temporary directory only after all five tasks pass these checks.
4. [Harbor](matrix.py) runs separate nop and oracle trials. The task image contains only the baseline. Harbor supplies the solution to the oracle and tests to the verifier. [Verification](verify.py) requires exact node membership. Changed tracked tests or configuration, missing cases and regressions earn zero. Otherwise, the reward is the share of passing feature cases. A pytest startup or collection crash produces no valid score. The matrix checks test outcomes as well as rewards.

### Vary the work

The default `--mask 31` enables all five optional rules. Bits 0 through 4 follow the table order above. For example, `--mask 1` enables only the conversion limit. The 32 batch settings combine ten contracts across five predefined families. They do not represent 32 independent families. [Mask zero](evidence/variants/variants.json) also ran against original and patched code in Docker with feature tests. Only the default batch has the full Harbor matrix. To extend the factory, add a matched operator, a policy, related examples and faulty edits, then adjust the batch-size guard and bit range.

## Audit trail and limits

- [Manifest](tasks/manifest.json) and [replay result](evidence/replay.txt) identify the generated package set.
- [Matrix](evidence/matrix.json) lists execution times and trial IDs. Each `evidence/<task>/<agent>/` contains pytest logs, per-node results, the reward and selected fields from Harbor's trial JSON.
- [Mutation results](evidence/mutations/results.json) identify each edit and the cases it broke. Each faulty version compiled and ran separately against feature tests after a passing control. Ten targeted faults cover a limited sample of possible mistakes.
- [First build failure](https://github.com/nishith-sonderburg/ForgeBench/actions/runs/47495114686) affected 24 Click pager cases. Installing `less` in the shared Dockerfile fixed the environment. No task package required manual correction. The initial 8.3.0 draft moved to release 8.5.1 before validation.
- The public release exposes solutions. Use fresh private tasks for blind model evaluations. The test guard assumes a cooperative agent and is not an adversarial sandbox. The viewer and silent, captioned walkthrough replay recorded outputs.
- [Click's BSD-3-Clause notice](CLICK-LICENSE.txt) covers upstream code and patch context. The upstream project is unaffiliated with this submission.

## Tool and model disclosure

OpenAI ChatGPT / Codex (GPT-6) assisted with design, code generation, tests, troubleshooting, documentation, the demo and the deck. The runtime uses Python's standard library, pytest, Docker and Harbor. It calls no LLM or paid API. Development and publication used Git, GitHub CLI, GitHub Actions and Pages, Remote Desktop Commander, browser automation, Google Slides, Pillow and FFmpeg. The site uses HTML, CSS and JavaScript.
