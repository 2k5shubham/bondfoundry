---
description: 60-second quick start — docker compose up to a working BondFoundry stack.
---

# Quick start

```bash
git clone https://github.com/esploro-group/bondfoundry
cd bondfoundry
cp .env.example .env

# Generate a session secret and a key for the notifications service.
echo "BONDFOUNDRY_SESSION_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')" >> .env
echo "BONDFOUNDRY_NOTIFICATIONS_KEY=$(openssl rand -base64 32)" >> .env

# Add your Anthropic key. Open .env, set:
#   ANTHROPIC_API_KEY=sk-ant-...

make demo
```

The images are built locally on the first run, which takes a few minutes. Compose
publishes ports 5432, 8000, 8001, 5173 and 9000, so stop anything else using them first.

Then open <http://localhost:5173>. The amber dev banner confirms you're not in prod; the user menu shows `human:demo-user`.

Ask the chat: *"What's the latest USD curve?"*  — the agent calls `interpolate_curve` via MCP, the gate auto-allows (T0 read), and the response includes the rate at your tenor.

Next steps:

- [First chat turn](first-chat-turn.md) — walk through what happens under the hood.
- [First trade with HITL](first-trade-with-hitl.md) — see the policy gate in action.
