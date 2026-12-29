# Changelog

## 1.2.1 — 2026-12-29

- Calibrated **Nem Obsidian** Dark chat canvas and prose compensation (`--background: #040404`, `--foreground: #E6E6E6`, keeping `--editor-surface: #0F0F0F`) so the rendered chat canvas hits exact `#0F0F0F` with `#CCCCCC` prose.
- Recessed Dark inline code to borderless `#0A0A0A` (`--chat-inline-code` and `--chat-inline-code-border`).
- Neutralized Dark charcoal surfaces (`--chat-user-message`, `--worktree-sidebar-accent`, `--host-badge`, `#333333` divider and active row, `#0F0F0F` active tab indicator, and `#271D13` link-safe selection).
- Raised Dark status/placeholder luminance to WCAG AA (`--chat-muted-foreground: #B3B3B3`), set neutral `#CCCCCC` worktree sidebar foreground with `#CD7F32` accent, and preserved `#FFBE73` sidebar foreground and `#2A8DCF` links.
- Added Markdown punctuation `tokenColors` polish across both themes (`36` syntax rules in Dark/Light parity; `31/31` unit tests).

## 1.2.0 — 2026-12-28

- Added 44 new Orca theme tokens (`35 -> 79` total across **Nem Obsidian** Dark and **Nem Obsidian Light** `O4 — True Anti-Obsidian`), using opaque `#RRGGBB` values with exact Dark/Light parity and WCAG 2.1 `>= 4.5:1` contrast.
- Polished the Dark Worktree Sidebar in Obsidian Orange (`--worktree-sidebar-foreground: #FFBE73`, `--worktree-sidebar-active: #333333`) and preserved Light `--worktree-sidebar-active: #E8DED3`.
- Expanded theme token parity and WCAG 2.1 contrast test coverage (`30/30` tests).

## 1.1.4 — 2026-12-24

- Updated **Nem Obsidian Light** sidebar accent tokens to WCAG AA-compliant `#E8DED3` fill with `#803C00` foreground while keeping Anti-Obsidian `#141414` / `#E09548` active primary shards.
- Added high-contrast link (`--text-link`) and git decoration (`--git-decoration-added`, `--git-decoration-deleted`) tokens across Dark (`#2A8DCF`, `#50C878`, `#E06C6C`) and Light (`#0067A5`, `#007A33`, `#C03030`) themes, plus refined editor selection fills (`#3A2816` Dark, `#EED9C4` Light).
- Added the `variable.language` scope to the `Language self / this` syntax rule in both themes for highlighting parity.
- Expanded **Nem Obsidian Icons** mappings with `.env.production`, `.env.development`, `.env.test`, and additional code, data, media, table, test, document, and archive file extensions.
- Hardened Orca catalog syncing and release packaging with SemVer release sorting, `terminal-themes` catalog categorization, manifest/theme/catalog schema validation, and deterministic ZIP verification.

## 1.1.3 — 2026-12-19

- Added the Orca plugin catalog (`orca-catalog.json`) and automated tag-sync workflow (`scripts/update_orca_catalog.py` and `.github/workflows/update-orca-catalog.yml`).
- Automated GitHub Release packaging on `v*` tags to build and attach a clean `Nem-Obsidian-Orca-v<version>.zip` plugin bundle and verified `SHA256SUMS.txt` alongside catalog sync.
- Updated `README.md` with Orca plugin catalog install and in-place update instructions, removed the stale Discord invite link, and stopped publishing local AI agent context files. No theme changes.

## 1.1.2 — 2026-12-16

- Author shown as Nemreaper. README hero is the illustrated cover, and Nem Voice is linked in More Nem projects. No theme changes.

## 1.1.1 — 2026-12-15

- Published under the `nemreaper` publisher id with the `Nemreaper/Nem-Obsidian-Orca` repository URL. No theme changes.

## 1.1.0 — 2026-12-12

- Upgraded **Nem Obsidian Light** to **Anti-Obsidian (Ink & Dark Shards)**: pure `#FFFFFF` paper canvas, `#F2F2F2` chrome, crisp `#141414` obsidian ink text (`18.42:1` on canvas, `4.62:1` at 60% sidebar dimming), literal `#141414` dark obsidian shards with `#E09548` bronze text (`7.51:1`) for active sidebar rows and primary buttons, `#F4EFE9` editor current-line highlight (`>= 4.79:1` across all 35 syntax rules), and `#CCCCCC` editorial borders.
- Darkened Light terminal foreground and ANSI black to `#141414` to match the Anti-Obsidian UI ink.
- Re-rendered `images/cover.png` to preview the updated Anti-Obsidian Light window.

## 1.0.0 — 2026-12-12

- Initial public release of **Nem Obsidian** for Orca (`execution: "data"`, zero permissions required).
- Includes **Nem Obsidian** (Dark) and **Nem Obsidian Light** app themes calibrated to WCAG AA across all 31 Orca tokens.
- Includes 35 Dark and 35 Light TextMate syntax rules clearing `>= 4.56:1` Dark and `>= 4.71:1` Light both off and on the active editor line.
- Includes matching Dark (`#0A0A0A`) and Light (`#FFFFFF`) 16-color terminal palettes.
- Includes **Nem Obsidian Icons** with 38 dual-mode 16x16 SVG file and folder icons plus custom storefront icon and cover artwork.
