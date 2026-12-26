#!/usr/bin/env python3
"""CODEX Context Tide: explicit checkpoint and battle-ledger helper."""
from __future__ import annotations
import argparse, json, os, sys
from datetime import datetime, timezone
from pathlib import Path

WARN_TOKENS = 180_000
TRIGGER_TOKENS = 200_000
TAIL_TARGET_TOKENS = 15_000
SECTIONS = [
    ("1. 当前目标", "objective"),
    ("2. 硬约束与偏好", "constraints"),
    ("3. 已验证事实", "facts"),
    ("4. 失败与未解决问题", "failures"),
    ("5. 下一步动作", "next_step"),
    ("6. 需要保留的资源和文件", "resources"),
    ("7. 当前压缩状态", "tide_state"),
]

def root(cwd: str | None = None) -> Path:
    base = Path(cwd or os.getcwd()).resolve()
    return base / ".codex" / "context-tide"

def ensure_store(cwd: str | None = None) -> Path:
    r = root(cwd)
    (r / "ledgers").mkdir(parents=True, exist_ok=True)
    return r

def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

def read_state(r: Path) -> dict:
    p = r / "state.json"
    if not p.exists():
        return {"armed": False, "armed_at": None, "last_tokens": None, "last_action": None}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"armed": False, "armed_at": None, "last_tokens": None, "last_action": None}

def write_state(r: Path, state: dict) -> None:
    tmp = r / "state.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(r / "state.json")

def action_for(tokens: int | None) -> str:
    if tokens is None:
        return "unknown"
    if tokens >= TRIGGER_TOKENS:
        return "checkpoint-now"
    if tokens >= WARN_TOKENS:
        return "prepare-checkpoint"
    return "continue"

def cmd_status(args: argparse.Namespace) -> int:
    r = ensure_store(args.cwd)
    s = read_state(r)
    tokens = args.tokens if args.tokens is not None else s.get("last_tokens")
    action = action_for(tokens)
    out = {
        "armed": bool(s.get("armed")),
        "armedAt": s.get("armed_at"),
        "tokens": tokens,
        "warnAt": WARN_TOKENS,
        "triggerAt": TRIGGER_TOKENS,
        "tailTarget": TAIL_TARGET_TOKENS,
        "recommendedAction": action,
        "nativeCompactionControl": False,
        "note": "This helper creates a checkpoint. CODEX native compaction remains platform-managed.",
    }
    s["last_tokens"] = tokens
    s["last_action"] = action
    write_state(r, s)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0

def cmd_arm(args: argparse.Namespace) -> int:
    r = ensure_store(args.cwd)
    s = read_state(r)
    s.update({"armed": True, "armed_at": now(), "last_action": "armed"})
    write_state(r, s)
    print(json.dumps({"armed": True, "armedAt": s["armed_at"], "scope": "manual CODEX checkpoint"}, ensure_ascii=False))
    return 0

def cmd_disarm(args: argparse.Namespace) -> int:
    r = ensure_store(args.cwd)
    s = read_state(r)
    s.update({"armed": False, "last_action": "disarmed"})
    write_state(r, s)
    print(json.dumps({"armed": False}, ensure_ascii=False))
    return 0

def load_input(path: str | None) -> dict:
    if not path:
        return {}
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ledger input must be a JSON object")
    return data

def text_value(value) -> str:
    if value is None:
        return "未填写"
    if isinstance(value, list):
        return "\n".join(f"- {x}" for x in value) if value else "未填写"
    if isinstance(value, dict):
        return "\n".join(f"- **{k}**：{v}" for k, v in value.items()) if value else "未填写"
    return str(value)

def make_ledger(data: dict, tokens: int | None, source: str) -> str:
    lines = ["# CODEX 潮汐检查点", "", f"生成时间：{now()}", f"来源：{source}", ""]
    for title, key in SECTIONS:
        value = data.get(key)
        if key == "tide_state":
            value = value or {}
            if isinstance(value, dict):
                value = {"tokensBefore": tokens if tokens is not None else value.get("tokensBefore", "未知"),
                         "warnAt": WARN_TOKENS, "triggerAt": TRIGGER_TOKENS,
                         "tailTarget": TAIL_TARGET_TOKENS,
                         "nativeCompaction": "由 CODEX 工作台管理，未被本工具接管"}
        lines.extend([f"## {title}", text_value(value), ""])
    return "\n".join(lines)

def cmd_ledger(args: argparse.Namespace) -> int:
    r = ensure_store(args.cwd)
    data = load_input(args.input)
    if args.objective: data["objective"] = args.objective
    if args.tokens is not None: data.setdefault("tide_state", {})["tokensBefore"] = args.tokens
    content = make_ledger(data, args.tokens, args.source)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = r / "ledgers" / f"checkpoint-{stamp}.md"
    out.write_text(content, encoding="utf-8")
    (r / "ledgers" / "latest.md").write_text(content, encoding="utf-8")
    s = read_state(r)
    s.update({"last_ledger": str(out), "last_action": "ledger-created", "last_tokens": args.tokens})
    write_state(r, s)
    print(json.dumps({"ledger": str(out), "latest": str(r / 'ledgers' / 'latest.md'), "sections": len(SECTIONS)}, ensure_ascii=False, indent=2))
    return 0

def cmd_verify(args: argparse.Namespace) -> int:
    p = Path(args.ledger)
    if not p.exists():
        print(json.dumps({"ok": False, "reason": "ledger-missing"}, ensure_ascii=False))
        return 1
    text = p.read_text(encoding="utf-8")
    missing = [f"## {title}" for title, _ in SECTIONS if f"## {title}" not in text]
    result = {"ok": not missing, "missing": missing, "ledger": str(p)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not missing else 1

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CODEX Context Tide")
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn in (("status", cmd_status), ("arm", cmd_arm), ("disarm", cmd_disarm)):
        q = sub.add_parser(name); q.add_argument("--cwd"); q.add_argument("--tokens", type=int); q.set_defaults(func=fn)
    q = sub.add_parser("ledger"); q.add_argument("--cwd"); q.add_argument("--input"); q.add_argument("--tokens", type=int); q.add_argument("--objective"); q.add_argument("--source", default="manual-checkpoint"); q.set_defaults(func=cmd_ledger)
    q = sub.add_parser("verify"); q.add_argument("--ledger", required=True); q.set_defaults(func=cmd_verify)
    return p

def main() -> int:
    try:
        args = parser().parse_args()
        return args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
