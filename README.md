# Nem Obsidian for Orca

A high-contrast Dark and Anti-Obsidian Light theme bundle for Orca built by David Kellogg — pairing matte obsidian dark surfaces and crisp ink-on-white daylight surfaces with dark obsidian shards, burnished bronze accents, emerald strings, cerulean constants, matching 16-color terminals, and 38 dual-mode flat geometric file and folder icons.

## What's Included

- **App Themes (`contributes.themes`)**
  - **Nem Obsidian** (Dark): Matte obsidian canvas (`#0F0F0F`), elevated charcoal chrome (`#141414`), burnished bronze accents and navigation (`#CD7F32` / `#E09548`), crisp `#333333` dividers, emerald strings and inline code (`#50C878`), AA-lifted cerulean constants and links (`#2A8DCF`), and soft crimson errors (`#E06C6C`).
  - **Nem Obsidian Light** (Anti-Obsidian): Pure `#FFFFFF` paper canvas, `#F2F2F2` chrome, crisp `#141414` obsidian ink text, dark `#141414` obsidian shards with `#E09548` bronze text on active rows and primary buttons, deep burnt-orange keywords (`#A24D00` / `#823900`), forest emerald strings (`#007A33`), cerulean constants (`#0067A5`), and crimson errors (`#C03030`).
- **Terminal Themes (`contributes.terminalThemes`)**
  - **Nem Obsidian** (Dark, `#0A0A0A` well + bronze cursor + full 16-color ANSI palette)
  - **Nem Obsidian Light** (Light, `#FFFFFF` canvas + `#141414` obsidian ink + burnt-orange cursor + full 16-color ANSI palette with AA-safe white/brightWhite)
- **File and Folder Icon Theme (`contributes.iconThemes`)**
  - **Nem Obsidian Icons**: 38 flat 2D geometric 16x16 dual-mode SVG icons tuned to the bronze, emerald, cerulean, crimson, and neutral silver palette — covering Markdown, TypeScript/JavaScript, Python, Lua, WoW `.toc`, Rust, PowerShell/Shell, JSON/YAML/TOML, HTML/CSS, PDF/DOCX, archives, audio/fonts, Git, images, tests, locks, and semantic folders.

## Palette Reference

| Role | Dark | Light (Anti-Obsidian) |
| --- | --- | --- |
| Primary Canvas | `#0F0F0F` | `#FFFFFF` |
| Sidebar / Chrome | `#141414` | `#F2F2F2` |
| Elevated Popover / Well | `#1A1A1A` | `#FFFFFF` |
| Deep Terminal Well | `#0A0A0A` | `#FFFFFF` |
| Border / Active Sidebar Row | `#333333` | `#CCCCCC` / `#141414` |
| Current-Line / Accent Fill | `#1F1F1F` | `#F4EFE9` |
| Active Shard / Accent Foreground | `#E09548` | `#E09548` / `#803C00` |
| Burnished Bronze Accent / Keywords | `#CD7F32` | `#A24D00` |
| Functions / Types / Secondary Bronze | `#E09548` | `#823900` |
| Sidebar Nav (60%-Opacity Compensated) | `#FFBE73` | `#141414` |
| Emerald (Strings / Code / Added) | `#50C878` | `#007A33` |
| String Escapes / Regex | `#6FDB95` | `#006B54` |
| Cerulean (Links / Numbers / Info) | `#2A8DCF` | `#0067A5` |
| Crimson (Errors / Deleted) | `#E06C6C` | `#C03030` |
| Primary Text | `#CCCCCC` | `#141414` |
| Muted Text | `#9B9B9B` | `#5E5E5E` |

## Install

Install from Orca **Settings -> Plugins -> Discover**, or directly from GitHub:

```sh
orca plugin install https://github.com/davidkellogg032290-collab/nem-obsidian-orca
```

Zero permissions or approval prompts are required (`execution: "data"`). Pick **Nem Obsidian** in **Settings -> Appearance** for App Theme, Terminal Theme, and Icon Theme.

## Credits

Palette inspired by the [Orange](https://obsidian.md) Obsidian theme by Alex Frangiamore, expanded and calibrated by David Kellogg for Orca and VS Code.
