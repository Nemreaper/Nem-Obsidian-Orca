# nem-obsidian-orca — Agent Entry Point

Orca theme plugin **Nem Obsidian** (`id: nem-obsidian`, `execution: data`, no code, no
permissions). It ships the Nem Obsidian dark and Anti-Obsidian light app themes, matching terminal
themes, and a file-icon theme. Remote: `https://github.com/Nemreaper/nem-obsidian-orca.git`,
branch `main`.

## Layout

| Path | Role |
|---|---|
| `orca-plugin.json` | Manifest: `themes`, `terminalThemes`, `iconThemes`, icon, cover |
| `themes/nem-obsidian-{dark,light}.json` | App and editor themes |
| `terminal/nem-obsidian-{dark,light}.json` | 16-color terminal themes |
| `icons/` | Icon theme (`icons/theme.json`) and its 16x16 dual-mode SVGs |
| `images/` | Plugin icon and cover art |
| `README.md` | Feature list and the palette reference table |
| `CHANGELOG.md` | Release history |

## Validate and install

Run from the repo root. There is no build step and no test suite.

```sh
orca plugin validate .       # manifest and contribution check, the way Orca loads it
orca plugin check .          # validate + static checks
orca plugin inspect .        # contributions, access, content hash
orca plugin install .        # install from folder
orca plugin release-entry .  # catalog release entry for the committed HEAD
```

After installing, pick **Nem Obsidian** in Settings -> Appearance for app, terminal, and icon theme.

## Repo rules

1. **Palette parity.** Colors are shared with `../nem-obsidian-vscode` and the Orange Obsidian theme
   backup in `Nem-Hub/Obsidian/themes/`. A palette change here needs the matching change there, and
   the README palette table must stay accurate.
2. **Keep it data-only.** Do not add code entry points or capabilities. `execution: "data"` is why
   install needs no approval.
3. Keep light-theme text and accent pairs at WCAG AA contrast or better.
4. For a release, bump `version` in `orca-plugin.json` and add a `CHANGELOG.md` entry together.

## Workspace routing

Part of David's AI workspace. The Nem-Hub is the master router:
`C:\Users\David\Documents\Nem-Projects\Nem-Hub\index.md` (workspace map) ·
`C:\Users\David\Documents\Nem-Projects\Nem-Hub\AGENTS.md` (skills and house rules).
