**English** | [Español](CONTRIBUTING.es.md)

# How to contribute

Thanks for wanting to help. Neuromapa is small on purpose: standard Python and one HTML page. These are the house
rules and the reason for each one. (Contributions in Spanish are welcome too.)

## Before changing anything

- For anything bigger than a small fix, open an issue first and say what you want to do.
- Read [docs/how-it-works.md](docs/how-it-works.md): the pieces, the hooks, the live log and the configuration.

## Testing

```
python3 herramientas/prueba_humo.py
```

(On Windows, `py -3 herramientas/prueba_humo.py`.) It builds made-up notes in a temporary folder and checks everything
(the hooks, the doctor, the search, the server, the demo, the launchers with Git Bash and with PowerShell) without
touching your notes. Everything has to pass before you send a change. The same tests run on GitHub with Windows, Linux
and Mac, on Python 3.10 and 3.13.

To see the map with made-up notes: `sh bin/neuromapa abrir --demo`, or `bin\neuromapa.cmd abrir --demo` on Windows
(see [demo/LEEME.md](demo/LEEME.md), in Spanish).

## The rules and why

- **Only the standard library of Python 3.10 or newer.** Nothing to install: it is a tool that runs on every Claude
  Code step and has to work on any PC. d3 and marked live in `vendor/`, unchanged.
- **New identifiers are in English** (classes, functions, methods, variables, constants, parameters), since 2026-11-23.
  Old code with Spanish names stays as it is: it is not renamed. Commit messages, documentation and the interface
  texts stay in the product's language (Spanish for now).
- **Almost no comments in the code.** The code has to say what it does through good names; the reason for each
  change goes in the commit message, which is where history gets looked up. A comment is worth it when something would
  be impossible to understand without it (for example, an operating-system trick).
- **LF line endings**, except for `.cmd` and `.bat`, which are CRLF and ASCII only: with LF or with accents, `cmd`
  reads them wrong in a UTF-8 console. `.editorconfig` and `.gitattributes` already say so.
- **Hooks never store text.** The live log keeps paths, tool types and counts; never messages, commands, searches or
  full web addresses. Any new field has to pass that bar, and the smoke test checks it with a secret text.
- **Hooks don't break Claude Code.** On any error they exit with 0 and print nothing but their JSON. To see those
  errors while you test, `NEUROMAPA_DEPURAR=1` shows them on the error output.

## Commits and pull requests

- One commit per change. The message says what was wrong, why the change fixes it, and how you tested it.
- If the change fixes a bug, add a test that fails without the fix. The tests are in `herramientas/humo/`, one part
  per topic (`ordenar_notas.py`, `busqueda.py`…, with the shared code in `base.py`); `herramientas/prueba_humo.py` is
  the entry point that runs them in order. A new test goes in the `revisar_…` function of its topic, or in a new one
  added to the list in `main`.

## Making a release

- Bump `version` in `.claude-plugin/plugin.json`, the only place it lives (`neuromapa --version` reads it from there),
  and note the changes in `CHANGELOG.md` under that number. Claude Code uses that number to know whether there is
  anything new: if it doesn't go up, `claude plugin update` may say you are already up to date and bring nothing.
- `claude plugin tag` creates the `neuromapa--v<version>` tag and first checks that the manifest and the marketplace
  agree.
- For a security problem, don't open an issue: see [SECURITY.md](SECURITY.md).
