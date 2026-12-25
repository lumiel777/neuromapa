**English** | [Español](obsidian.md)

# Neuromapa and Obsidian

They don't compete: the difference is **who uses them**. Obsidian is a notebook for you to write and read your notes.
Neuromapa works with Claude's memory while Claude works: it shows which note each chat reads, warns when a note has gone
stale and, if you turn on the automatic context, hands Claude the right note on every request.

You can use them together on the same folder, because Claude Code's memory is already what Obsidian knows how to open:
Markdown files with a YAML header and `[[links]]` between notes.

## Opening Claude Code's memory in Obsidian

1. Find your project's memory folder: `~/.claude/projects/<project>/memory/` (on Windows,
   `C:\Users\<your user>\.claude\projects\<project>\memory\`). Inside are `MEMORY.md` and one note per topic.
2. In Obsidian, choose "Open folder as vault" and pick that folder. On Mac, folders that start with a dot don't show up
   in the picker: Cmd + Shift + dot reveals them.
3. Done. The `[[links]]` work because Claude Code gives each note the same name as its file, and `MEMORY.md` shows up as
   an index note, with its ordinary Markdown links.

From then on, on Neuromapa's map every note in that folder has an **Abrir en Obsidian** ("Open in Obsidian") button,
next to "Copiar" in its panel, to jump over and edit it by hand. The first time, the browser asks whether you want to
open Obsidian. It appears on the notes of any folder that is a vault (one that has `.obsidian`).

Changes Claude makes show up in Obsidian on their own: it refreshes when another program touches a file in the vault.

## What each one gives you

| | Obsidian | Neuromapa |
|---|---|---|
| Who it's for | You: writing, reading and browsing your notes | Claude, and so you can see what it does |
| What it shows | The notes, their links, the graph and what links to each note | The same as a brain, plus what each chat reads and edits live and which notes get used together |
| What it checks | — | The doctor: links to notes that no longer exist, memories the index doesn't list, incomplete headers and notes that no longer fit in one read; with your projects loaded, also `file:line` anchors that drifted and commits that don't exist |
| What it gives Claude | Nothing: Claude doesn't know it exists | The `sobre` search, the warnings and, if you turn it on, the automatic context |

## Things to watch

- **The `.obsidian` folder.** Obsidian keeps its settings in a `.obsidian` folder inside the vault, that is, inside the
  memory. It does no harm: Neuromapa only reads the loose `.md` files in the memory folder, its version history skips
  hidden folders, and a vault added as a source isn't read inside `.obsidian` either.
- **Don't move notes into subfolders.** With the default configuration, Neuromapa reads the memory folder without
  subfolders: a note you put in a folder disappears from the map and from the search.
- **When you rename a note,** Obsidian can fix the links in the other notes and in `MEMORY.md` on its own (the
  "Automatically update internal links" option). What it doesn't change is the header's `name:`, which has to match the
  file name: change it by hand. If you forget, the doctor flags it.
- **Header: better in source mode.** Claude Code's notes usually carry the type inside `metadata:`, and Obsidian's
  properties panel doesn't handle nested properties. To see and edit the header, use source mode ("Source mode"),
  which shows it as text.
- **A note created in Obsidian** needs the same as Claude's notes for Claude to find it: the header with `name`,
  `description` and the type, and a line in `MEMORY.md` saying when to open it. If something is missing, the doctor
  says so (`/neuromapa:salud`).
- **One at a time per note.** If you edit a note by hand while a chat is changing it, one of the two can overwrite the
  other. If that happens, `neuromapa --historial "text"` finds the lost line in the saved versions (it needs git).
- **What Obsidian uploads is no longer local.** Neuromapa sends your notes nowhere. If you turn on Obsidian Sync,
  Obsidian Publish or a community plugin on that vault, your memory leaves your computer that way.

## If you already have an Obsidian vault

It also works the other way around: your vault can come into the map as one more source in `config.json` (the `fuentes`
field, with its folder in `raices`; with `recursivo` set to `true` it also reads subfolders). Careful: writing
`fuentes` replaces the defaults, so you also have to list Claude Code's memory. For example:

```json
{
  "fuentes": [
    {"id": "memoria", "nombre": "Memoria", "color": "#E64980", "memoria": true, "foco": true,
     "raices": ["~/.claude/projects/<project>/memory"]},
    {"id": "boveda", "nombre": "My vault", "color": "#228BE6", "foco": true, "huerfanas": false,
     "raices": [{"ruta": "~/Documents/My vault", "recursivo": true}]}
  ]
}
```

`"foco": true` is what makes Claude receive notes from the vault in the hint on every request and in `--sobre`.
Without it, the vault shows on the map but is only searched if you ask (`--sobre "topic" --todo`). If the vault is big
and its notes crowd out the memory's, `"peso_busqueda"` below 1 (for example, 0.7) makes it weigh less.
[How it works](how-it-works.md) explains every field and [demo/config.json](../demo/config.json) is a fuller example.
Neuromapa never changes the vault's notes on its own.

### What it understands about a vault

- **`[[links]]` in the three forms Obsidian writes** (the "New link format" option): the name only (`[[Note]]`), the
  path from the vault root (`[[Folder/Note]]`) and the path relative to the note (`[[../Folder/Note]]`). Also with
  other text (`[[Note|alias]]`), to a heading (`[[Note#Heading]]`) or to a block (`[[Note#^id]]`), embedded
  (`![[Note]]`) and in header properties.
- **Markdown links** (`[text](Note.md)`, if you turned off "Use [[Wikilinks]]"), in the same three forms: the name
  alone, the path from the vault root (with or without a leading `/`) and the relative one; with or without `.md`, and
  with encoded spaces (`My%20note.md`).
- **If a link fits two notes,** the one at the vault root wins, as in Obsidian: `[[Plan]]` goes to the root's `Plan.md`
  even if there is another `Plan.md` in a folder. If neither is at the root, the one in the same folder as the linking
  note wins or, if the link carries a folder, the one at that path from the root. If it can't be decided, the map shows
  it in Health, under "Menciones ambiguas" ("Ambiguous mentions"), and not as a broken link. In that case Obsidian
  opens one of the two without telling you (tested with Obsidian 1.14: `[[Vivero/Plan]]`, with `Proyectos/Vivero/Plan`
  and `Archivo/Vivero/Plan`, opened the one in `Archivo`). Look at that list: a link like that may be taking you to the
  old note.
- **Attachments are not notes:** `![[photo.png]]`, a PDF or a `.canvas` don't count as broken links, even if the file
  doesn't exist (Neuromapa doesn't check attachments).
- **Anything in code is not a link,** as in Obsidian: a note that explains how to link, with examples in backticks or
  in a block, gets no warnings.
- **Nothing in a dot folder comes in,** as in Obsidian, which doesn't show them: not `.obsidian`, not the `.trash`
  (what you delete doesn't come back to the map as if it were alive), not the old versions Syncthing keeps in
  `.stversions`, even if you have your own `podar` list. It is counted from the vault root: a vault inside a dot
  folder, like Claude's memory under `~/.claude`, still comes in.
- **Templates don't come in.** The folder you chose in the options of Obsidian's templates plugin ("Settings →
  Templates → Template folder location"; Obsidian stores it in `.obsidian/templates.json`) and Templater's
  (`.obsidian/plugins/templater-obsidian/data.json`) count as excluded, even if they aren't in the list: their notes,
  with titles like `{{title}}`, don't enter the map or the search, and a link to them doesn't show as broken. If you
  change the folder, the map rebuilds itself. What is template syntax (`[[{{date}}]]`, `[[<% tp.date.now() %>]]`) also
  doesn't count as a link in any other note.
- **Conflict copies.** If Obsidian Sync, Dropbox or Syncthing leave a conflict copy next to a note
  (`Note (Conflicted copy …).md`, `Note.sync-conflict-….md`), the doctor flags it and says which one is the good one:
  merge whatever is useful into that one and delete the copy. Meanwhile, in the memory, a `[[link]]` goes to the good
  one, because the file name wins (as in Obsidian) even if the copy has the same `name:`.
- **What you excluded in Obsidian doesn't come in either.** Neuromapa reads the vault's list of excluded files
  ("Settings → Files and links → Excluded files"; Obsidian stores it in `.obsidian/app.json`): each folder or file in
  the list, counted from the vault root, and each expression between slashes (`/draft/`). Excalidraw drawings
  (`.excalidraw.md`) don't come in either: inside they are drawing data, not text. A link to something left out
  doesn't show as broken, because in Obsidian it still works. If you change the list, the map rebuilds itself.
- **Aliases and tags.** Neuromapa reads properties the way Obsidian stores them (a list, one value per line). The
  `aliases:` count as other names for the note: `--sobre` and the hint find it by them. A `[[alias]]` only counts
  inside the source of the note that links, and it never reopens a note you left out with `.neuromapaignore`: that link
  stays quiet. Tags come from `tags:` and from `#topic` in the text (outside code); they also help find the note, show
  in its panel and make a "Tags" filter in the map's column, like the Groups one. Outside a vault, and in Claude's
  memory even if you open it as a vault, a loose `#something` in the text doesn't count as a tag (there they are
  usually colors or anchors), but `tags:` in the header does.
- **Expiry dates.** If a note carries `vencimiento:` or `expires:` in its header (a YYYY-MM-DD date, with a time if
  you like: YYYY-MM-DDTHH:MM), the doctor warns when it has passed and also when the value isn't a valid date (for
  example `07/12/2026`). `review` and `revisar` don't count: they are usually the date of the last review or a status
  ("pending").

What it doesn't do yet: tags don't join notes on the map (they are a filter) and `.canvas` files aren't read. An alias
doesn't work as a link target: when you pick an alias, Obsidian writes `[[Note|alias]]`, and that form does work. If
you renamed the settings folder (the option to use another one instead of `.obsidian`), Neuromapa doesn't find the
excluded-files list and doesn't skip that folder: add it to `podar` in `config.json`. Writing `podar` replaces the
default list, so repeat it in full: `node_modules`, `.git`, `.next`, `dist`, `bin`, `obj`, `.claude`, `__pycache__`,
`.venv`, `venv`, `.obsidian` and `.trash`.

### The doctor's warnings with a big vault

The doctor is designed for Claude's memory. In a vault with journals, raw notes and archive, the warning "Ninguna nota
la nombra… Claude no la va a encontrar sola" ("No note names it… Claude won't find it on its own") fires for hundreds
of notes that are fine as they are. For that:

- **`"huerfanas": false` on the source** (as in the example): its notes don't get that warning, don't count in "N of M
  notes can't be reached" and don't appear among Health's orphans. They still serve as a path to reach other notes.
- **`"registro": true` on a journal or minutes source:** its broken links aren't flagged, because they name things that
  have since changed.
- **`"historico": true` on an archive source:** the doctor doesn't check their paths, links or anchors, because they
  are old on purpose.

If something in your vault doesn't read well, open an issue: these improvements came from issues
[#2](https://github.com/lumiel777/neuromapa/issues/2) and [#3](https://github.com/lumiel777/neuromapa/issues/3),
reported by iwoyeri with a vault of 1,068 notes.
