# /scaffold

Genereer een nieuwe agent op basis van een discovery-brief. Default: meest recente brief in `logs/conversations/`. Of: `$ARGUMENTS` is het pad naar een specifieke brief.

## Stappen

1. **Lees `reference/architecture.md`** voor het patroon.

2. **Lokaliseer de brief.**
   - Als `$ARGUMENTS` is meegegeven: gebruik dat pad.
   - Anders: pak het meest recente bestand in `logs/conversations/` met `*-brief.md` in de naam en `status: approved` in de frontmatter.
   - Toon de brief aan de gebruiker en vraag bevestiging dat dit de juiste is.

3. **Lees de brief volledig.** Extraheer:
   - `target_dir` (absolute pad)
   - Project naam
   - Welke commands, MCP servers, templates en strategy docs in het voorstel staan

4. **Verifieer de doelmap.**
   - Bestaat hij al? Is hij leeg? Bevat hij al een `.claude/` folder?
   - Als hij niet leeg is: STOP. Vraag of je mag overschrijven of dat ze een andere map willen.
   - Als hij niet bestaat: maak hem aan met `mkdir -p`.

5. **Maak de folderstructuur** op basis van het voorstel in de brief. Standaard altijd: `.claude/commands/`, `logs/conversations/`. Voorwaardelijk: `strategy/`, `templates/`, `content/{ideas,drafts,published}/`, `mcp-servers/<service>/`, `tools/`, `workflows/`. Als de brief een headless/scheduled component bevat (launchd, cron, `claude -p`): voeg `logs/costs/` toe en genereer een `/costs` slash command (zie `reference/architecture.md` §8).

6. **Genereer de bestanden** door templates uit `templates/` te lezen, placeholders in te vullen, en weg te schrijven naar de doelmap:

   | Doelbestand | Bron template | Wat invullen |
   |-------------|---------------|--------------|
   | `CLAUDE.md` | `templates/CLAUDE.md.template` | Rol, positionering, doelgroep, tone, werkregels, MCP-tools |
   | `README.md` | `templates/README.md.template` | Beschrijving, structuur-tree, commands-tabel, setup, workflow |
   | `.env.example` | `templates/env.example.template` | Per service een sectie met env vars + commentaar over herkomst |
   | `.claude/settings.local.json` | `templates/settings.local.json.template` | MCP servers met absoluut `cwd` (de target_dir) |
   | `.claude/commands/<naam>.md` | `templates/command.md.template` | Beschrijving, stappen, regels — uitgewerkt, geen TODO's |
   | `mcp-servers/<service>/server.py` | `templates/mcp-server/server.py.template` | Service naam, tools, env vars, endpoints |
   | `mcp-servers/<service>/requirements.txt` | `templates/mcp-server/requirements.txt.template` | Extra deps indien nodig |
   | `strategy/<naam>.md` | `templates/strategy-doc.md.template` | Domeincontent uit de brief |
   | `templates/<naam>.md` | `templates/content-template.md.template` | Output-structuur uit de brief |

   **Schrijf GEEN `.claude/settings.local.json` met `mcpServers` blok.** Dat werkt niet (zie `reference/architecture.md` sectie MCP server registreren). MCP servers worden in stap 8 via de CLI geregistreerd.

7. **Vul de templates inhoudelijk in.** Niet alleen placeholders vervangen — maak het geheel coherent. CLAUDE.md moet de werkregels en tone uit de brief weerspiegelen. Slash commands moeten échte stappen bevatten op basis van de workflow uit de brief, geen `<TODO>` of `// implement this`.

   **Voeg ook deze sectie toe aan elke nieuwe CLAUDE.md** (onderaan, vóór "Logging"):

   ```markdown
   ## Andere agents aanmaken / aanroepen

   Als je tijdens je werk ontdekt dat je een aparte, persistente agent nodig hebt voor een deelprobleem (geen sub-task die je zelf kan oplossen, maar een eigen folder met eigen tools/commands/credentials): gebruik de `meta-agent` MCP server. Die is in user-scope geregistreerd en automatisch beschikbaar.

   Stappen:
   1. **Check eerst of er al een agent voor bestaat**: `meta-agent.list_built_agents()` — geeft de hele registry terug. Als er al een agent met overlappend doel staat, stel voor om die te gebruiken
   2. Doe de discovery met de gebruiker — wat moet de nieuwe agent doen, voor wie, welke credentials, output, cadans
   3. `meta-agent.get_brief_template()` — haal het skeleton op
   4. Vul het skeleton volledig in op basis van de discovery (geen TODO's, geen lege secties)
   5. `meta-agent.create_agent(project_name, target_dir, brief_markdown, dry_run=True)` — toon het plan aan de gebruiker
   6. Bij expliciet akkoord: opnieuw aanroepen met `dry_run=False`
   7. Toon de output, verwijs naar `/verify` in de nieuwe agent

   Een bestaande agent aanroepen ipv een nieuwe maken: `cd <pad-uit-registry> && claude -p "<vraag>"`.

   Regels:
   - Nooit `dry_run=False` zonder akkoord van de gebruiker
   - `target_dir` moet onder `~/Projects/` liggen
   - Vul de brief met échte content, geen placeholder-tekst — een gefaalde brief = een gefaalde scaffold
   - Skip de duplicatie-check niet — `list_built_agents` is goedkoop en voorkomt onnodige scaffolds
   ```

8. **Schrijf alle bestanden.** Toon per bestand het pad terwijl je schrijft.

9. **Externe dependencies installeren** (indien van toepassing):
   - Als de brief externe MCP servers vermeldt die uit een git repo komen: clone ze naar een locatie buiten de agent-folder (typisch `~/<repo-naam>/`) en draai `npm install` of `pip install -r requirements.txt`.
   - Als de agent eigen Python MCP servers heeft in `mcp-servers/<service>/`: niets te installeren — `uv` regelt dependencies bij eerste run.
   - Toon de output van clone + install zodat de gebruiker ziet dat het lukt.

10. **MCP servers registreren bij Claude Code** (verplicht voor elke MCP in de brief):
    
    Voor elke MCP server, draai vanuit de doelmap:
    ```bash
    cd <target_dir> && claude mcp add <service-name> <command> <arg1> <arg2> ...
    ```
    
    Voorbeelden:
    - Node MCP (extern gekloond): `claude mcp add tradingview node /Users/<user>/tradingview-mcp/src/server.js`
    - Python MCP (intern via uv): `claude mcp add myservice /Users/<user>/.local/bin/uv -- run --with "mcp[cli]" python mcp-servers/myservice/server.py` (let op de `--` voor subprocess flags)
    
    Verifieer met `cd <target_dir> && claude mcp list` — elke server moet `✓ Connected` of `! Needs authentication` tonen (beide zijn OK; Failed is niet OK).

11. **Update de brief**: zet `status: scaffolded` in de frontmatter en voeg onderaan een `## Scaffolded` sectie toe met:
    - Tijdstempel
    - Lijst van aangemaakte bestanden (relatief aan target_dir)
    - Lijst van geregistreerde MCP servers met hun status

12. **Toon een tree** van de doelmap. Gebruik `tree -L 3` indien beschikbaar, anders een handmatige boom.

13. **Stel als volgende stap voor**:
    - `/verify <target_dir>` om te checken dat alles werkt
    - Daarna `.env` invullen met credentials (indien van toepassing)
    - Claude Code openen in de doelmap (de MCP servers zijn al geregistreerd, geen approval popup)

## Regels

- Schrijf NOOIT naar de doelmap zonder dat het pad expliciet bevestigd is in de brief of door de gebruiker.
- **Schrijf NOOIT een `mcpServers` blok in `.claude/settings.local.json`** — dat werkt niet en is verwarrend. Gebruik altijd `claude mcp add`.
- Als een MCP server in de brief staat: zorg dat `.env.example` alle bijbehorende variabelen documenteert (alleen voor MCPs met credentials — TradingView MCP heeft bv. geen `.env`).
- Als de brief vaag is over wat een command moet doen: stop en vraag, scaffold geen guess.
- Templates zijn skeletons. Vul ze met echte inhoud die past bij de discovery, niet met placeholder-tekst.
- Externe dependencies (clone + install + MCP register): zelf uitvoeren, geen huiswerk-lijstje voor de gebruiker. Vraag alleen bevestiging voor acties met blast radius (kill running processes, overschrijven van bestaande state).
- Gebruik `_load_env()` paden in Python MCP servers die naar de doelmap wijzen, niet naar deze meta-agent.
