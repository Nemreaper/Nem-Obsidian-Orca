# Obsidian Orange for Orca

A faithful Orca theme bundle bringing **Obsidian Orange** — originally designed for Obsidian by Alex Frangiamore and ported to VS Code by David Kellogg — into Orca with complete Dark & Light UI themes, TextMate syntax highlighting, matching terminal palettes, and custom flat geometric file & folder icons.

## What's Included

- **App Themes (`contributes.themes`)**
  - **Obsidian Orange** (Dark): Matte obsidian canvas (`#0F0F0F`), elevated charcoal chrome (`#141414`), burnished bronze accents & navigation (`#CD7F32` / `#E09548`), crisp `#333333` dividers, emerald strings & inline code (`#50C878`), cerulean constants & links (`#0067A5`), and soft crimson errors (`#E06C6C`).
  - **Obsidian Orange Light**: Clean daylight white canvas (`#FFFFFF`), soft light-gray chrome (`#F0F0F0` / `#F7F7F7`), deep burnt-orange accents (`#A24D00` / `#C9651A`), forest emerald strings (`#007A33`), cerulean constants & links (`#0067A5`), and crimson errors (`#C03030`).
- **Terminal Themes (`contributes.terminalThemes`)**
  - **Obsidian Orange** (Dark, `#0A0A0A` well + bronze cursor + full 16-color ANSI palette)
  - **Obsidian Orange Light** (Light, `#FFFFFF` canvas + burnt-orange cursor + full 16-color ANSI palette)
- **File & Folder Icon Theme (`contributes.iconThemes`)**
  - **Obsidian Orange Icons**: Flat 2D geometric 16×16 SVG icons tuned to the bronze, emerald, cerulean, crimson, and neutral silver palette — covering Markdown, TypeScript/JavaScript, Python, Lua, WoW `.toc`, Rust, PowerShell/Shell, JSON/YAML/TOML, HTML/CSS, Git, images, tests, locks, and semantic folders.

## Palette Reference

| Role | Dark | Light |
| --- | --- | --- |
| Primary Canvas | `#0F0F0F` | `#FFFFFF` |
| Sidebar / Chrome | `#141414` | `#F0F0F0` |
| Elevated Popover / Well | `#1A1A1A` | `#FFFFFF` |
| Deep Terminal Well | `#0A0A0A` | `#FFFFFF` |
| Border / Active Sidebar Row | `#333333` | `#DDDDDD` / `#DFD8D0` |
| Current-Line / Accent Fill | `#262626` | `#EBE5DE` |
| Burnished Bronze Accent | `#CD7F32` | `#A24D00` |
| Warm Amber Highlight | `#E09548` | `#B2540D` |
| Sidebar Nav (60%-Opacity Compensated) | `#FFBE73` | `#280E00` |
| Emerald (Strings / Code / Added) | `#50C878` | `#007A33` |
| Cerulean (Links / Numbers / Info) | `#2A8DCF` | `#0067A5` |
| Crimson (Errors / Deleted) | `#E06C6C` | `#C03030` |
| Primary Text | `#CCCCCC` | `#333333` |
| Muted Text | `#9B9B9B` | `#666666` |

## Local Install & Development

```sh
orca plugin validate .
orca plugin install .
```

Zero permissions or approval prompts are required (`execution: "data"`). Pick **Obsidian Orange** in **Settings → Appearance** for App Theme, Terminal Theme, and Icon Theme.

## Credits

Based on the [Obsidian Orange](https://obsidian.md) theme by Alex Frangiamore and David Kellogg's custom VS Code Obsidian Orange port.
