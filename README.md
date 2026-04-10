# Agent Template

A meta-agent that scaffolds new Claude Code agents following a fixed architectural pattern. Each generated agent is a folder structure with slash commands, MCP servers, and templates — no webapp, no dashboard, no SaaS.

## Quick start

1. Clone this repo
2. Open Claude Code in this directory
3. Run `/new-agent` and answer the 6 discovery questions
4. Run `/scaffold` to generate the agent in a target directory
5. Run `/verify` to check everything works
6. Open Claude Code in the new directory — you're done

## Commands

| Command | Purpose |
|---------|---------|
| `/new-agent` | Discovery: 6 questions about what the agent should do, outputs a brief to `logs/conversations/` |
| `/scaffold` | Generate all files in a target directory based on the brief |
| `/scaffold-headless` | Non-interactive scaffold variant (used by the MCP server for agent-to-agent creation) |
| `/verify` | Health check: files exist, JSON valid, MCP servers boot |
| `/add-command` | Add a slash command to an existing agent |
| `/add-mcp` | Add an MCP server to an existing agent |

## Workflow

```
/new-agent  →  brief on disk  →  /scaffold  →  /verify  →  done
```

Then open Claude Code in the new target directory and use the generated agent.

## Agent-to-agent creation

The meta-agent exposes itself as an MCP server (`mcp-servers/meta-agent/`) so that any agent can scaffold new persistent agents without switching directories. Register it once:

```bash
cd <this-repo> && claude mcp add -s user meta-agent \
  $(which uv) -- run --with "mcp[cli]" python mcp-servers/meta-agent/server.py
```

Then from any Claude Code session, the following tools are available:

| Tool | Purpose |
|------|---------|
| `meta-agent.list_built_agents` | Show the agent registry (what exists, where, what it does) |
| `meta-agent.get_brief_template` | Get a markdown skeleton to fill in for a new agent |
| `meta-agent.create_agent` | Scaffold a new agent (`dry_run=True` by default for safety) |
| `meta-agent.list_agents` | Show raw briefs for naming-conflict checks |

## Structure

```
agent-template/
├── CLAUDE.md                        # Meta-agent role + architecture rules
├── README.md                        # This file
├── .claude/
│   └── commands/                    # 6 slash commands
├── reference/
│   └── architecture.md              # Full pattern description (source of truth)
├── templates/                       # Skeletons for CLAUDE.md, commands, MCP servers, etc.
│   └── mcp-server/                  # Python FastMCP server skeleton
├── mcp-servers/
│   └── meta-agent/                  # MCP server for agent-to-agent creation
│       └── server.py
├── registry/
│   └── agents.md                    # Hand-curated index of built agents (gitignored, user-specific)
│   └── agents.md.example            # Example registry structure
└── logs/
    └── conversations/               # Discovery briefs + session logs (gitignored, user-specific)
```

## Architecture pattern (summary)

Full explanation in `reference/architecture.md`. Eight rules:

1. **File-based, not platform-based** — everything is a folder with files
2. **Model-agnostic** — works with any harness that reads files and calls tools
3. **MCP servers for credentials** — LLM never sees tokens
4. **Slash commands for repeatable work** — anything done more than twice becomes a command
5. **Templates as starting point** — structure, not copy
6. **Logging** — session summaries after substantial work
7. **No wrappers** — if a folder + markdown + CLI tool works, don't build an app
8. **Quality checks before output** — verify before showing

## Configuration

The MCP server auto-detects paths based on your home directory. Optional environment variables:

| Variable | Default | Purpose |
|----------|---------|---------|
| `META_AGENT_ALLOWED_PREFIX` | `~/Projects/` | Comma-separated list of allowed target directory prefixes |

## When NOT to use this

If the agent needs to be called by an application (not a human), run without human-in-the-loop, or serve multiple users simultaneously — look at [Claude Managed Agents](https://platform.claude.com/docs/en/managed-agents/quickstart) instead. See `reference/architecture.md` section 11 for the full comparison.

## License

MIT
