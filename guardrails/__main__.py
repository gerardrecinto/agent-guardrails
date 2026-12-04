"""python3 -m guardrails check "cmd" | install [--agent NAME] [--settings PATH]"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from guardrails.rules import check_command

HOOK_COMMAND = "PYTHONPATH={root} python3 -m guardrails.hook"
MATCHER = "Bash|Read|Edit|Write"
AGENTS = ("claude", "codex", "gemini", "cursor", "copilot")


def _write(path: Path, data: dict) -> None:
    if path.exists():
        shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def _entries(data: dict, event: str) -> list:
    return data.setdefault("hooks", {}).setdefault(event, [])


def _has_hook(entries: list) -> bool:
    return any("guardrails.hook" in json.dumps(e) for e in entries)


def _load(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def install(path: Path, root: Path, agent: str = "claude") -> str:
    cmd = HOOK_COMMAND.format(root=root)
    data = _load(path)
    if agent == "cursor":
        data.setdefault("version", 1)
        for event in ("beforeShellExecution", "beforeReadFile"):
            if not _has_hook(_entries(data, event)):
                _entries(data, event).append({"command": cmd})
    elif agent == "copilot":
        data.setdefault("version", 1)
        if not _has_hook(_entries(data, "preToolUse")):
            _entries(data, "preToolUse").append(
                {"type": "command", "bash": cmd, "timeoutSec": 10})
    else:
        event, matcher = {
            "claude": ("PreToolUse", MATCHER),
            "codex": ("PreToolUse", "Bash"),
            "gemini": ("BeforeTool", "run_shell_command|read_file|write_file|replace"),
        }[agent]
        entries = _entries(data, event)
        if not _has_hook(entries):
            entries.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd}]})
    if data == _load(path) and path.exists():
        return "already installed"
    _write(path, data)
    return f"installed in {path}"


def default_path(agent: str) -> Path:
    home = Path.home()
    return {
        "claude": home / ".claude" / "settings.json",
        "codex": home / ".codex" / "hooks.json",
        "gemini": home / ".gemini" / "settings.json",
        "cursor": home / ".cursor" / "hooks.json",
        "copilot": Path.cwd() / ".github" / "hooks" / "agent-guardrails.json",
    }[agent]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python3 -m guardrails")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="test one command without running it")
    c.add_argument("command")
    i = sub.add_parser("install", help="add the hook to an agent's config file")
    i.add_argument("--agent", choices=AGENTS + ("all",), default="claude")
    i.add_argument("--settings", type=Path, help="config file to edit (one agent only)")
    a = p.parse_args(argv)
    if a.cmd == "check":
        rule = check_command(a.command)
        if rule is None:
            print("allowed")
            return 0
        print(f"BLOCKED [{rule.id}]: {rule.why}\nInstead: {rule.instead}")
        return 2
    if a.agent == "all" and a.settings:
        p.error("--settings works with one --agent")
    root = Path(__file__).resolve().parent.parent
    for agent in (AGENTS if a.agent == "all" else (a.agent,)):
        print(f"{agent}: {install(a.settings or default_path(agent), root, agent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
