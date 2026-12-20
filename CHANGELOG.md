# Changelog

## Unreleased

- `package-publish` no longer treats `--dry-run=false` as a dry run.
- New rule `cloud-resource-delete`: blocks any `gcloud ... delete` and `az ... delete`, including `az group delete`. List, show and config commands stay allowed.
- New rule `docker-prune-volumes`: blocks `docker system prune`, `docker volume rm` and `docker volume prune`. `docker volume ls` and `docker system df` stay allowed.
- New rule `package-publish`: blocks `npm`, `yarn` and `pnpm publish`, `twine upload`, `poetry publish`, `uv publish`, `cargo publish` and `gem push`. Dry runs are allowed.
- Works with Codex, Gemini CLI, GitHub Copilot and Cursor as well as Claude Code. `python3 -m guardrails install --agent codex|gemini|cursor|copilot|all` writes each agent's hook config. Verified end to end with Codex. The Gemini, Copilot and Cursor payloads follow their documentation and are covered by tests, not run in the real tools.
- Optional step order: set `AGENT_GUARDRAILS_ORDER` to a JSON file and a command that matches one of its steps is checked with Joltrin's `sop-mcp-server gate`, which remembers the steps already allowed in the session. Off unless the variable is set. A matching command that cannot be checked is blocked.

## 0.2.0
- `python3 -m guardrails install` adds the hook to your Claude Code settings and keeps a backup.
- `python3 -m guardrails check "cmd"` tests a command without running it.
- Web demo on GitHub Pages that runs the same patterns in the browser, with a test that keeps it in sync.
- Shared test cases in `tests/cases.json`.

## 0.1.0
- First release: 11 command rules, a secret-file check for the Read, Edit and Write tools, and the Claude Code hook.
