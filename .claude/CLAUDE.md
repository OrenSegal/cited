# CLAUDE.md

Rules for an agent that works in this repository. Each rule names the failure that it prevents.

## Gates

CI (`.github/workflows/ci.yml`) runs these commands. Run them in this order.

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check .
shellcheck bin/cited
python -m pytest tests -v
```

- Run all gates before each commit and push.
- Use `python -m ruff`. The `ruff` on PATH can be a different version than the version that `requirements-dev.txt` pins.
- `.claude/hooks/fast-gates.sh` runs the `fast` commands of `.brigade/config.yaml` before `git commit` and `git push`. It blocks the command when a gate fails. It does not run pytest (`verify`). Run pytest yourself.
- Change gate commands in `.brigade/config.yaml` only.
- CI also runs `claude plugin validate ... --strict` (job `validate`) with Claude Code 2.1.322. The hook runs the same check through `npx`. Use 2.1.322: Claude Code 2.1.337 warns on the `bin/` folder, and `--strict` then fails.

Reason: in the last 100 workflow runs (to 2026-12-05), 1 CI run failed at the `Test` step (run 37985037717). The other failure was a Dependabot run.

## Merges

- Do not merge while CI is red or running. Measured: 0 of 33 merged PRs had a red or running check at merge.
- Run the gates before the first push of a PR. Measured: 2 of 33 merged PRs were fix-ups within 2 days of another merge (#10, #26).

## Numbers in documents

Each number in a doc, CHANGELOG or commit message must come from a file or a command run in the session. Put the file path or the command next to the number. Reason: commits 6fe76c7 ("Correct the count of misses that pass as verified") and 9ceab24 ("Fix changelog duplicate and README benchmark wording") corrected such numbers.

## How sous ships this plugin

cited lives here, and sous still ships a second copy. `sous/.claude-plugin/marketplace.json` on `main` points at `./plugins/cited`, version 0.5.0 (checked 2026-12-21). A change here does not reach sous users, and a fix made in `sous/plugins/cited` does not reach this repository: port it by hand, or it is lost. A sous branch that replaces the copy with a `github` source pinned to one commit exists (`intelligent-volta-datszr`) and is not merged. When it merges, set its `sha` to a commit that has the fixes of both copies. An install copies the whole repository, so keep secrets and large files out of it. The web app lives in OrenSegal/cited-hosted; do not add it back here.
