# /verify

Health check van een gegenereerde agent. Default: meest recent gescaffolde agent uit `logs/conversations/`. Of: `$ARGUMENTS` = absoluut pad naar de doelmap.

## Stappen

1. **Bepaal de doelmap.**
   - Als `$ARGUMENTS` is meegegeven: gebruik dat pad.
   - Anders: lees de meest recente brief in `logs/conversations/` met `status: scaffolded` en pak de `target_dir`.
   - Bevestig het pad voor je iets doet.

2. **Check verplichte bestanden.** Per check: report ✓ of ✗ met file path.
   - `<target>/CLAUDE.md` bestaat en is niet leeg
   - `<target>/README.md` bestaat
   - `<target>/.claude/commands/` bevat minstens 1 `.md` bestand
   - `<target>/.env.example` bestaat (alleen als er MCP servers met credentials zijn)
   - **`<target>/.claude/settings.local.json` bevat GEEN `mcpServers` blok** — als hij dat wel doet, is dat een legacy fout (hoort niet meer, gebruik `claude mcp add`). Flag het.

3. **Verifieer geregistreerde MCP servers** via de Claude CLI:
   ```bash
   cd <target_dir> && claude mcp list
   ```
   - Per server in de brief: check dat hij in de output verschijnt
   - Status `✓ Connected` = OK
   - Status `! Needs authentication` = OK (OAuth nog niet doorlopen, server boot wel)
   - Status `Failed` of niet-aanwezig = ✗ — fix nodig

   Als een server uit de brief ontbreekt in `claude mcp list`: hij is nooit geregistreerd. Run zelf:
   ```bash
   cd <target_dir> && claude mcp add <name> <command> <args...>
   ```

4. **Boot test per MCP server** (extra zekerheid bovenop `claude mcp list`):
   - Voor elke server, draai een handmatige `initialize` JSON-RPC request via stdio:
     ```bash
     cd <target_dir> && (printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"verify","version":"1.0"}}}'; sleep 1) | perl -e 'alarm 10; exec @ARGV' -- <command> <args...>
     ```
   - **macOS heeft geen `timeout`** — gebruik `perl -e 'alarm N; exec @ARGV'` als alternatief.
   - Report ✓ als de server een geldig JSON-RPC response met `result` geeft, ✗ met de stderr/stdout anders.

5. **Check `.env.example` dekking** (alleen voor agents met eigen Python MCP servers in `mcp-servers/`).
   - Lees alle `.py` bestanden onder `<target>/mcp-servers/`.
   - Zoek naar `env.get("..." )` calls en hardcoded env-key references.
   - Vergelijk met de keys in `.env.example`.
   - Report welke variabelen in code voorkomen maar niet in `.env.example` gedocumenteerd staan.

6. **Cross-check slash commands.** Per `.md` in `<target>/.claude/commands/`:
   - Bevat het echte stappen (geen `TODO`, `placeholder`, `<...>`, `// implement`)?
   - Als het verwijst naar bestanden (`templates/...`, `strategy/...`): bestaan die?

7. **Eindrapport.** Lijst van checks met ✓/✗ in groepen:
   - Bestanden
   - MCP registratie (via `claude mcp list`)
   - MCP boot test (via stdio initialize)
   - Env coverage
   - Command kwaliteit

   Als alles ✓: zeg "klaar voor gebruik, open Claude Code in `<target_dir>`". Als er ✗ in zit: lijst de fixes in volgorde van prioriteit (boot failures eerst, dan registratie, dan ontbrekende bestanden, dan kwaliteitsissues).

## Regels

- **Niet vertrouwen op `.claude/settings.local.json` voor MCP discovery.** Claude Code leest MCP servers uit `~/.claude.json` (via `claude mcp add`) of uit een `.mcp.json` in de project root. Een `mcpServers` blok in `settings.local.json` doet **niets**.
- Boot tests zijn geen optionele check. Een MCP server die niet start = een agent die niet werkt.
- Als een check faalt: rapporteer hem, ga door met de rest. Stop niet bij de eerste fout.
- Toon NOOIT secrets uit `.env`. Als je `.env` per ongeluk opent: niet de inhoud loggen, alleen de keys.
- Boot test + `claude mcp list` moeten beide ✓ zijn vóór je "klaar voor gebruik" zegt.
- **Als de fix triviaal is (een MCP register-call missen), voer hem zelf uit** in plaats van naar de gebruiker te delegeren.
