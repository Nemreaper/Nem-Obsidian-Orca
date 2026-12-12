# Changelog

## 1.1.1 — 2026-12-12

- Restored exact VS Code Light keyword bronze (`#A24D00`, `5.01:1` on `#F2EDE7`) while shifting Light functions, types, attributes, selectors, and decorators to `#823900` (`7.12:1` on `#F2EDE7`) to preserve both source parity and clear role separation.
- Shortened the `orca-plugin.json` description so it renders cleanly without truncation on Orca's Plugins cards.
- Synced `README.md` palette references to the calibrated tokens and cleaned up formatting in `CHANGELOG.md`.

## 1.1.0 — 2026-12-12

- Calibrated Dark (`#1F1F1F`) and Light (`#F2EDE7`) `--accent` current-line highlights plus Light syntax contrast (`#006B54` escapes/regex, `#636363` comments) so all 35 Dark and 35 Light syntax rules clear `>= 4.56:1` WCAG AA both off and on the current line.
- Added `meta.function-call.generic` TextMate scope to Functions and methods.
- Expanded **Obsidian Orange Icons** to 38 dual-mode SVGs (`doc-rich.svg` for `.pdf`/`.docx`, `archive.svg` for `.zip`/`.tar`/`.gz`/`.7z`, folder mappings for `skills`, `.claude`, `.agents`, `artifacts`, `scratch`, `build`, `dist`, `out`), lifted folder bronze to `#C2772D` (`3.09:1` Light / `5.24:1` Dark), and simplified `folder-config*.svg` to an open hollow hex legible at 16px.
- Upgraded `images/cover.png` drop shadows to smooth RGBA Gaussian blur.

## 1.0.0 — 2026-12-11

- Initial release of **Obsidian Orange** for Orca (`execution: "data"`, zero permissions required).
- Added **Obsidian Orange** (Dark) and **Obsidian Orange Light** app themes, 35 TextMate syntax rules, matching Dark and Light 16-color terminal palettes, custom SVG icon theme, and storefront icon/cover art.
