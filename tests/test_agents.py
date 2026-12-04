import json
import subprocess
import sys
from pathlib import Path

import pytest

from guardrails.__main__ import AGENTS, install, main
from guardrails.hook import decide

ROOT = Path(__file__).resolve().parent.parent

# One payload per agent, in the shape each agent's hook documentation describes.
BLOCKED = {
    "claude": {"tool_name": "Bash", "tool_input": {"command": "terraform destroy"}},
    "codex": {"tool_name": "Bash", "tool_input": {"command": "terraform destroy"}, "turn_id": "t1"},
    "gemini": {"tool_name": "run_shell_command", "tool_input": {"command": "terraform destroy"}},
    "copilot-camel": {"toolName": "bash", "toolArgs": json.dumps({"command": "terraform destroy"})},
    "copilot-pascal": {"tool_name": "Bash", "tool_input": {"command": "terraform destroy"}},
    "cursor": {"command": "terraform destroy", "cwd": "/tmp"},
}
FILES = {
    "claude": {"tool_name": "Read", "tool_input": {"file_path": "/app/.env"}},
    "gemini": {"tool_name": "read_file", "tool_input": {"file_path": "/app/.env"}},
    "copilot": {"toolName": "view", "toolArgs": {"path": "/app/.env"}},
    "cursor": {"hook_event_name": "beforeReadFile", "file_path": "/app/.env"},
}


@pytest.mark.parametrize("name", BLOCKED)
def test_each_agent_shell_payload_is_blocked(name):
    assert decide(BLOCKED[name]).id == "terraform-destroy"


@pytest.mark.parametrize("name", FILES)
def test_each_agent_secret_read_is_blocked(name):
    assert decide(FILES[name]).id == "read-secret-file"


@pytest.mark.parametrize("event", [
    {"tool_name": "run_shell_command", "tool_input": {"command": "terraform plan"}},
    {"toolName": "bash", "toolArgs": "{\"command\": \"ls\"}"},
    {"command": "git push --force-with-lease"},
    {"tool_name": "apply_patch", "tool_input": {"command": "rm -rf ~ inside a patch"}},
    {"toolName": "bash", "toolArgs": "not json"},
])
def test_safe_or_unknown_calls_are_allowed(event):
    assert decide(event) is None


def run_hook(event):
    return subprocess.run([sys.executable, "-m", "guardrails.hook"], input=json.dumps(event),
                          capture_output=True, text=True, cwd=ROOT)


def test_cursor_gets_a_json_deny_and_exit_2():
    r = run_hook(BLOCKED["cursor"])
    assert r.returncode == 2
    out = json.loads(r.stdout)
    assert out["permission"] == "deny" and "terraform-destroy" in out["agent_message"]


def test_copilot_gets_a_json_deny_and_exit_2():
    r = run_hook(BLOCKED["copilot-camel"])
    assert r.returncode == 2
    assert json.loads(r.stdout)["permissionDecision"] == "deny"


def test_gemini_and_codex_get_stderr_only():
    for name in ("gemini", "codex"):
        r = run_hook(BLOCKED[name])
        assert r.returncode == 2 and r.stdout == "" and "Instead:" in r.stderr


def test_malformed_input_is_allowed():
    r = subprocess.run([sys.executable, "-m", "guardrails.hook"], input="not json",
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0


@pytest.mark.parametrize("agent", AGENTS)
def test_install_is_idempotent_and_keeps_other_hooks(agent, tmp_path):
    path = tmp_path / "cfg.json"
    path.write_text(json.dumps({"theme": "dark"}))
    assert "installed" in install(path, ROOT, agent)
    first = path.read_text()
    assert "already installed" in install(path, ROOT, agent)
    assert path.read_text() == first
    data = json.loads(first)
    assert data["theme"] == "dark" and "guardrails.hook" in first
    assert (tmp_path / "cfg.json.bak").exists()


def test_install_formats_match_each_agent(tmp_path):
    for agent, check in {
        "gemini": lambda d: d["hooks"]["BeforeTool"][0]["hooks"][0]["type"] == "command",
        "codex": lambda d: d["hooks"]["PreToolUse"][0]["matcher"] == "Bash",
        "cursor": lambda d: d["version"] == 1 and "beforeShellExecution" in d["hooks"],
        "copilot": lambda d: d["version"] == 1 and d["hooks"]["preToolUse"][0]["bash"],
    }.items():
        path = tmp_path / f"{agent}.json"
        install(path, ROOT, agent)
        assert check(json.loads(path.read_text())), agent


def test_cli_all_rejects_settings(tmp_path):
    with pytest.raises(SystemExit):
        main(["install", "--agent", "all", "--settings", str(tmp_path / "x.json")])
