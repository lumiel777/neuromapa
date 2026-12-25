**English** | [Español](probar.md)

# Testing Neuromapa

Thanks for trying it before anyone else. It takes about 20 minutes. What helps most is knowing **where you got
stuck** and **whether what it says about your notes is true**.

## Before you start

- Claude Code installed and signed in.
- Python 3.10 or newer. To see which you have: `python --version` (on Mac and Linux, `python3 --version`; on Windows
  `py -3 --version` also works). If you don't have it, get it from [python.org](https://www.python.org/downloads/).
- git, because Claude Code downloads the plugin with git: `git --version` has to answer. On Windows it comes with
  [Git for Windows](https://git-scm.com/downloads).
- Note the time: we want to know how long it takes someone who has never seen it.

## 1. Install

Follow only the [README](../README.md), without help:

```
claude plugin marketplace add lumiel777/neuromapa
claude plugin install neuromapa@neuromapa
```

## 2. Try it

1. Open a new Claude Code session in one of your projects.
2. Type `/neuromapa:salud`. Write down **only the numbers** on the first line (serious, warnings, to review) and check
   whether what it flags is true: do those paths really no longer exist? Are those facts really stale?
3. Type `/neuromapa:sobre` and a topic you know is in your notes. Were the notes it says to read first the right ones?
4. Type `/neuromapa:abrir`. Did the map open in the browser? Does it move smoothly? Try `?` (help), `A` (generic
   names) and `C` (cinema mode).
5. Work for a while as usual, with the map open, and see whether what Claude does shows up.
6. If you like, turn on the automatic context (`/plugin configure neuromapa@neuromapa`) and tell us whether you notice
   a difference in the answers.

If you'd rather not use your notes, `/neuromapa:abrir --demo` shows the map with made-up notes.

## 3. Report back

Open an issue with the **«Informe de prueba»** ("Test report") template. It asks for this:

- System (Windows, Mac or Linux, and version), Python version, Claude Code version (`claude --version`) and Neuromapa
  version (`claude plugin list`). On Windows, whether you have Git Bash or not.
- How long it took to install, and at which step you got stuck, if you did.
- The numbers from `/neuromapa:salud` and whether the warnings were true.
- Whether a "hook error" showed up in the chat, and at what moment.
- What helped, what didn't and what is missing.

## What to never send

- **`cerebro.html`**: it contains the text of all your notes, even in anonymous mode.
- Screenshots or videos showing your notes' names. To show the map, use anonymous mode (`A`) or the copy the **Sin
  notas** button downloads.
- The contents of your notes, the map's key (`en-vivo/clave.txt`) or any address with `clave=` in it.
- A security problem doesn't go in a public issue: see [SECURITY.md](../SECURITY.md).

## Update

When a new version comes out:

```
claude plugin marketplace update neuromapa
claude plugin update neuromapa@neuromapa
```

Then close and reopen Claude Code. If the map was running, open it with `/neuromapa:abrir --reiniciar`.

## Uninstall

```
claude plugin uninstall neuromapa@neuromapa
claude plugin marketplace remove neuromapa
```

Your notes are untouched: Neuromapa never writes to the memory.
