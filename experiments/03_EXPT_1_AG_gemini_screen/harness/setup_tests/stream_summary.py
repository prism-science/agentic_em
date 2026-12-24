"""Summarise a Claude Code stream-json file for acceptance tests: models per agent, tool calls per agent
(Agent invocations with subagent type, Bash commands touching cs/pod), denials, and the final result text."""
import json, sys
from collections import Counter, defaultdict

agent_of, models, calls, final = {}, defaultdict(set), defaultdict(list), None
for line in open(sys.argv[1], errors="replace"):
    try:
        e = json.loads(line)
    except Exception:
        continue
    if e.get("type") == "assistant":
        parent = e.get("parent_tool_use_id")
        who = "lead" if parent is None else agent_of.get(parent, f"sub:{parent[:8]}")
        m = e["message"]
        models[who].add(m.get("model"))
        for b in m.get("content") or []:
            if b.get("type") == "tool_use":
                inp = b.get("input") or {}
                if b["name"] in ("Agent", "Task"):
                    agent_of[b["id"]] = inp.get("subagent_type")
                    calls[who].append(f"Agent({inp.get('subagent_type')})")
                elif b["name"] == "Bash":
                    calls[who].append("Bash: " + inp.get("command", "")[:110].replace("\n", " "))
                else:
                    calls[who].append(b["name"])
    if e.get("type") == "result":
        final = e
print("models per agent:", {k: sorted(x for x in v if x) for k, v in models.items()})
for who, cs in calls.items():
    print(f"--- {who}: {len(cs)} tool calls")
    for c in cs[:25]:
        print("   ", c)
if final:
    print("--- result:", final.get("subtype"), "turns", final.get("num_turns"), "error", final.get("is_error"))
    print(final.get("result", "")[:6000])
