"""Export a Claude Code session transcript to readable Markdown.

Writes conversation_log/<date>_<session>.md with every prompt, every Claude
response and every tool execution (and its result). Thinking is not included.

Run automatically by the project's Stop hook (.claude/settings.json), which
passes {"transcript_path": ..., "session_id": ...} on stdin. It can also be
run by hand:  python scripts/export_transcript.py <transcript.jsonl>
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_DIR / "conversation_log"
MAX_INPUT = 4000    # characters of a tool input to keep
MAX_RESULT = 3000   # characters of a tool result to keep


def _time(ts: str | None) -> str:
    if not ts:
        return ""
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return ts


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n… [{len(text) - limit} more characters truncated]"


def _fence(text: str, lang: str = "") -> str:
    ticks = "````" if "```" in text else "```"
    return f"{ticks}{lang}\n{text}\n{ticks}"


def _quote(text: str) -> str:
    return "\n".join("> " + line if line else ">" for line in text.splitlines())


def _result_text(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if block.get("type") == "text":
            parts.append(block.get("text", ""))
        elif block.get("type") == "image":
            parts.append("[image]")
    return "\n".join(parts)


def _tool_use(block: dict) -> str:
    name = block.get("name", "?")
    inp = block.get("input") or {}
    short = name.split("__")[-1] if name.startswith("mcp__") else name
    if name == "Bash":
        title = inp.get("description") or "shell command"
        body = _fence(_clip(inp.get("command", ""), MAX_INPUT), "bash")
    elif name in ("Write",):
        title = f"write `{inp.get('file_path', '')}`"
        body = _fence(_clip(inp.get("content", ""), MAX_INPUT))
    elif name == "Edit":
        title = f"edit `{inp.get('file_path', '')}`"
        body = ("**Replace:**\n" + _fence(_clip(inp.get("old_string", ""), MAX_INPUT // 2))
                + "\n**With:**\n" + _fence(_clip(inp.get("new_string", ""), MAX_INPUT // 2)))
    elif name == "Read":
        title = f"read `{inp.get('file_path', '')}`"
        body = ""
    else:
        title = short
        body = _fence(_clip(json.dumps(inp, indent=2, ensure_ascii=False), MAX_INPUT), "json")
    return f"<details><summary>🔧 <b>{short}</b> — {title}</summary>\n\n{body}\n\n</details>\n"


def _slash_command(text: str) -> str | None:
    m = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
    if not m:
        return None
    args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
    return (m.group(1).strip() + (" " + args.group(1).strip() if args and args.group(1).strip() else "")).strip()


def render(transcript: Path) -> tuple[str, str, str]:
    lines = [json.loads(l) for l in transcript.read_text(encoding="utf-8").splitlines() if l.strip()]
    session = next((d.get("sessionId") for d in lines if d.get("sessionId")), transcript.stem)
    first_ts = next((d.get("timestamp") for d in lines if d.get("timestamp")), None)
    out: list[str] = []
    n = 0
    for d in lines:
        kind = d.get("type")
        ts = _time(d.get("timestamp"))
        if kind == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":
            n += 1
            text = str(d["attachment"].get("prompt") or d["attachment"].get("content") or "")
            out.append(f"\n---\n\n## 🧑 Prompt {n} · {ts} *(sent while Claude was working)*\n\n{_quote(text)}\n")
        elif kind == "user" and not d.get("isMeta"):
            content = d["message"]["content"]
            if isinstance(content, str):
                cmd = _slash_command(content)
                if cmd:
                    out.append(f"\n*⌨️ Slash command `{cmd}` · {ts}*\n")
                elif content.startswith("<local-command-stdout>"):
                    out.append(_fence(_clip(re.sub(r"</?local-command-stdout>", "", content).strip(), MAX_RESULT)) + "\n")
                elif not content.startswith("<"):
                    n += 1
                    out.append(f"\n---\n\n## 🧑 Prompt {n} · {ts}\n\n{_quote(content)}\n")
            else:
                for block in content:
                    if block.get("type") == "tool_result":
                        text = _clip(_result_text(block.get("content")), MAX_RESULT)
                        label = "❌ Error" if block.get("is_error") else "Result"
                        out.append(f"<details><summary>↳ {label}</summary>\n\n{_fence(text)}\n\n</details>\n")
        elif kind == "assistant":
            for block in d["message"].get("content") or []:
                if block.get("type") == "text" and block.get("text", "").strip():
                    out.append(f"\n**🤖 Claude** · {ts}\n\n{block['text'].strip()}\n")
                elif block.get("type") == "tool_use":
                    out.append(_tool_use(block))
    date = (_time(first_ts) or "unknown")[:10]
    header = (f"# Conversation log · session `{session[:8]}`\n\n"
              f"Started {_time(first_ts)}. Auto-generated by `scripts/export_transcript.py` after every turn "
              f"— do not edit by hand. Curated summary: [Phase_1_BUILD_LOG.md](../Phase_1_BUILD_LOG.md) (planning: [Planning_Build_LOG.md](../Planning_Build_LOG.md)).\n")
    return session, date, header + "\n".join(out) + "\n"


def main() -> int:
    if len(sys.argv) > 1:
        transcript = Path(sys.argv[1])
    else:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
        if not payload.get("transcript_path"):
            return 0
        transcript = Path(payload["transcript_path"])
    if not transcript.is_file():
        print(f"transcript not found: {transcript}", file=sys.stderr)
        return 1
    session, date, md = render(transcript)
    OUT_DIR.mkdir(exist_ok=True)
    target = OUT_DIR / f"{date}_{session[:8]}.md"
    # Append-only guard: a session log may only grow. If the transcript was trimmed or
    # cleaned up and the new render is shorter, keep the existing log untouched.
    if target.exists() and len(md) < len(target.read_text(encoding="utf-8")):
        print(f"kept {target}: new render is shorter than the existing log", file=sys.stderr)
        write_index()
        return 0
    target.write_text(md, encoding="utf-8", newline="\n")
    write_index()
    print(f"wrote {target}")
    return 0


def write_index() -> None:
    """conversation_log/INDEX.md: every session's log, oldest first, so history reads across sessions."""
    rows = []
    for f in OUT_DIR.glob("*.md"):
        if f.name == "INDEX.md":
            continue
        text = f.read_text(encoding="utf-8")
        started = re.search(r"Started ([0-9: -]+)\.", text)
        first = re.search(r"## 🧑 Prompt 1 .*?\n\n> (.*)", text)
        prompts = len(re.findall(r"^## 🧑 Prompt ", text, re.M))
        rows.append((started.group(1) if started else "", f.name, prompts,
                     (first.group(1)[:90] + "…") if first and len(first.group(1)) > 90 else (first.group(1) if first else "")))
    rows.sort()
    lines = ["# Conversation log index", "",
             "Every Claude Code session on this project, oldest first. Generated automatically; do not edit by hand.",
             "Curated history: [Phase_1_BUILD_LOG.md](../Phase_1_BUILD_LOG.md) · Planning: [Planning_Build_LOG.md](../Planning_Build_LOG.md) · Current status: [HANDOFF.md](../HANDOFF.md)", "",
             "| # | Started | Session log | Prompts | First prompt |", "|---|---|---|---|---|"]
    for i, (started, name, prompts, first) in enumerate(rows, 1):
        lines.append(f"| {i} | {started} | [{name}]({name}) | {prompts} | {first.replace('|', '/')} |")
    (OUT_DIR / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
