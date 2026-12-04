"""Pre-tool-use hook for Claude Code, Codex, Gemini CLI, GitHub Copilot and Cursor.
Reads the tool call as JSON on stdin. Exit 0 allows the call. Exit 2 blocks it and
sends the reason back to the agent. Cursor and Copilot also get a JSON decision on stdout."""
import json
import sys

from guardrails.order import check_order
from guardrails.rules import check_command, check_file_path

SHELL_TOOLS = {"bash", "run_shell_command", "shell", "powershell"}
FILE_TOOLS = {"read", "edit", "write", "read_file", "write_file", "replace", "view", "create"}
PATH_KEYS = ("file_path", "absolute_path", "path")


def _args(event: dict) -> dict:
    args = event.get("tool_input")
    if args is None:
        args = event.get("toolArgs")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = {}
    return args if isinstance(args, dict) else {}


def flavor(event: dict) -> str:
    if "toolName" in event:
        return "copilot"
    if "tool_name" not in event and ("command" in event or "file_path" in event):
        return "cursor"
    return "default"


def decide(event: dict):
    session = event.get("session_id") or event.get("sessionId") or event.get("conversation_id") or ""
    if flavor(event) == "cursor":
        if event.get("command"):
            return check_command(event["command"]) or check_order(event["command"], session)
        return check_file_path(event.get("file_path", ""))
    tool = str(event.get("tool_name") or event.get("toolName") or "").lower()
    args = _args(event)
    if tool in SHELL_TOOLS:
        command = args.get("command", "")
        return check_command(command) or check_order(command, session)
    if tool in FILE_TOOLS:
        return check_file_path(next((args[k] for k in PATH_KEYS if args.get(k)), ""))
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if not isinstance(event, dict):
        return 0
    rule = decide(event)
    if rule is None:
        return 0
    reason = f"Blocked by agent-guardrails [{rule.id}]: {rule.why}\nInstead: {rule.instead}"
    kind = flavor(event)
    if kind == "cursor":
        print(json.dumps({"permission": "deny", "user_message": reason, "agent_message": reason}))
    elif kind == "copilot":
        print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": reason}))
    print(reason, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
