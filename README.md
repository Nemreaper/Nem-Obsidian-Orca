# Nem Obsidian for Orca

High-contrast dark and light app themes, terminal palettes, and 38 dual-mode SVG file icons for Orca.

[Download and install](#download-and-install) · [VS Code edition](https://github.com/Nemreaper/Nem-Obsidian-VSCode)

![Illustrated Nem Obsidian dark and light editor and terminal cover](images/cover.png)

*Illustration of the dark and light themes in Orca, built from the real theme colors.*

<details>
<summary>Color and syntax samples</summary>

![Dark and light color and syntax samples rendered from the public Nem Obsidian theme definitions](Docs/Images/Theme-Samples.png)

*The same syntax sample in both palettes, rendered directly from the public theme JSON. This is a color reference, not an Orca window capture.*

</details>

## Download and install

Requires Orca **1.4.246 or newer**. The bundle is data-only and requests no permissions.

### Via Orca plugin catalog (recommended)

Add this repository as an Orca plugin catalog (re-run with the `--approve <fingerprint>` command Orca prints), then install by plugin ID:

```sh
orca plugin catalog add Nemreaper/Nem-Obsidian-Orca
orca plugin install nemreaper.nem-obsidian
```

You can also install directly from **Settings -> Plugins -> Discover** or from the repository URL without adding the catalog:

```sh
orca plugin install https://github.com/Nemreaper/Nem-Obsidian-Orca
```

### Updating

Update in place whenever a new release ships:

```sh
orca plugin update nemreaper.nem-obsidian
```

Or update every installed Orca plugin at once:

```sh
orca plugin update --all
```

Updating in place preserves your active dark, light, and file-icon theme selections in Orca (unlike uninstalling and reinstalling).

## Usage

Open **Settings -> Appearance**, choose **Nem Obsidian** or **Nem Obsidian Light** for the app and terminal, then select **Nem Obsidian Icons** for file icons.

### What's included

- **App themes (`contributes.themes`):** **Nem Obsidian** (matte `#0F0F0F` canvas, `#141414` chrome, `#CD7F32` / `#E09548` bronze accents, `#50C878` emerald strings, `#2A8DCF` cerulean constants, `#E06C6C` crimson errors) and **Nem Obsidian Light** (pure `#FFFFFF` canvas, `#F2F2F2` chrome, `#141414` obsidian ink and active shards with `#E09548` bronze text, `#A24D00` / `#823900` burnt-orange keywords, `#007A33` emerald strings, `#0067A5` cerulean constants, `#C03030` crimson errors).
- **Terminal themes (`contributes.terminalThemes`):** **Nem Obsidian** (`#0A0A0A` well, bronze cursor, full 16-color ANSI palette) and **Nem Obsidian Light** (`#FFFFFF` canvas, `#141414` ink, burnt-orange cursor, AA-safe 16-color ANSI palette).
- **File and folder icons (`contributes.iconThemes`):** **Nem Obsidian Icons** with 38 flat 16x16 dual-mode SVG icons covering Markdown, TypeScript/JavaScript, Python, Lua, WoW `.toc`, Rust, PowerShell/Shell, JSON/YAML/TOML, HTML/CSS, PDF/DOCX, archives, audio/fonts, Git, images, tests, locks, and semantic folders.

<details>
<summary>Palette reference</summary>

| Role | Dark | Light (Anti-Obsidian) |
| --- | --- | --- |
| Primary Canvas | `#0F0F0F` | `#FFFFFF` |
| Sidebar / Chrome | `#141414` | `#F2F2F2` |
| Card Surface (`--card`) | `#141414` | `#F7F7F7` |
| Elevated Popover / Well | `#1A1A1A` | `#FFFFFF` |
| Deep Terminal Well | `#0A0A0A` | `#FFFFFF` |
| Border / Active Sidebar Row (`--sidebar-accent`) | `#333333` | `#CCCCCC` / `#E8DED3` |
| Active Shard (`--primary` / `--sidebar-primary`) | `#CD7F32` | `#141414` |
| Current-Line / Accent Fill | `#1F1F1F` | `#F4EFE9` |
| Active Shard / Accent Foreground | `#0F0F0F` / `#E09548` | `#E09548` / `#803C00` |
| Burnished Bronze Accent / Keywords | `#CD7F32` | `#A24D00` |
| Functions / Types / Secondary Bronze | `#E09548` | `#823900` |
| Sidebar Nav (60%-Opacity Compensated) | `#FFBE73` | `#141414` |
| Emerald (Strings / Code / Added) | `#50C878` | `#007A33` |
| String Escapes / Regex | `#6FDB95` | `#006B54` |
| Cerulean (Links / Numbers / Info) | `#2A8DCF` | `#0067A5` |
| Crimson (Errors / Deleted) | `#E06C6C` | `#C03030` |
| Primary Text | `#CCCCCC` | `#141414` |
| Muted Text | `#9B9B9B` | `#5E5E5E` |

</details>

## More Nem projects

**Editor Themes & Orca Plugins:**
- [Nem Obsidian for Orca](https://github.com/Nemreaper/Nem-Obsidian-Orca) · [Nem Obsidian for VS Code](https://github.com/Nemreaper/Nem-Obsidian-VSCode) · [Nem Voice for Orca](https://github.com/Nemreaper/Nem-Orca-Voice-Plugin)

**WoW Addons & Tools**:
- [Nem: DPS Alerts](https://github.com/Nemreaper/NemDpsAlerts) · [Nem: Tank Alerts](https://github.com/Nemreaper/NemTankAlerts) · [Nem: Healer Alerts](https://github.com/Nemreaper/NemHealerAlerts) · [Nem: Pet Alerts](https://github.com/Nemreaper/NemPetAlerts) · [Nem: UI Swap](https://github.com/Nemreaper/NemUISwap)
- [Nem WoW Keybinds](https://github.com/Nemreaper/Nem-WoW-Keybinds) · [Nem Sim Coach](https://github.com/Nemreaper/Nem-Sim-Coach) · [Nem PvP Coach](https://github.com/Nemreaper/Nem-PvP-Coach) · [Nem: Blitz Caller](https://github.com/Nemreaper/Nem-Blitz-Caller)

## Credits

Palette inspired by the [Orange](https://obsidian.md) Obsidian theme by Alex Frangiamore, expanded and calibrated by Nemreaper for Orca and VS Code.
