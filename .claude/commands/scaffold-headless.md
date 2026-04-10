# /scaffold-headless

Niet-interactieve variant van `/scaffold`. Bedoeld om aangeroepen te worden door de `meta-agent` MCP server (`create_agent` tool) zodat andere agents nieuwe persistente agents kunnen aanmaken zonder mens-in-de-loop.

**Verschil met `/scaffold`**: geen vragen aan de gebruiker, geen "is dit de juiste brief?", strikte whitelist op `target_dir`, faalt hard bij conflicten in plaats van te vragen.

## Input

`$ARGUMENTS` is het absolute pad naar een brief in `logs/conversations/`. Verplicht. Geen default, geen "meest recente"-fallback.

## Stappen

1. **Lees `reference/architecture.md`** voor het patroon. Dit is bron van waarheid.

2. **Lees de brief op `$ARGUMENTS`.** Als het bestand niet bestaat: print `STATUS: error: brief not found at <pad>` en stop.

3. **Parse de frontmatter en valideer:**
   - `target_dir` aanwezig en absoluut pad
   - `project` aanwezig
   - `status: approved` (anders: `STATUS: error: brief status is not approved`)

4. **Whitelist-check op `target_dir`** — verplicht, geen overrides:
   - Moet absoluut pad zijn
   - Moet beginnen met `~/Projects/`
   - Mag NIET binnen `the agent-template directory itself` liggen
   - Mag NIET een dotfile-pad zijn (`/.claude/`, `/.config/`, etc.)
   - Bij overtreding: print `STATUS: error: target_dir outside whitelist: <pad>` en stop.

5. **Bestaans-check op `target_dir`:**
   - Bestaat hij al en is hij niet leeg? → print `STATUS: error: target_dir exists and is not empty: <pad>` en stop. Geen overschrijven, geen prompts.
   - Bestaat hij niet? → maak hem aan met `mkdir -p`.

6. **Lees brief volledig.** Extraheer:
   - Welke folders nodig zijn (standaard altijd: `.claude/commands/`, `logs/conversations/`)
   - Welke commands (uit "Slash commands" sectie)
   - Welke MCP servers (uit "MCP servers" sectie)
   - Welke templates en strategy docs

7. **Maak de folderstructuur** in `target_dir` — alleen wat de brief vraagt. Standaard: `.claude/commands/`, `logs/conversations/`. Voorwaardelijk: `strategy/`, `templates/`, `content/{ideas,drafts,published}/`, `mcp-servers/<service>/`, `tools/`, `workflows/`.

8. **Genereer de bestanden** door templates uit `templates/` (deze meta-agent dir) te lezen, placeholders in te vullen, en weg te schrijven naar `target_dir`. Volg dezelfde mapping-tabel als `/scaffold` stap 6. **Vul met echte inhoud uit de brief**, geen `<TODO>` of placeholder-tekst.

9. **Schrijf alle bestanden.** Houd een lijst bij van wat je schreef (relatief pad t.o.v. `target_dir`) — die komt straks in de output.

10. **Externe dependencies** (alleen als brief externe MCP servers vermeldt die uit een git repo komen): clone naar locatie buiten de agent-folder en draai install. Als clone of install faalt: log de fout, gaat door, vermeld in de output.

11. **MCP servers registreren bij Claude Code** voor elke MCP in de brief:
    ```
    cd <target_dir> && claude mcp add <service-name> <command> <args...>
    ```
    
    Voor Python MCP servers via uv:
    ```
    claude mcp add <service> $(which uv) -- run --with "mcp[cli]" python mcp-servers/<service>/server.py
    ```
    
    Houd per server bij of registratie lukte. Faalt registratie? → log het, gaat door. De agent is alsnog gescaffold; de gebruiker kan handmatig registreren.

12. **Update de brief**: zet `status: scaffolded` in de frontmatter en voeg onderaan een `## Scaffolded` sectie toe met tijdstempel + lijst van aangemaakte bestanden + lijst van geregistreerde MCP servers met status.

13. **Update de agent-registry** in `registry/agents.md`:
    - Voeg een rij toe aan de "Snelle index"-tabel met: agent-naam (bold), pad (relatief op `~/`), status `active`, één-zinsdoel uit de brief
    - Voeg een sectie toe onder "Per-agent details" met: pad, status (`active. Gescaffold via meta-agent op YYYY-MM-DD`), gebruiker, doel, lijst van slash commands met één-regel beschrijving, MCP servers, hoe andere agents 'm aanroepen (`cd <pad> && claude -p "<vraag>"`), pad naar de brief
    - Houd het format consistent met de bestaande secties — kopieer een bestaande agent als template
    - Als er al een agent met dezelfde naam in de registry staat: stop met `STATUS: error: agent name '<naam>' already in registry` (geen overschrijven)

14. **Print het resultaat in dit exacte format** naar stdout (parseable door de MCP server):

    ```
    STATUS: ok
    TARGET_DIR: <absoluut pad>
    PROJECT: <project naam>
    
    FILES_CREATED:
    - <relatief pad>
    - <relatief pad>
    ...
    
    MCP_SERVERS:
    - <naam>: <connected | needs_auth | failed: <reden>>
    ...
    
    NEXT_STEPS:
    - .env invullen met credentials (als van toepassing)
    - /verify draaien om te checken
    - Claude Code openen in <target_dir>
    ```

    Bij elke fout: één regel `STATUS: error: <reden>` en stop. Geen partial scaffolds zonder error status.

## Regels

- **Geen interactie.** Geen "weet je het zeker?", geen "kies een optie". Als iets onduidelijk is in de brief: faal met `STATUS: error: brief incomplete: <wat er mist>`.
- **Whitelist is hard.** Geen escape, ook niet "voor één keer". Als een agent buiten Projects/ moet wonen, doet de mens dat handmatig.
- **Geen overschrijven.** Bestaande target_dir met inhoud → fail. Punt.
- **Schrijf NOOIT een `mcpServers` blok in `.claude/settings.local.json`** — gebruik altijd `claude mcp add`.
- **Output op stdout, niets in stderr behalve warnings.** Stdout wordt door de MCP server geparseerd.
- **Als een MCP-registratie faalt: doorgaan, niet stoppen.** De scaffold zelf is gelukt; registratie kan handmatig.
- **Vul templates inhoudelijk** met echte content uit de brief. Een command met `// TODO` is een gefaalde scaffold.
