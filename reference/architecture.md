# Architectuurpatroon

Dit document beschrijft het patroon dat elke gescaffolde agent volgt. `/new-agent`, `/scaffold`, `/verify`, `/add-command` en `/add-mcp` consulteren dit bestand zodat de regels niet in elk command gedupliceerd hoeven te worden.

Bron: gedestilleerd uit `the reference implementation (e.g. a social-media-strat agent)`.

---

## 1. Filosofie (8 regels)

1. **File-based, niet platform-based.** Alles in een map. Geen SaaS, geen UI, geen dashboards, geen hosting. Een agent = folder + Claude Code abonnement.

2. **Model-agnostic.** De architectuur werkt met elke harness die files kan lezen en tools kan aanroepen (Claude Code, OpenCode, Codex). Waarde zit in instructies en workflows, niet in de provider.

3. **MCP servers voor credentials.** Elke geauthenticeerde API krijgt een eigen lokale MCP server. De server laadt credentials uit `.env` binnen z'n eigen process. De LLM ziet alleen de tool-interface, nooit de credentials. Niet onderhandelbaar.

4. **Slash commands voor herhaalbaar werk.** Als de gebruiker iets meer dan twee keer doet, wordt het een slash command in `.claude/commands/` met stap-voor-stap instructies.

5. **Templates als startpunt, niet als dwangbuis.** Geef structuur (sectienamen, narratieve flow), geen kopij. Templates zijn skeletons.

6. **Logging.** Na substantiële werksessies een samenvatting in `logs/conversations/YYYY-MM-DD-onderwerp.md`.

7. **Geen wrappers.** Als het kan met een map, een markdown-bestand en een CLI-tool: bouw geen webapp. Het punt van deze agents is laten zien dat AI-waarde uit denken en structuur komt, niet uit software.

8. **Quality checks vóór output.** Controleer wat je oplevert (spelling, branding, tone, factcheck) vóór je het aan de gebruiker toont.

---

## 2. Folderstructuur

Standaard layout voor een content-producerende agent:

```
project-root/
├── CLAUDE.md                    # Rol, voice, regels, workflow
├── README.md                    # Project overview
├── .env                         # Credentials (LLM ziet ze nooit)
├── .env.example                 # Template voor .env, gedocumenteerd
├── .claude/
│   ├── commands/                # Slash commands (één .md per command)
│   └── settings.local.json      # MCP server configuratie
├── strategy/                    # Domeinspecifieke kennis (positionering, regels)
├── templates/                   # Herbruikbare startpunten (post templates, briefs)
├── content/                     # Werkbestanden, georganiseerd op lifecycle
│   ├── ideas/
│   ├── drafts/
│   └── published/
├── logs/
│   └── conversations/           # Sessiesamenvattingen
├── mcp-servers/                 # Lokale MCP servers voor geauthenticeerde APIs
│   └── service-name/
│       ├── server.py            # FastMCP-based server
│       └── requirements.txt
├── tools/                       # Optionele CLI helpers (geen credentials)
└── workflows/                   # Procedurele documentatie (mapt naar commands)
```

Niet elke agent heeft alle mappen nodig. Een agent zonder content lifecycle laat `content/` weg. Een agent zonder externe APIs laat `mcp-servers/` weg. Een research-agent heeft misschien `sources/` en `reports/` in plaats van `content/`. Houd het bij wat de workflow daadwerkelijk vraagt.

---

## 3. CLAUDE.md conventie

CLAUDE.md is de instructie aan de agent. Standaardsecties:

- **Titel + één-zinsdefinitie van de rol** (eerste alinea)
- **Kernpositionering** — wie de agent is, voor wie, wat de toon is
- **Doelgroep** — voor wie produceert deze agent? (indien relevant)
- **Tone of Voice** — taal, register, do's en don'ts
- **Werkregels / Contentregels** — wat moet altijd, wat mag nooit
- **Werkafspraken** — operationele afspraken (bv. "vraag bevestiging vóór publicatie")
- **Logging** — wanneer en hoe te loggen
- **Externe integraties** — welke MCP-tools beschikbaar zijn en wanneer ze gebruikt worden
- **Design context** (optioneel) — visuele identiteit, kleuren, fonts

Stijl: prescriptief, direct, geen marketing-fluff. Regels als "Werkafspraken" zijn niet onderhandelbaar.

Taal: matchen aan gebruikersvoorkeur.

---

## 4. Slash command conventie

Eén `.md`-bestand per command in `.claude/commands/`. Geen frontmatter — pure markdown instructies.

Standaardstructuur:
1. **Korte beschrijving** (1 regel boven de stappen)
2. **Input** — gebruik `$ARGUMENTS` voor parameters die de gebruiker meegeeft
3. **Stappen** — 3 tot 8 sequentiële acties
4. **Per stap**: lees bestand(en), pas logica toe, output, vraag bevestiging bij destructieve acties
5. **Safety gates** — confirmation vóór publish/comment/calendar update/destructieve operaties
6. **Cross-references** — verwijs naar strategy docs, templates, CLAUDE.md
7. **Output format** — specificeer exacte file path en bericht aan gebruiker

De commands moeten zelfdragend zijn: een nieuwe sessie moet `/command` kunnen draaien zonder voorkennis uit een eerdere sessie.

---

## 5. MCP server conventie (Python + FastMCP)

Elke geauthenticeerde API krijgt een eigen folder onder `mcp-servers/`:

```
mcp-servers/{service}/
├── server.py            # FastMCP server, laadt .env intern
└── requirements.txt     # Minimaal: mcp[cli]>=1.0.0
```

Patroon van `server.py`:

1. **Imports**: `from mcp.server.fastmcp import FastMCP` + stdlib (urllib, json, pathlib)
2. **ENV_PATH** = pad naar `.env` in de project root (twee niveaus boven `server.py`)
3. **`_load_env()`** helper — leest `.env` zonder `os.environ` te vervuilen, returned dict
4. **`_update_env(updates)`** helper — patcht `.env` (bv. voor token storage na OAuth)
5. **HTTP helpers** — wrapper rond `urllib.request`, returned `(status, headers, body)` of raised RuntimeError
6. **MCP server init**: `mcp_server = FastMCP("naam", instructions="...")`
7. **Tools** met `@mcp_server.tool()` decorator
8. **Error handling**: catch alle exceptions in tools, return error string (geen stack traces naar de LLM)
9. **OAuth (indien nodig)**: callback server in background thread, state in module-level dict met threading.Lock

Regels:
- Credentials nooit als parameter in een tool. Altijd intern uit `.env` laden.
- Tool returns moeten strings of dicts zijn die de LLM kan tonen.
- Geen secrets in error messages.
- Server moet booten zonder geldige credentials (auth-tools moeten altijd kunnen starten — anders kun je niet authenticeren).

## MCP server registreren bij Claude Code

**LET OP — dit is non-obvious**: Claude Code leest MCP servers **niet** uit `.claude/settings.local.json`. De juiste plekken zijn:

1. **`.mcp.json` in de project root** (committed, project-scope) — vereist een approval-popup bij eerste sessie en wordt opgeslagen in `enabledMcpjsonServers` in `~/.claude.json`. Goed voor team-projects.
2. **`claude mcp add` CLI** (lokale, user-private scope) — directe registratie zonder approval-popup. **Beste keuze voor persoonlijke agents.** Slaat op in `projects[<dir>].mcpServers` in `~/.claude.json`.

**Aanbevolen pattern voor scaffold**:

```bash
cd <target_dir> && claude mcp add <service-name> <command> <arg1> <arg2> ...
```

Voorbeeld voor een Python MCP server via uv:
```bash
cd ~/myproject && \
  claude mcp add myservice $(which uv) -- \
  run --with "mcp[cli]" python mcp-servers/myservice/server.py
```

Voorbeeld voor een Node MCP server (extern gekloond):
```bash
cd ~/myproject && \
  claude mcp add tradingview node ~/tradingview-mcp/src/server.js
```

**Verificatie na registratie**:
```bash
cd <target_dir> && claude mcp list      # toont alle servers + status
cd <target_dir> && claude mcp get <name> # toont detail + scope
```

Een geregistreerde server toont `Status: ✓ Connected` als hij gezond boot. `! Needs authentication` betekent OAuth-flow nog niet doorlopen — dat is een andere status, geen falure.

**Wat NIET werkt**: het schrijven van een `mcpServers`-blok in `.claude/settings.local.json`. Dat bestand wordt door Claude Code gebruikt voor andere settings (allowed tools, approved external includes, etc.) maar **niet** voor MCP server discovery. Als je het er toch in zet, gebeurt er gewoon niks.

**Argumenten met flags**: gebruik `--` om subprocess-flags te scheiden van `claude mcp add`'s eigen flags:
```bash
claude mcp add my-server -- my-command --some-flag arg1
```

Bij Python servers via `uv run` heb je de `--with` flag nodig — daarom is `--` essentieel.

---

## 6. Naming conventies

| Type | Patroon |
|------|---------|
| Ideas | `YYYY-MM-DD-slug.md` |
| Drafts | `YYYY-MM-DD-{platform}-slug.md` |
| Published | Zelfde als drafts |
| Calendar | `YYYY-MM.md` |
| Logs | `YYYY-MM-DD-onderwerp.md` |
| Discovery briefs | `YYYY-MM-DD-<projectnaam>-brief.md` |
| Generated assets | `generated-YYYYMMDD-HHMMSS-slug.{ext}` |
| Strategy docs | `kebab-case.md` |
| Slash commands | `kebab-case.md` (zonder leading slash in filename) |

---

## 7. Content lifecycle (alleen voor content-producerende agents)

```
ideas/  →  drafts/  →  (review/optimize)  →  published/
                                                ↓
                                         calendar update
```

Bestanden bewegen tussen mappen, niet kopiëren. Een idee dat draft wordt verlaat `ideas/`. Een draft die published wordt verlaat `drafts/`.

Niet elke agent is content-producerend. Een research-agent kan `questions/ → research/ → reports/` doen. Een ops-agent misschien `requests/ → playbooks/ → executions/`. Het patroon is "directories als lifecycle stages", niet de specifieke namen.

---

## 8. Kosten-tracking bij headless runs

Agents met een headless/scheduled component (`scripts/headless/`, launchd plists) verbruiken Claude API tokens bij elke `claude -p` aanroep. Zonder tracking heb je geen inzicht in kosten per agent, per run of per maand.

### Wanneer relevant

- De agent heeft een wrapper-script dat `claude -p` aanroept (bv. via launchd, cron)
- De wrapper draait onbeheerd — er kijkt geen mens mee

**Niet relevant** als de agent alleen standalone Python scripts draait zonder Claude API (bv. directe API-calls via MCP servers). Dan zijn er geen Claude-tokens te tracken.

### Implementatie

1. **JSON output parsen**: draai `claude -p` met `--output-format json`. De output bevat `usage.input_tokens` en `usage.output_tokens` per turn, plus `model` info.

2. **Loggen naar `logs/costs/YYYY-MM.csv`** (semicolon-delimited, NL-format):

   ```
   Datum;Tijd;Command;Model;Input tokens;Output tokens;Geschatte kosten USD;Exit code
   10-04-2026;17:00;/timesheet-week;opus;12450;3200;0.18;0
   ```

   Geschatte kosten: `(input * input_price + output * output_price)`. Prijzen hardcoden per model of uit een config lezen.

3. **Slash command `/costs [maand]`**: leest het CSV, toont totalen per week/maand, gemiddelde per run, duurste run. Read-only, geen API calls.

4. **In het wrapper-script** (`scripts/headless/*.sh`):

   ```bash
   CLAUDE_OUTPUT=$(mktemp)
   "$CLAUDE_BIN" -p "$PROMPT" --output-format json > "$CLAUDE_OUTPUT" 2>&1
   # Parse usage en append naar logs/costs/
   python3 scripts/parse_costs.py "$CLAUDE_OUTPUT" >> "logs/costs/$(date +%Y-%m).csv"
   rm -f "$CLAUDE_OUTPUT"
   ```

5. **In `.gitignore`**: `logs/costs/` mee-committen (geen secrets, wel nuttige history) of excluden (per voorkeur gebruiker).

### Wat NIET doen

- Geen real-time budget enforcement in het script (dat doet `--max-budget-usd` al)
- Geen aparte MCP server voor kosten — een CSV + slash command is genoeg
- Geen tracking van interactieve sessies — die zie je via `/usage` in Claude Code zelf

---

## 9. Quality gates (verplichte checks vóór output)

- **Tekst**: tone, lengte, factuele claims, geen buzzwords
- **Beelden**: spelling op tekst-in-beeld, brand colors, geen generische AI-look
- **Code**: linting, geen secrets gehardcodeerd
- **Publicatie**: bevestiging van de gebruiker, calendar/log update als blocking step

Een quality check die de gebruiker mag overslaan is geen quality check. Als iets blocking is, schrijf het zo in het slash command.

---

## 10. Wat NIET in een agent thuishoort

- Custom UI / web frontend
- Database (een map met markdown is een database)
- Auth-systeem voor users (de gebruiker = degene die Claude Code draait)
- API endpoints
- Hosting / deployment
- "Agent framework" abstracties

Als je iets van dit lijstje overweegt: stop en heroverweeg. Het hoort bijna nooit thuis in dit patroon.

---

## 11. Wanneer welke abstractie

| Probleem | Oplossing |
|----------|-----------|
| Iets dat de gebruiker vaak handmatig uitlegt aan de agent | Werkregel in `CLAUDE.md` |
| Iets dat de gebruiker meer dan twee keer als stappenplan uitvoert | Slash command in `.claude/commands/` |
| Iets dat domeinkennis vereist (positionering, regels, context) | Strategy doc in `strategy/` |
| Iets dat geauthenticeerd is bij een externe API | MCP server in `mcp-servers/` |
| Een herbruikbare structuur voor output (post format, rapport format) | Template in `templates/` |
| Een kleine CLI-helper zonder credentials (filename gen, conversie) | Tool in `tools/` |
| Een procedurele uitleg voor de mens, niet de agent | Workflow in `workflows/` |
| Een agent met headless runs die tokens verbruikt | Kosten-tracking in `logs/costs/` + `/costs` command (zie §8) |

Bij twijfel: kies de simpelste optie en kijk of het werkt. Abstractie achteraf toevoegen is goedkoper dan abstractie vooraf weghalen.

---

## 12. Wanneer dit patroon NIET past: Managed Agents

Anthropic heeft een hosted service: **Claude Managed Agents** (`ant` CLI + `/v1/agents`, `/v1/environments`, `/v1/sessions` API, beta `managed-agents-2026-04-01`). Die lost een ander probleem op dan deze template. Weet wanneer je wijst naar welke.

### De kernvraag

**Zit er een mens achter Claude Code tijdens het werk?**

- **Ja** → deze template. Eén persoon, lokale machine, interactieve sessie, files + MCP + slash commands.
- **Nee** → Managed Agents. Agent wordt aangeroepen door een applicatie, draait in een gehoste container, streamt events terug.

### Vergelijking

| Aspect | Deze template | Managed Agents |
|---|---|---|
| Wie roept de agent aan | Een mens in Claude Code | Een applicatie via API |
| Waar draait het | Lokale machine | Gehoste cloud containers |
| Hoe definieer je de agent | `CLAUDE.md` + `.claude/commands/` | `POST /v1/agents` met model, system, tools |
| Hoe authenticeer je APIs | Lokale MCP server laadt `.env` | MCP servers + OAuth in Managed Agents runtime |
| Schaal | Eén gebruiker tegelijk | Meerdere sessies parallel |
| Versionering | Git | `agent.version` veld (date-versioned toolsets) |
| Kosten | Claude-abonnement | API credits + hosted runtime |
| Debuggen | Open de folder, lees de files | SSE event stream, session inspection |

### Signalen dat het Managed Agents moet zijn

Als de gebruiker iets zegt als:

- "Ik wil dit kunnen aanroepen vanuit [andere applicatie / mijn backend / een Zapier]"
- "Het moet draaien zonder dat ik erbij ben"
- "Meerdere klanten/users moeten dit tegelijk kunnen gebruiken"
- "Het moet een API-endpoint worden"
- "Het moet op een server draaien"
- "Het is onderdeel van een product dat we verkopen"

→ stop de discovery en leg uit dat Managed Agents de juiste abstractie is, niet deze template.

### Signalen dat het deze template moet zijn

- "Ik wil dit zelf kunnen draaien als ik eraan werk"
- "Ik wil de files zelf kunnen zien en aanpassen"
- "Het is voor mijn eigen workflow / mijn eigen bedrijf"
- "Ik wil niet betalen voor hosting als het niet nodig is"
- "Ik wil eerst zien of het überhaupt werkt voor ik iets bouw"

→ deze template. Simpelste werkende oplossing wint.

### Grijs gebied: hybride

Soms is het antwoord beide. Bijvoorbeeld: je bouwt hier eerst een prototype-agent om een workflow uit te vogelen, en als dat staat porteer je het naar Managed Agents voor productie. Dat is een legitieme route — begin lokaal, verhuis als er echt een multi-user- of API-eis is. Bouw niet meteen voor schaal die je niet hebt.

### Wat deze meta-agent doet

Deze meta-agent bouwt **altijd** agents volgens deze template. Hij bouwt niet met Managed Agents. Wat hij wél doet is aan de poort checken of de template het juiste antwoord is, en de gebruiker naar Managed Agents wijzen als dat beter past. Zie `.claude/commands/new-agent.md` voor hoe de scope-check in de discovery zit. Zie §11 voor de "Wanneer welke abstractie" tabel.

---

## 13. Agents die andere agents aanmaken (`meta-agent` MCP server)

De meta-agent stelt zichzelf bloot als MCP server (`mcp-servers/meta-agent/server.py`) zodat een gebouwde agent vanuit elke Claude Code sessie nieuwe persistente agents kan scaffolden — zonder eerst naar de agent-template directory te switchen.

### Mechanisme

```
agent X (in eigen sessie)
  └─ MCP tool: meta-agent.create_agent(project_name, target_dir, brief_markdown, dry_run)
       └─ schrijft brief naar agent-template/logs/conversations/
       └─ spawnt: claude -p "/scaffold-headless <brief>" --cwd agent-template/
            └─ /scaffold-headless leest brief, maakt folders, vult templates, registreert MCP servers
       └─ returned STATUS + lijst van files + MCP-server status
```

De MCP server is geregistreerd in **user scope** (`claude mcp add -s user meta-agent ...`) zodat hij automatisch beschikbaar is in elke Claude Code sessie, ongeacht working directory.

### Vier tools

| Tool | Doel |
|---|---|
| `list_agents` | Toon raw briefs in `logs/conversations/` (naming-conflict check bij `create_agent`) |
| `list_built_agents` | Return de geredigeerde agent-registry (`registry/agents.md`) — gebruik dit vóór je een nieuwe agent voorstelt, om duplicatie te voorkomen |
| `get_brief_template` | Markdown skeleton dat de aanroepende agent invult op basis van discovery |
| `create_agent` | Schrijf brief + scaffold + update registry + return resultaat. `dry_run` default `true` |

### Dry-run is standaard

Eerste aanroep van `create_agent` is altijd `dry_run=true` (default). Dat valideert input zonder iets te schrijven en returned een plan: target_dir whitelist check, brief frontmatter check, "wat er zou gebeuren". De aanroepende agent **moet** dat plan tonen aan de gebruiker en expliciet akkoord vragen voor hij `dry_run=false` aanroept.

Reden: jouw eigen regel uit `CLAUDE.md` is "Vraag eerst, scaffold daarna. Sla nooit `/new-agent` over." `dry_run=true` als default verplicht die loop ook bij agent-naar-agent calls.

### Whitelist op `target_dir`

Hard, geen overrides:

- **Toegestaan**: paden onder `~/Projects/` (configureerbaar via `META_AGENT_ALLOWED_PREFIX` env var)
- **Verboden**: alles erbuiten, alles met de agent-template dir zelf, `/.claude/`, `/.config/`, `/.ssh/` in het pad
- **Bestaande target_dir**: alleen als hij leeg is, anders fail

Als een agent buiten `Projects/` moet wonen, doet de mens dat handmatig via `/new-agent` + `/scaffold` in een sessie in de meta-agent directory.

### Wat het NIET doet

- Geen update van bestaande agents (`/add-command`, `/add-mcp` zijn lokaal werk in v1)
- Geen overschrijven van bestaande target_dirs
- Geen scaffold zonder gevulde brief — `STATUS: error: brief incomplete: <wat er mist>`
- Geen interactie met de gebruiker — die loop zit bij de aanroepende agent, niet hier

### Spawn-flags voor de subprocess

`create_agent` spawnt `claude -p` met deze flags, en die zijn niet onderhandelbaar:

- `--dangerously-skip-permissions` — headless mode kan geen permission-popups tonen, dus deze flag laat de sub-Claude tools draaien zonder approval. Veilig hier omdat de scope al strak is afgebakend door de whitelist + brief-validatie vóór de sub-Claude überhaupt start.
- `--add-dir <target_dir>` — voegt de target dir toe als allowed working directory, zodat de sub-Claude in `target_dir/.claude/` kan schrijven (anders blokkeert de harness's sensitive-path bescherming).
- `--output-format text` — gewone stdout, geparseerd door de MCP server.

Het succes-criterium in `create_agent` vereist drie checks (alle drie true): `/scaffold-headless` rapporteert eerste regel `STATUS: ok`, `target_dir/CLAUDE.md` bestaat, en `target_dir/.claude/commands/` bevat ten minste één file. Twee van de drie is nog steeds een failure.

### Hoe een agent dit gebruikt

Conventie die elke gescaffolde agent in z'n CLAUDE.md krijgt:

> Als je tijdens je werk ontdekt dat je een aparte, persistente agent nodig hebt voor een deelprobleem (geen sub-task die je zelf kan, maar een eigen folder met eigen tools/commands/credentials): gebruik de `meta-agent` MCP server. Stappen:
> 1. Doe de discovery met de gebruiker — wat moet de nieuwe agent doen, voor wie, met welke credentials, output, cadans
> 2. Roep `meta-agent.get_brief_template()` om het skeleton op te halen
> 3. Vul het skeleton volledig in (geen TODO's)
> 4. Roep `meta-agent.create_agent(..., dry_run=true)` aan en toon het plan aan de gebruiker
> 5. Bij akkoord: `meta-agent.create_agent(..., dry_run=false)`
> 6. Toon de output, verwijs naar `/verify` in de nieuwe agent

### Managed Agents variant

In Managed Agents bestaat het concept "scaffold een folder op disk" niet — agents zijn API-objecten (`POST /v1/agents`). De equivalent zou zijn: een Managed Agent die een tool heeft die `POST /v1/agents` aanroept met de juiste config. Dat is een ander mechanisme en hoort daar gebouwd te worden, niet hier. Zie sectie 11 voor wanneer je sowieso bij Managed Agents moet zijn in plaats van bij deze template.
