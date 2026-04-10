# /add-command

Voeg een slash command toe aan een bestaande agent. `$ARGUMENTS` = absoluut pad naar de doelmap (verplicht).

## Stappen

1. **Verifieer de doelmap.** Check dat `<target>/.claude/commands/` bestaat. Zo niet: STOP, dit is geen Claude Code agent.

2. **Lees `<target>/CLAUDE.md`** voor context over de agent (rol, tone, conventies). Het nieuwe command moet daarbij passen — zelfde taal, zelfde stijl.

3. **Lees `reference/architecture.md`** sectie 4 (Slash command conventie) voor het patroon.

4. **Lees `templates/command.md.template`** als basis.

5. **Stel de discovery-vragen** voor het nieuwe command, één voor één:
   1. Wat is de naam? (kebab-case, zonder leading slash)
   2. Wat doet het, in 1 regel?
   3. Welke input krijgt het van de gebruiker (`$ARGUMENTS`)?
   4. Wat zijn de stappen, in volgorde?
   5. Welke bestanden leest/schrijft het?
   6. Heeft het safety gates nodig (bevestiging vóór destructieve actie)?
   7. Welke MCP-tools of strategy docs gebruikt het?

6. **Check op overlap.** Lees de bestaande `.md`-bestanden in `<target>/.claude/commands/`. Als er een command is met grote overlap: wijs daarop en vraag of dit een uitbreiding moet worden of een apart command.

7. **Toon een draft** van het command (gebaseerd op het template, ingevuld met de antwoorden). Vraag bevestiging.

8. **Schrijf het bestand** naar `<target>/.claude/commands/<naam>.md`.

9. **Update README.md** van de doelmap: voeg het command toe aan de commands-tabel als die bestaat. Alleen het nieuwe command toevoegen, niets anders herschrijven.

10. **Vertel de gebruiker** dat ze Claude Code moeten herstarten in de doelmap om het command beschikbaar te maken.

## Regels

- Geen command schrijven dat al bestaat zonder bevestiging.
- Het command moet zelfstandig draaibaar zijn — alle context die het nodig heeft staat in het `.md` bestand of in bestanden die het expliciet leest.
- Geen frontmatter in command files (de bestaande agents gebruiken dat niet).
- Match de taal van bestaande commands in dezelfde agent (Nederlands of Engels — niet mixen).
