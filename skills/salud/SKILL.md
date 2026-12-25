---
description: Checks the health of the memory and notes (paths that no longer exist, shifted anchors, stale figures, notes nothing links to, duplicate memories). Use it after saving or changing notes, and when the user asks to review the memory. The user may ask in Spanish or English, e.g. "salud de la memoria" / "revisa la memoria" / "memory health" / "check my notes".
allowed-tools:
  - Bash(neuromapa --salud*)
  - Bash(sh "${CLAUDE_PLUGIN_ROOT}/bin/neuromapa" --salud*)
  - PowerShell(neuromapa --salud*)
  - PowerShell(& "${CLAUDE_PLUGIN_ROOT}/bin/neuromapa.cmd" --salud*)
---

Check the memory with the Neuromapa doctor:

```
neuromapa --salud
```

If the shell cannot find `neuromapa`, run `sh "${CLAUDE_PLUGIN_ROOT}/bin/neuromapa" --salud`, or in PowerShell
`& "${CLAUDE_PLUGIN_ROOT}/bin/neuromapa.cmd" --salud`.

What to do with what it flags:

- **In the memory** (the notes in `~/.claude/projects/*/memory/`): fix it yourself, first checking against the disk or
  git that the new value is the right one.
- **In a project's files** (CLAUDE.md, documentation): fix it if you broke it in this conversation; otherwise tell the
  user what is flagged and ask before touching it.
- **A memory that no longer fits in one Read:** `neuromapa --partir nota.md` lists its pieces, and with `--mover 3-17`
  it builds the plan to move the old part into an archive note without losing a line (it changes nothing). Show the
  plan to the user and run the `--confirmar` that the plan gives only with their OK.
- The "to review" items are facts that may have gone stale: they are not urgent. If you check one against the code or
  git and the note is fine as it is, offer the user to silence it with `neuromapa --descartar-aviso PATH:LINE
  --motivo "why"`; with their OK, run it (it comes back only if that line changes, and `--descartados` lists them).
- **A line that says «arreglo listo» with `--aplicar` and some numbers:** the nightly pass already prepared that
  change. Show the user what changes (`neuromapa --propuestas`) and run that `--aplicar` only with their OK.

Write to the user in their own language. When done, summarize in a few lines what you fixed and what is left for the
user.
