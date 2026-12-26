# CODEX Context Tide · `codex-context-tide` 0.1.0

A small **Codex skill + Python helper** for long *Slay the Spire 2* sessions. Before Codex compacts its own context, this helper lets the agent write a short battle ledger so goals, hard constraints, verified facts, failures, next actions, resources and the current tide state can be carried across the checkpoint.

> 中文：大懒龙做的 CODEX 版「潮汐」轻量插件 0.1.0。它不接管 Codex 原生压缩，也不运行游戏 watcher；只提供一个明确的检查点工具和一份七段战斗账本。

## Status

- Version **0.1.0**, source snapshot from 2026-12-26.
- Written for Codex on Windows; the helper itself is pure Python standard library and the checks are portable.
- Two automated tests pass: threshold recommendations (185k → `prepare-checkpoint`, 200k → `checkpoint-now`) and seven-section ledger creation + verification.

## Important boundaries

- **No automatic hook.** This repository does not modify Codex internals and does not guarantee native compaction fires at 200K. 180,000 / 200,000 are advisory thresholds you evaluate with the `--tokens` value you pass in (or the last value stored). The helper does **not** measure live context by itself.
- The ~15,000-token recent-context target is a goal for what the agent keeps in mind; Codex's native compaction is platform-managed and does not promise a verbatim fixed-size tail through this tool.
- No game watcher, PID daemon, network calls, model calls, Kimi kernel patch or SpireLink connection.
- Ledger contents come from what the agent writes into them; treat unverified entries as unverified and re-read live game state before acting on old numbers.

## Files

```
SKILL.md                 Codex skill instructions
manifest.json            helper metadata and thresholds
scripts/codex_tide.py    stdlib-only CLI helper
tests/test_codex_tide.py two automated tests
```

## Install

Clone this repository into your Codex skills directory so that `SKILL.md` sits at the skill root, for example:

```powershell
git clone https://github.com/GUAGUAYYDS/codex-context-tide.git "$env:USERPROFILE\.codex\skills\codex-context-tide"
```

Or keep the checkout anywhere and call the script directly. The skill is marked `disable-model-invocation: true` in `SKILL.md` and is meant for explicit use when the user asks for 潮汐状态 / 准备压缩 / 做战斗账本 / 交接.

## Usage

Run from the workspace whose context you are checkpointing (state lives under `.codex/context-tide/` in that workspace):

```powershell
python .\scripts\codex_tide.py status --tokens 185000
python .\scripts\codex_tide.py arm
python .\scripts\codex_tide.py ledger --tokens 200000 --objective "当前战斗目标"
python .\scripts\codex_tide.py verify --ledger .\.codex\context-tide\ledgers\latest.md
python .\scripts\codex_tide.py disarm
```

`ledger` can also read a JSON object from `--input battle-state.json` with up to seven keys: `objective`, `constraints`, `facts`, `failures`, `next_step`, `resources`, `tide_state`. Without an input file it writes a skeleton with the seven sections and “未填写” placeholders for the agent to fill in.

The seven sections are:

1. 当前目标
2. 硬约束与偏好
3. 已验证事实
4. 失败与未解决问题
5. 下一步动作
6. 需要保留的资源和文件
7. 当前压缩状态

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 codex-context-tide contributors.
