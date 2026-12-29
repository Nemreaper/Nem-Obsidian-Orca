"""Unit tests for theme visual tokens (P0-1, P2-1, P2-2, F7) and icon mappings (P1-2)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_orca_catalog import (  # noqa: E402
    HEX6_RE,
    ICON_THEME_MAPPING_LIMIT,
    ICON_THEME_NAME_MAPS,
    PLUGIN_APP_THEME_TOKENS,
    disk_loader,
    is_plausible_svg,
    validate_app_theme,
    validate_icon_theme,
    validate_terminal_theme,
)


WCAG_21_SRGB_THRESHOLD = 0.04045


def _srgb_channel(byte_val: int) -> float:
    c = byte_val / 255.0
    return c / 12.92 if c <= WCAG_21_SRGB_THRESHOLD else ((c + 0.055) / 1.055) ** 2.4


def _relative_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r = _srgb_channel(int(h[0:2], 16))
    g = _srgb_channel(int(h[2:4], 16))
    b = _srgb_channel(int(h[4:6], 16))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_contrast(fg: str, bg: str) -> float:
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    lighter, darker = (l1, l2) if l1 >= l2 else (l2, l1)
    return (lighter + 0.05) / (darker + 0.05)


class ThemeTokensAndParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.dark = json.loads(
            (REPO_ROOT / "themes" / "nem-obsidian-dark.json").read_text(encoding="utf-8")
        )
        cls.light = json.loads(
            (REPO_ROOT / "themes" / "nem-obsidian-light.json").read_text(encoding="utf-8")
        )
        cls.term_dark = json.loads(
            (REPO_ROOT / "terminal" / "nem-obsidian-dark.json").read_text(encoding="utf-8")
        )
        cls.term_light = json.loads(
            (REPO_ROOT / "terminal" / "nem-obsidian-light.json").read_text(encoding="utf-8")
        )

    def test_theme_files_pass_schema_validation(self) -> None:
        self.assertEqual(validate_app_theme(self.dark, "themes/nem-obsidian-dark.json"), [])
        self.assertEqual(validate_app_theme(self.light, "themes/nem-obsidian-light.json"), [])
        self.assertEqual(
            validate_terminal_theme(self.term_dark, "terminal/nem-obsidian-dark.json"),
            [],
        )
        self.assertEqual(
            validate_terminal_theme(self.term_light, "terminal/nem-obsidian-light.json"),
            [],
        )

    def test_p0_1_light_sidebar_accent_and_anti_obsidian_shards(self) -> None:
        tokens = self.light["tokens"]
        self.assertEqual(tokens["--sidebar-accent"], "#E8DED3")
        self.assertEqual(tokens["--sidebar-accent-foreground"], "#803C00")

        # O4 Anti-Obsidian dark shards remain unchanged on --primary and --sidebar-primary.
        self.assertEqual(tokens["--primary"], "#141414")
        self.assertEqual(tokens["--primary-foreground"], "#E09548")
        self.assertEqual(tokens["--sidebar-primary"], "#141414")
        self.assertEqual(tokens["--sidebar-primary-foreground"], "#E09548")

        # Verify Designer-approved WCAG AA contrast ratios on #E8DED3.
        self.assertAlmostEqual(
            wcag_contrast(tokens["--foreground"], tokens["--sidebar-accent"]),
            13.88,
            places=2,
        )
        self.assertAlmostEqual(
            wcag_contrast(tokens["--muted-foreground"], tokens["--sidebar-accent"]),
            4.88,
            places=2,
        )
        self.assertAlmostEqual(
            wcag_contrast(tokens["--sidebar-accent-foreground"], tokens["--sidebar-accent"]),
            6.17,
            places=2,
        )

    def test_p2_1_links_and_git_decorations_dark_and_light(self) -> None:
        dark_tokens = self.dark["tokens"]
        self.assertEqual(dark_tokens["--text-link"], "#2A8DCF")
        self.assertEqual(dark_tokens["--git-decoration-added"], "#50C878")
        self.assertEqual(dark_tokens["--git-decoration-deleted"], "#E06C6C")

        # Contrast checks on dark canvas (#040404), editor surface (#0F0F0F), and sidebar (#141414).
        self.assertAlmostEqual(
            wcag_contrast("#2A8DCF", dark_tokens["--background"]), 5.67, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#50C878", dark_tokens["--background"]), 9.64, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#E06C6C", dark_tokens["--background"]), 6.38, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#2A8DCF", dark_tokens["--editor-surface"]), 5.30, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#50C878", dark_tokens["--editor-surface"]), 9.01, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#E06C6C", dark_tokens["--editor-surface"]), 5.96, places=2
        )
        self.assertGreaterEqual(wcag_contrast("#50C878", dark_tokens["--sidebar"]), 4.5)
        self.assertGreaterEqual(wcag_contrast("#E06C6C", dark_tokens["--sidebar"]), 4.5)

        light_tokens = self.light["tokens"]
        self.assertEqual(light_tokens["--text-link"], "#0067A5")
        self.assertEqual(light_tokens["--git-decoration-added"], "#007A33")
        self.assertEqual(light_tokens["--git-decoration-deleted"], "#C03030")

        # Contrast checks on light canvas (#FFFFFF) and sidebar (#F2F2F2).
        self.assertAlmostEqual(
            wcag_contrast("#0067A5", light_tokens["--background"]), 6.03, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#007A33", light_tokens["--background"]), 5.48, places=2
        )
        self.assertAlmostEqual(
            wcag_contrast("#C03030", light_tokens["--background"]), 5.67, places=2
        )
        self.assertGreaterEqual(wcag_contrast("#007A33", light_tokens["--sidebar"]), 4.5)
        self.assertGreaterEqual(wcag_contrast("#C03030", light_tokens["--sidebar"]), 4.5)

    def test_p2_2_editor_selection_tokens(self) -> None:
        self.assertEqual(self.dark["tokens"]["--editor-selection"], "#271D13")
        self.assertEqual(self.light["tokens"]["--editor-selection"], "#EED9C4")
        self.assertGreaterEqual(
            wcag_contrast(self.dark["tokens"]["--text-link"], self.dark["tokens"]["--editor-selection"]),
            4.5,
        )

    def test_f7_variable_language_parity(self) -> None:
        for label, theme in (("dark", self.dark), ("light", self.light)):
            matches = [
                rule
                for rule in theme["tokenColors"]
                if rule.get("name") == "Language self / this"
            ]
            self.assertEqual(len(matches), 1, f"{label}: missing 'Language self / this' rule")
            scopes = matches[0]["scope"]
            self.assertIn(
                "variable.language",
                scopes,
                f"{label}: 'variable.language' missing from 'Language self / this' scopes",
            )

    def test_wcag_21_srgb_threshold_alignment(self) -> None:
        self.assertEqual(WCAG_21_SRGB_THRESHOLD, 0.04045)
        self.assertAlmostEqual(_srgb_channel(10), (10 / 255.0) / 12.92, places=12)
        self.assertAlmostEqual(
            _srgb_channel(11), (((11 / 255.0) + 0.055) / 1.055) ** 2.4, places=12
        )

    def test_r5_dark_worktree_sidebar_obsidian_orange(self) -> None:
        tokens = self.dark["tokens"]
        self.assertEqual(tokens["--sidebar-foreground"], "#FFBE73")
        self.assertEqual(tokens["--worktree-sidebar-foreground"], "#CCCCCC")
        self.assertEqual(tokens["--worktree-sidebar-active"], "#333333")
        self.assertGreaterEqual(
            wcag_contrast(tokens["--worktree-sidebar-foreground"], tokens["--worktree-sidebar-active"]),
            4.5,
        )
        self.assertGreaterEqual(
            wcag_contrast(tokens["--worktree-sidebar-foreground"], tokens["--worktree-sidebar"]),
            4.5,
        )

    def test_item_958_dark_parity_tokens_and_wcag_guards(self) -> None:
        tokens = self.dark["tokens"]
        # Round 2 + Round 3 (O1-O8) dark parity tokens
        self.assertEqual(tokens["--foreground"], "#E6E6E6")
        self.assertEqual(tokens["--background"], "#040404")
        self.assertEqual(tokens["--editor-surface"], "#0F0F0F")
        self.assertEqual(tokens["--chat-bold-foreground"], "#CCCCCC")
        self.assertEqual(tokens["--chat-muted-foreground"], "#B3B3B3")
        self.assertEqual(tokens["--muted-foreground"], "#9B9B9B")
        self.assertEqual(tokens["--chat-inline-code"], "#0A0A0A")
        self.assertEqual(tokens["--chat-inline-code-border"], "#0A0A0A")
        self.assertEqual(tokens["--chat-user-message"], "#1A1A1A")
        self.assertEqual(tokens["--worktree-sidebar-foreground"], "#CCCCCC")
        self.assertEqual(tokens["--worktree-sidebar-accent"], "#1F1F1F")
        self.assertEqual(tokens["--worktree-sidebar-accent-foreground"], "#CD7F32")
        self.assertEqual(tokens["--worktree-sidebar-section-divider"], "#333333")
        self.assertEqual(tokens["--worktree-sidebar-active-border"], "#333333")
        self.assertEqual(tokens["--host-badge"], "#1F1F1F")
        self.assertEqual(tokens["--tab-active-indicator"], "#0F0F0F")
        self.assertEqual(tokens["--editor-selection"], "#271D13")
        # WCAG AA guards preserved
        self.assertEqual(tokens["--sidebar-foreground"], "#FFBE73")
        self.assertEqual(tokens["--text-link"], "#2A8DCF")

        # O9: Markdown punctuation tokenColors polish
        rules_by_name = {r["name"]: r for r in self.dark["tokenColors"]}
        self.assertEqual(rules_by_name["Markdown bold"]["scope"], ["markup.bold"])
        self.assertEqual(rules_by_name["Markdown italic"]["scope"], ["markup.italic"])
        self.assertEqual(
            rules_by_name["Markdown emphasis punctuation"]["scope"],
            ["punctuation.definition.bold", "punctuation.definition.italic"],
        )
        self.assertEqual(
            rules_by_name["Markdown emphasis punctuation"]["settings"]["foreground"],
            "#888888",
        )
        self.assertIn(
            "punctuation.definition.raw.markdown",
            rules_by_name["Markdown raw / inline code"]["scope"],
        )
        self.assertEqual(
            rules_by_name["Markdown raw / inline code"]["settings"]["foreground"],
            "#50C878",
        )
        for link_scope in (
            "punctuation.definition.link.title.begin.markdown",
            "punctuation.definition.link.title.end.markdown",
            "punctuation.definition.link.description.begin.markdown",
            "punctuation.definition.link.description.end.markdown",
        ):
            self.assertIn(link_scope, rules_by_name["Markdown links"]["scope"])
        self.assertEqual(
            rules_by_name["Markdown links"]["settings"]["foreground"],
            "#2A8DCF",
        )

    def test_r5_light_worktree_sidebar_active_guardrail(self) -> None:
        tokens = self.light["tokens"]
        self.assertEqual(tokens["--worktree-sidebar-active"], "#E8DED3")
        self.assertNotEqual(tokens["--worktree-sidebar-active"], "#141414")
        self.assertGreaterEqual(
            wcag_contrast(tokens["--worktree-sidebar-foreground"], tokens["--worktree-sidebar-active"]),
            4.5,
        )
        self.assertGreaterEqual(
            wcag_contrast(tokens["--worktree-sidebar-accent-foreground"], tokens["--worktree-sidebar-active"]),
            4.5,
        )

    def test_full_79_key_tokens_and_36_rule_token_colors_parity(self) -> None:
        dark_tokens = self.dark["tokens"]
        light_tokens = self.light["tokens"]
        self.assertEqual(len(dark_tokens), 79)
        self.assertEqual(len(light_tokens), 79)
        self.assertEqual(set(dark_tokens.keys()), set(light_tokens.keys()))
        self.assertEqual(set(dark_tokens.keys()), set(PLUGIN_APP_THEME_TOKENS))

        for label, tokens in (("dark", dark_tokens), ("light", light_tokens)):
            for key, val in tokens.items():
                self.assertRegex(
                    val,
                    HEX6_RE,
                    f"{label}: token {key} ({val!r}) must be opaque #RRGGBB",
                )

        dark_rules = self.dark["tokenColors"]
        light_rules = self.light["tokenColors"]
        self.assertEqual(len(dark_rules), 36)
        self.assertEqual(len(light_rules), 36)
        self.assertEqual(
            [(r.get("name"), r.get("scope")) for r in dark_rules],
            [(r.get("name"), r.get("scope")) for r in light_rules],
        )

    def test_wcag_21_contrast_all_ui_pairs_and_36_syntax_rules(self) -> None:
        ui_pairs = (
            ("--foreground", "--background"),
            ("--foreground", "--editor-surface"),
            ("--card-foreground", "--card"),
            ("--popover-foreground", "--popover"),
            ("--primary-foreground", "--primary"),
            ("--secondary-foreground", "--secondary"),
            ("--muted-foreground", "--muted"),
            ("--muted-foreground", "--background"),
            ("--accent-foreground", "--accent"),
            ("--sidebar-foreground", "--sidebar"),
            ("--sidebar-primary-foreground", "--sidebar-primary"),
            ("--sidebar-accent-foreground", "--sidebar-accent"),
            ("--foreground", "--sidebar-accent"),
            ("--muted-foreground", "--sidebar-accent"),
            ("--text-link", "--background"),
            ("--text-link", "--card"),
            ("--git-decoration-added", "--background"),
            ("--git-decoration-added", "--sidebar"),
            ("--git-decoration-deleted", "--background"),
            ("--git-decoration-deleted", "--sidebar"),
            ("--foreground", "--editor-selection"),
            ("--chart-1", "--background"),
            ("--chart-2", "--background"),
            ("--chart-3", "--background"),
            ("--chart-4", "--background"),
            ("--chart-5", "--background"),
            # R5: Chat tokens
            ("--foreground", "--chat-user-message"),
            ("--chat-bold-foreground", "--background"),
            ("--chat-bold-foreground", "--chat-user-message"),
            ("--chat-muted-foreground", "--background"),
            ("--chat-muted-foreground", "--chat-user-message"),
            ("--chat-inline-code-foreground", "--chat-inline-code"),
            ("--foreground", "--chat-code-block"),
            ("--chat-selection-foreground", "--chat-selection"),
            # R5: Worktree sidebar tokens
            ("--worktree-sidebar-foreground", "--worktree-sidebar"),
            ("--worktree-sidebar-accent-foreground", "--worktree-sidebar-accent"),
            ("--worktree-sidebar-foreground", "--worktree-sidebar-accent"),
            ("--worktree-sidebar-foreground", "--worktree-sidebar-active"),
            # R5: Diff tokens
            ("--diff-added", "--diff-added-background"),
            ("--diff-added", "--background"),
            ("--foreground", "--diff-added-background"),
            ("--foreground", "--diff-added-emphasis"),
            ("--foreground", "--diff-added-gutter"),
            ("--diff-removed", "--diff-removed-background"),
            ("--diff-removed", "--background"),
            ("--foreground", "--diff-removed-background"),
            ("--foreground", "--diff-removed-emphasis"),
            ("--foreground", "--diff-removed-gutter"),
            # R5: Tab bar tokens
            ("--tab-active-foreground", "--tab-active"),
            ("--tab-inactive-foreground", "--tab-inactive"),
            ("--tab-inactive-foreground", "--tab-bar"),
            # R5: Git decoration tokens
            ("--git-decoration-modified", "--background"),
            ("--git-decoration-modified", "--sidebar"),
            ("--git-decoration-modified", "--worktree-sidebar"),
            ("--git-decoration-renamed", "--background"),
            ("--git-decoration-renamed", "--sidebar"),
            ("--git-decoration-renamed", "--worktree-sidebar"),
            ("--git-decoration-untracked", "--background"),
            ("--git-decoration-untracked", "--sidebar"),
            ("--git-decoration-untracked", "--worktree-sidebar"),
            ("--git-decoration-copied", "--background"),
            ("--git-decoration-copied", "--sidebar"),
            ("--git-decoration-copied", "--worktree-sidebar"),
            ("--git-decoration-ignored", "--background"),
            ("--git-decoration-ignored", "--sidebar"),
            ("--git-decoration-ignored", "--worktree-sidebar"),
            # R5: Theme accent and host badge tokens
            ("--theme-accent-foreground", "--primary"),
            ("--host-badge-foreground", "--host-badge"),
        )
        for label, theme in (("dark", self.dark), ("light", self.light)):
            tokens = theme["tokens"]
            for fg_key, bg_key in ui_pairs:
                ratio = wcag_contrast(tokens[fg_key], tokens[bg_key])
                self.assertGreaterEqual(
                    ratio,
                    4.5,
                    f"{label} UI pair {fg_key} ({tokens[fg_key]}) on {bg_key} ({tokens[bg_key]}): {ratio:.2f} < 4.5",
                )

            editor_bg = tokens["--editor-surface"]
            for rule in theme["tokenColors"]:
                fg = rule["settings"]["foreground"]
                ratio = wcag_contrast(fg, editor_bg)
                self.assertGreaterEqual(
                    ratio,
                    4.5,
                    f"{label} syntax rule '{rule.get('name')}' ({fg}) on {editor_bg}: {ratio:.2f} < 4.5",
                )


class IconThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.theme_path = REPO_ROOT / "icons" / "theme.json"
        cls.icon_theme = json.loads(cls.theme_path.read_text(encoding="utf-8"))

    def test_icon_theme_passes_full_validation_and_all_svgs_exist(self) -> None:
        errors = validate_icon_theme(
            self.icon_theme,
            "icons/theme.json",
            loader=disk_loader(REPO_ROOT),
        )
        self.assertEqual(errors, [])

        referenced: set[str] = set(self.icon_theme["icons"].values())
        total_mappings = len(self.icon_theme["icons"])
        for map_key in ICON_THEME_NAME_MAPS:
            mapping = self.icon_theme[map_key]
            total_mappings += len(mapping)
            referenced.update(mapping.values())

        self.assertLessEqual(total_mappings, ICON_THEME_MAPPING_LIMIT)
        for rel_svg in sorted(referenced):
            svg_file = REPO_ROOT / rel_svg
            self.assertTrue(svg_file.is_file(), f"Missing icon on disk: {rel_svg}")
            self.assertTrue(
                is_plausible_svg(svg_file.read_bytes()),
                f"Invalid SVG content: {rel_svg}",
            )

    def test_p1_2_env_file_names_mapped(self) -> None:
        file_names = self.icon_theme["fileNames"]
        for name in (
            ".env",
            ".env.local",
            ".env.example",
            ".env.production",
            ".env.development",
            ".env.test",
        ):
            self.assertEqual(
                file_names.get(name),
                "icons/svg/env.svg",
                f"Expected {name} -> icons/svg/env.svg",
            )

    def test_p1_2_common_extensions_mapped(self) -> None:
        exts = self.icon_theme["fileExtensions"]
        expected = {
            "markdown": "icons/svg/markdown.svg",
            "cts": "icons/svg/code-ts.svg",
            "d.ts": "icons/svg/code-ts.svg",
            "pyi": "icons/svg/code-py.svg",
            "pyw": "icons/svg/code-py.svg",
            "xhtml": "icons/svg/code-html.svg",
            "sass": "icons/svg/code-css.svg",
            "less": "icons/svg/code-css.svg",
            "json5": "icons/svg/data-json.svg",
            "ndjson": "icons/svg/data-json.svg",
            "fish": "icons/svg/shell.svg",
            "avif": "icons/svg/image.svg",
            "bmp": "icons/svg/image.svg",
            "tiff": "icons/svg/image.svg",
            "flac": "icons/svg/audio.svg",
            "m4a": "icons/svg/audio.svg",
            "aac": "icons/svg/audio.svg",
            "opus": "icons/svg/audio.svg",
            "eot": "icons/svg/font.svg",
            "tsv": "icons/svg/table.svg",
            "ods": "icons/svg/table.svg",
            "parquet": "icons/svg/table.svg",
            "sqlite": "icons/svg/table.svg",
            "db": "icons/svg/table.svg",
            "test.jsx": "icons/svg/test.svg",
            "spec.jsx": "icons/svg/test.svg",
            "test.py": "icons/svg/test.svg",
            "spec.py": "icons/svg/test.svg",
            "odt": "icons/svg/doc-rich.svg",
            "epub": "icons/svg/doc-rich.svg",
            "bz2": "icons/svg/archive.svg",
            "xz": "icons/svg/archive.svg",
            "zst": "icons/svg/archive.svg",
            "tar.gz": "icons/svg/archive.svg",
            "whl": "icons/svg/archive.svg",
        }
        for ext, target in expected.items():
            self.assertEqual(exts.get(ext), target, f"Extension {ext!r} mismatch")


if __name__ == "__main__":
    unittest.main()
