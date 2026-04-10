"""
meta-agent MCP server.

Exposes the agent-template scaffolder as MCP tools. Any Claude Code session
can call these to create new persistent agents without switching to the
agent-template directory.

Four tools:
- list_agents: show existing briefs (naming/conflict checks)
- list_built_agents: return the curated agent registry
- get_brief_template: return a markdown skeleton for the discovery brief
- create_agent: write brief, run /scaffold-headless, return result

dry_run defaults to True. First call returns the plan without writing files.
Second call with dry_run=False executes the scaffold.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

from mcp.server.fastmcp import FastMCP


# ----------------------------------------------------------------------------
# Paths & configuration
# ----------------------------------------------------------------------------

HOME = Path.home()
META_AGENT_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = META_AGENT_ROOT / "logs" / "conversations"
REGISTRY_PATH = META_AGENT_ROOT / "registry" / "agents.md"

# Claude binary: check PATH first, then common install locations.
_claude_which = shutil.which("claude")
CLAUDE_BIN = Path(_claude_which) if _claude_which else HOME / ".local" / "bin" / "claude"

# Whitelist for target_dir. Configurable via META_AGENT_ALLOWED_PREFIX env var
# (comma-separated list of absolute path prefixes). Defaults to ~/Projects/.
_raw_prefix = os.environ.get("META_AGENT_ALLOWED_PREFIX", str(HOME / "Projects"))
ALLOWED_TARGET_PREFIXES = tuple(
    p.strip().rstrip("/") + "/" for p in _raw_prefix.split(",") if p.strip()
)

# These substrings in target_dir always cause rejection.
META_AGENT_DIR_NAME = META_AGENT_ROOT.name  # e.g. "agent-template" or "meta-agent"
FORBIDDEN_TARGET_SUBSTRINGS = (
    f"/{META_AGENT_DIR_NAME}/",
    "/.claude/",
    "/.config/",
    "/.ssh/",
)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def _validate_target_dir(target_dir: str) -> str | None:
    """Return None if OK, else error message."""
    if not target_dir:
        return "target_dir is empty"
    if not target_dir.startswith("/"):
        return f"target_dir must be absolute path, got: {target_dir}"
    if not any(target_dir.startswith(prefix) for prefix in ALLOWED_TARGET_PREFIXES):
        return (
            f"target_dir outside whitelist. Allowed prefixes: "
            f"{', '.join(ALLOWED_TARGET_PREFIXES)}. Got: {target_dir}"
        )
    for forbidden in FORBIDDEN_TARGET_SUBSTRINGS:
        if forbidden in target_dir:
            return f"target_dir contains forbidden substring '{forbidden}': {target_dir}"
    return None


def _parse_frontmatter(brief: str) -> tuple[dict[str, str], str]:
    """Parse YAML-ish frontmatter at the top of a markdown brief.

    Returns (metadata_dict, body). Raises ValueError on missing/malformed frontmatter.
    """
    if not brief.startswith("---"):
        raise ValueError("brief must start with --- frontmatter")
    parts = brief.split("---", 2)
    if len(parts) < 3:
        raise ValueError("brief frontmatter not properly closed with ---")
    meta_block = parts[1].strip()
    body = parts[2].lstrip("\n")
    metadata: dict[str, str] = {}
    for line in meta_block.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, _, value = line.partition(":")
        metadata[key.strip()] = value.strip()
    return metadata, body


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")
    return slug or "agent"


def _brief_filename(project_name: str) -> str:
    today = date.today().isoformat()
    return f"{today}-{_slugify(project_name)}-brief.md"


def _existing_target(target_dir: str) -> str | None:
    """Return None if target_dir is OK to scaffold into, else error message."""
    p = Path(target_dir)
    if p.exists():
        if p.is_file():
            return f"target_dir is a file, not a directory: {target_dir}"
        if any(p.iterdir()):
            return f"target_dir exists and is not empty: {target_dir}"
    return None


def _list_existing_briefs() -> list[str]:
    if not LOGS_DIR.exists():
        return []
    return sorted(p.name for p in LOGS_DIR.glob("*-brief.md"))


# ----------------------------------------------------------------------------
# MCP server
# ----------------------------------------------------------------------------

mcp_server = FastMCP(
    "meta-agent",
    instructions=(
        "Tools to scaffold new persistent agents from any Claude Code session "
        "via the agent-template meta-agent. Always start with dry_run=True "
        "(default) so the user can review the plan before files are written. "
        "Ask for explicit user approval before calling create_agent with "
        "dry_run=False."
    ),
)


@mcp_server.tool()
def list_agents() -> str:
    """Show existing briefs in the meta-agent. Useful for naming-conflict checks.

    For a curated list of *built* agents (with path, purpose, slash commands,
    MCP servers): use list_built_agents() instead.
    """
    briefs = _list_existing_briefs()
    if not briefs:
        return "No briefs found in logs/conversations/."
    return "Existing briefs:\n" + "\n".join(f"- {b}" for b in briefs)


@mcp_server.tool()
def list_built_agents() -> str:
    """Return the full agent registry: all persistent agents with their path,
    purpose, slash commands, MCP servers, and how other agents can invoke them.

    Call this before proposing a new agent to the user — there may already be
    one for the problem, making a new scaffold unnecessary.

    The registry is hand-curated in agent-template/registry/agents.md.
    """
    if not REGISTRY_PATH.exists():
        return (
            f"Registry does not exist yet at {REGISTRY_PATH}. "
            "Ask the user to create an initial version (or do it via the meta-agent)."
        )
    content = REGISTRY_PATH.read_text()
    if not content.strip():
        return f"Registry is empty at {REGISTRY_PATH}."
    return content


@mcp_server.tool()
def get_brief_template() -> str:
    """Return a markdown skeleton that the calling agent fills in for create_agent.

    The calling agent must fill ALL sections based on the discovery with the
    user. No empty sections, no TODOs. The brief is what /scaffold-headless
    reads to build the agent — any ambiguity leads to a failed scaffold.
    """
    projects_dir = HOME / "Projects"
    return f"""---
project: <kebab-case-name>
target_dir: {projects_dir}/<name>/
created: <YYYY-MM-DD>
status: approved
---

# Discovery Brief — <Name>

## Doel
<What does this agent do? For whom? What problem does it solve?>

## Gebruikers
<Who invokes it? Only you / technical users / non-technical users.>

## Workflow
1. <Step 1>
2. <Step 2>
3. <Step 3>

## Credentials nodig
<List of services that need authentication, or "none".>

## Output formaat
<Markdown / posts / reports / code / images / etc.>

## Cadans
<One-time / daily / on-demand / weekly via cron / etc.>

## Voorgestelde structuur

### Folders
<Tree of what goes into target_dir.>

### Slash commands
- `/<name>` — <one-line description>

### MCP servers
- `<service>` — tools: <list>, env vars: <list>

### Strategy docs
- `strategy/<name>.md` — <about what>

### Templates
- `templates/<name>.md` — <output structure>
"""


@mcp_server.tool()
def create_agent(
    project_name: str,
    target_dir: str,
    brief_markdown: str,
    dry_run: bool = True,
) -> str:
    """Scaffold a new persistent agent via the agent-template meta-agent.

    Args:
        project_name: kebab-case name (used for brief filename + frontmatter).
        target_dir: absolute path where the new agent will live. Must be under
            the allowed prefix (default ~/Projects/). Must not exist or be empty.
        brief_markdown: complete discovery brief in markdown, including frontmatter.
            Use get_brief_template() for the skeleton. Fill all sections with
            real content — no TODOs, no empty sections.
        dry_run: if True (default), validate only and return what would happen.
            No files written, no scaffold run. User must explicitly approve
            before calling with dry_run=False.

    Returns:
        Structured text response with STATUS line + details.
    """
    # ------------------------------------------------------------------
    # Validation (same for dry_run and execute)
    # ------------------------------------------------------------------

    if not project_name:
        return "STATUS: error: project_name is empty"

    target_err = _validate_target_dir(target_dir)
    if target_err:
        return f"STATUS: error: {target_err}"

    exists_err = _existing_target(target_dir)
    if exists_err:
        return f"STATUS: error: {exists_err}"

    if not brief_markdown.strip():
        return "STATUS: error: brief_markdown is empty"

    try:
        meta, _body = _parse_frontmatter(brief_markdown)
    except ValueError as e:
        return f"STATUS: error: brief frontmatter invalid: {e}"

    brief_target = meta.get("target_dir", "").strip()
    if brief_target and brief_target.rstrip("/") != target_dir.rstrip("/"):
        return (
            f"STATUS: error: brief target_dir ({brief_target}) does not match "
            f"argument target_dir ({target_dir}). Make them equal."
        )

    if meta.get("status", "").strip() != "approved":
        return "STATUS: error: brief frontmatter must have 'status: approved'"

    brief_filename = _brief_filename(project_name)
    brief_path = LOGS_DIR / brief_filename

    # ------------------------------------------------------------------
    # Dry run: return plan, do nothing
    # ------------------------------------------------------------------

    if dry_run:
        existing_brief_note = ""
        if brief_path.exists():
            existing_brief_note = (
                f"\nNOTE: brief filename already exists ({brief_filename}). "
                f"It will be overwritten on real run."
            )
        return (
            "STATUS: dry_run_ok\n"
            f"PROJECT: {project_name}\n"
            f"TARGET_DIR: {target_dir}\n"
            f"BRIEF_PATH: {brief_path}\n"
            "\n"
            "VALIDATION: all checks passed.\n"
            "- target_dir within whitelist ✓\n"
            "- target_dir does not exist or is empty ✓\n"
            "- brief frontmatter parseable ✓\n"
            "- brief status is approved ✓\n"
            f"- brief target_dir matches argument ✓\n"
            f"{existing_brief_note}\n"
            "\n"
            "ON REAL RUN:\n"
            f"1. Brief written to {brief_path}\n"
            f"2. claude -p '/scaffold-headless {brief_path}' run in {META_AGENT_ROOT}\n"
            f"3. Files scaffolded in {target_dir}\n"
            "4. MCP servers registered via claude mcp add\n"
            "5. Brief status updated to 'scaffolded'\n"
            "\n"
            "Ask the user for approval, then call create_agent again with "
            "dry_run=False."
        )

    # ------------------------------------------------------------------
    # Execute: write brief, run /scaffold-headless, return result
    # ------------------------------------------------------------------

    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        brief_path.write_text(brief_markdown)
    except OSError as e:
        return f"STATUS: error: could not write brief to {brief_path}: {e}"

    if not CLAUDE_BIN.exists():
        return f"STATUS: error: claude binary not found at {CLAUDE_BIN}"

    # Run /scaffold-headless via claude -p in the meta-agent directory.
    # --dangerously-skip-permissions: headless mode cannot prompt for tool
    #   approvals; scope is already bounded by whitelist + brief validation.
    # --add-dir: grants the sub-Claude write access to target_dir/.claude/
    #   (otherwise blocked by the harness's sensitive-path protection).
    cmd = [
        str(CLAUDE_BIN),
        "-p",
        f"/scaffold-headless {brief_path}",
        "--output-format",
        "text",
        "--dangerously-skip-permissions",
        "--add-dir",
        target_dir,
    ]

    try:
        result = subprocess.run(
            cmd,
            cwd=str(META_AGENT_ROOT),
            capture_output=True,
            text=True,
            timeout=600,
        )
    except subprocess.TimeoutExpired:
        return (
            "STATUS: error: /scaffold-headless timed out after 600s. "
            f"Brief written to {brief_path}; check manually."
        )
    except FileNotFoundError as e:
        return f"STATUS: error: could not run claude binary: {e}"

    output = result.stdout or ""
    stderr = result.stderr or ""

    # Success requires THREE checks: scaffold-headless reports STATUS: ok,
    # CLAUDE.md exists, and .claude/commands/ has at least one file.
    headless_status_ok = False
    for line in output.splitlines():
        stripped = line.strip().lstrip("`").strip()
        if stripped.startswith("STATUS:"):
            headless_status_ok = stripped == "STATUS: ok"
            break

    target_path = Path(target_dir)
    claude_md_ok = (target_path / "CLAUDE.md").exists()
    commands_dir = target_path / ".claude" / "commands"
    commands_ok = commands_dir.exists() and any(commands_dir.iterdir())

    success = headless_status_ok and claude_md_ok and commands_ok

    if success:
        status_line = "STATUS: ok"
    else:
        reasons = []
        if not headless_status_ok:
            reasons.append("scaffold-headless did not report 'STATUS: ok'")
        if not claude_md_ok:
            reasons.append("CLAUDE.md missing in target_dir")
        if not commands_ok:
            reasons.append(".claude/commands/ missing or empty")
        status_line = f"STATUS: error: {'; '.join(reasons)}"

    return (
        f"{status_line}\n"
        f"PROJECT: {project_name}\n"
        f"TARGET_DIR: {target_dir}\n"
        f"BRIEF_PATH: {brief_path}\n"
        f"EXIT_CODE: {result.returncode}\n"
        "\n"
        "--- /scaffold-headless OUTPUT ---\n"
        f"{output}\n"
        "--- END OUTPUT ---\n"
        + (f"\n--- STDERR ---\n{stderr}\n--- END STDERR ---\n" if stderr.strip() else "")
    )


# ----------------------------------------------------------------------------
# Entrypoint
# ----------------------------------------------------------------------------

if __name__ == "__main__":
    mcp_server.run()
