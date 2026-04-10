# Conversations

Discovery briefs and session logs for the meta-agent. These files are user-specific and gitignored (except this README).

Format: `YYYY-MM-DD-topic.md`

## Discovery briefs

Output of `/new-agent`. Name: `YYYY-MM-DD-<project-name>-brief.md`.

Frontmatter:

```yaml
---
project: <name>
target_dir: <absolute path>
created: YYYY-MM-DD
status: discovered | approved | scaffolded
---
```

Contents: purpose, users, workflow, credentials, output format, cadence, proposed structure, open questions.

Statuses:
- `discovered` — questions answered, proposal made, not yet confirmed
- `approved` — user approved, ready for `/scaffold`
- `scaffolded` — files created in target_dir

## Session logs

Name: `YYYY-MM-DD-<topic>.md`. No frontmatter required.

Contents:
- What was discussed or built
- Decisions made (and why)
- Open action items
