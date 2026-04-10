# /add-mcp

Voeg een MCP server toe aan een bestaande agent. `$ARGUMENTS` = absoluut pad naar de doelmap (verplicht).

## Stappen

1. **Verifieer de doelmap.** Check dat het een agent is (`<target>/.claude/` bestaat).

2. **Lees `reference/architecture.md`** sectie 5 (MCP server conventie) voor het patroon.

3. **Lees `templates/mcp-server/server.py.template`** als basis.

4. **Stel de discovery-vragen**, één voor één:
   1. Welke service? (LinkedIn, Notion, Slack, Google Calendar, custom API, etc.)
   2. Welke tools moet de server exposen? (lijst van naam + 1-regelbeschrijving)
   3. Welke credentials zijn nodig? (env var namen + waar je ze krijgt)
   4. Heeft het OAuth nodig of is een statische API token genoeg?
   5. Welke endpoints worden aangeroepen? (URLs)
   6. Heeft de service een Python SDK die de moeite waard is, of doen we het met `urllib`?

5. **Genereer de server**:
   - Folder: `<target>/mcp-servers/<service>/`
   - `server.py` met:
     - Imports (FastMCP + stdlib, plus eventuele SDK)
     - `_load_env()` helper (kopiëer uit het template, paths kloppend zetten)
     - HTTP helpers indien geen SDK
     - `_update_env()` helper alleen als token storage nodig is (OAuth)
     - OAuth callback server alleen als OAuth nodig is
     - Tools met `@mcp_server.tool()` decorator, één per gewenste capability
     - Error handling die strings teruggeeft, geen stack traces
   - `requirements.txt` met `mcp[cli]>=1.0.0` plus eventuele extras

6. **Update `<target>/.env.example`**: voeg alle nieuwe env vars toe met commentaar over waar ze vandaan komen.

7. **Registreer de MCP server bij Claude Code** via de CLI (NIET via `.claude/settings.local.json` — dat werkt niet):
   ```bash
   cd <target_dir> && claude mcp add <service-name> <command> <arg1> <arg2> ...
   ```
   
   Voorbeelden:
   - Python via uv: `claude mcp add myservice /Users/<user>/.local/bin/uv -- run --with "mcp[cli]" python mcp-servers/myservice/server.py` (let op de `--` voor subprocess flags)
   - Node extern: `claude mcp add myservice node /path/to/server.js`
   
   Verifieer met `cd <target_dir> && claude mcp list` — de nieuwe server moet `✓ Connected` of `! Needs authentication` tonen.

8. **Update `<target>/CLAUDE.md`**: voeg een sectie toe (of een entry in een bestaande sectie) over de nieuwe MCP-tools en wanneer ze gebruikt worden. Niet de hele CLAUDE.md herschrijven.

9. **Boot test**: run de server eenmalig met een initialize request en rapporteer of hij start. Zelfde commando als `/verify` stap 4 (gebruik `perl -e 'alarm 10; exec @ARGV'` als timeout, want macOS heeft geen `timeout`).

10. **Vertel de gebruiker** wat ze nog moeten doen:
    - `.env` invullen met de credentials (en hoe ze die krijgen) — alleen als de server credentials nodig heeft
    - Claude Code herstarten in `<target_dir>` zodat de nieuwe MCP server beschikbaar wordt in de huidige sessie (de registratie is al gedaan, er is geen approval popup)
    - Eventueel een eerste auth-flow draaien (bij OAuth)

## Regels

- Credentials NOOIT in tool parameters. Altijd intern uit `.env` laden via `_load_env()`.
- Tool returns altijd strings of dicts — geen Python objecten die de LLM niet kan tonen.
- Als de service geen OAuth nodig heeft: geen OAuth machinerie toevoegen. Klein blijven.
- Error messages mogen geen secrets bevatten (geen tokens in stack traces, geen authorization headers in error output).
- De server moet kunnen booten zonder dat `.env` ingevuld is — anders kan de gebruiker hem nooit configureren.
- Geen auth-tools achter andere auth-tools verstoppen. `<service>_start_auth` moet altijd aanroepbaar zijn.
