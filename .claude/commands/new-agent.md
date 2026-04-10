# /new-agent

Start een discovery-flow voor een nieuwe agent. Eindigt met een brief op disk die `/scaffold` later kan oppakken.

## Stappen

1. **Lees `reference/architecture.md`** voor het patroon. Dit is bron van waarheid voor alle architectuurbeslissingen. Let extra op sectie 11 (wanneer deze template NIET past).

2. **Scope-check vóór de discovery.** Voor je de zes vragen stelt: verifieer dat deze template het juiste gereedschap is. Vraag één vraag:

   > *Wie of wat gaat deze agent aanroepen — een mens die in Claude Code werkt, of een applicatie/API die 'm programmatisch moet kunnen triggeren?*

   - **Antwoord: mens in Claude Code** → door naar stap 3. Dit is waar deze template voor is.
   - **Antwoord: applicatie / API / automatisch / meerdere users tegelijk** → stop. Leg uit dat Anthropic's **Claude Managed Agents** (`ant` CLI + `/v1/agents` API, beta `managed-agents-2026-04-01`) waarschijnlijk de juiste abstractie is, niet deze template. Verwijs naar `reference/architecture.md` sectie 11 voor de vergelijking. Vraag of de gebruiker alsnog lokaal wil beginnen als prototype (legitieme route: begin hier, verhuis later), of dat ze direct naar Managed Agents willen. Als ze kiezen voor Managed Agents: stop het command, dit is niet wat deze meta-agent bouwt.
   - **Antwoord: "geen idee"** → leg de trade-off in één alinea uit (lokaal + files + één gebruiker vs. hosted + API + multi-user) en vraag opnieuw. Niet raden.

3. **Stel de 6 discovery-vragen**, één voor één. Wacht op antwoord per vraag voor je doorgaat. Geen meerkeuzevragen tenzij de gebruiker erom vraagt.

   1. **Wat is deze agent voor?** (de daadwerkelijke taak — wat moet hij doen, voor wie)
   2. **Wie gebruikt hem?** (alleen jij / technische gebruikers / niet-technische gebruikers)
   3. **Wat is de workflow?** (de stappen die de gebruiker doorloopt, in volgorde)
   4. **Wat heeft credentials nodig?** (welke APIs moeten geauthenticeerd worden — LinkedIn, OpenAI, Google, etc.)
   5. **Wat is het output-formaat?** (markdown, posts, rapporten, code, beelden)
   6. **Wat is de cadans?** (eenmalig, dagelijks, on-demand)

4. **Vraag de projectnaam en doel-directory.** Bijvoorbeeld: `customer-research-agent` in `~/customer-research/`. Bevestig het volledige absolute pad. Default lokatie: `~/<project-name>/`.

5. **Maak een architectuurvoorstel** voor je iets schrijft naar disk. Toon:
   - Folderstructuur (boom)
   - Lijst van slash commands die je zou maken (met 1-regelbeschrijving)
   - Lijst van MCP servers (met de tools die ze zouden exposen)
   - Lijst van templates en strategy docs

   Als de gebruiker meer dan 5 commands voorstelt: vraag of dat echt allemaal in v1 nodig is. Klein beginnen wint.

6. **Wacht op akkoord** op het voorstel. Niet doorgaan zonder expliciete bevestiging.

7. **Schrijf de brief naar disk** in `logs/conversations/YYYY-MM-DD-<projectnaam>-brief.md` met dit format:

   ```markdown
   ---
   project: <naam>
   target_dir: <absolute pad>
   created: YYYY-MM-DD
   status: approved
   ---

   # Discovery brief: <naam>

   ## Doel
   <antwoord vraag 1>

   ## Gebruikers
   <antwoord vraag 2>

   ## Workflow
   <antwoord vraag 3, als genummerde lijst>

   ## Credentials nodig
   <antwoord vraag 4 — lijst van services>

   ## Output formaat
   <antwoord vraag 5>

   ## Cadans
   <antwoord vraag 6>

   ## Voorgestelde structuur

   ### Folders
   <boom>

   ### Slash commands
   - `/<naam>` — <beschrijving>
   - ...

   ### MCP servers
   - `<service>` — tools: <lijst>
   - ...

   ### Strategy docs
   - `strategy/<naam>.md` — <beschrijving>
   - ...

   ### Templates
   - `templates/<naam>.md` — <beschrijving>
   - ...

   ## Open vragen
   <wat nog onduidelijk is, als die er zijn>
   ```

7. **Vertel de gebruiker** dat de brief is opgeslagen op `<pad>` en dat ze `/scaffold` kunnen draaien om de agent te genereren. Niet zelf `/scaffold` aanroepen.

## Regels

- Geen aannames over welke commands of MCP servers nodig zijn voordat je de antwoorden hebt.
- Als de gebruiker zegt "doe maar wat logisch is", druk door — vraag specifiek naar de workflow. Logica zonder context produceert generieke agents.
- Als de workflow uit één stap bestaat: stel voor om er gewoon één slash command van te maken in plaats van een hele agent.
- Als de discovery laat zien dat dit eigenlijk een script of CLI tool moet zijn (geen LLM nodig): zeg dat en stop.
