"""Unit tests for P1-1, P2-3, P2-4, and P2-5 catalog, validation, and packaging."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import package_orca_plugin  # noqa: E402
import update_orca_catalog  # noqa: E402
import validate_orca_catalog  # noqa: E402

SAMPLE_COMMIT_A = "a" * 40
SAMPLE_COMMIT_B = "b" * 40
SAMPLE_COMMIT_C = "c" * 40
SAMPLE_HASH = "0" * 64


def _make_release(
    version: str,
    commit: str = SAMPLE_COMMIT_A,
    *,
    content_hash: str = SAMPLE_HASH,
    contributes: list[dict[str, str]] | None = None,
) -> dict[str, object]:
    return {
        "version": version,
        "commit": commit,
        "contentHash": content_hash,
        "execution": "data",
        "minimumOrca": "1.4.246",
        "name": "Nem Obsidian",
        "contributes": contributes
        if contributes is not None
        else [
            {"kind": "themes", "name": "Nem Obsidian"},
            {"kind": "terminalThemes", "name": "Nem Obsidian"},
            {"kind": "iconThemes", "name": "Nem Obsidian Icons"},
        ],
    }


def _make_catalog(
    releases: list[dict[str, object]],
    *,
    description: str = "Catalog description",
    categories: list[str] | None = None,
) -> dict[str, object]:
    return {
        "$schema": update_orca_catalog.SCHEMA_URL,
        "catalogVersion": 2,
        "name": "Nemreaper Orca Plugins",
        "owner": "Nemreaper",
        "plugins": [
            {
                "id": "nemreaper.nem-obsidian",
                "source": {
                    "kind": "git",
                    "url": "https://github.com/Nemreaper/Nem-Obsidian-Orca.git",
                    "ref": "main",
                },
                "description": description,
                "categories": categories
                if categories is not None
                else ["themes", "terminal-themes", "icons"],
                "releases": releases,
            }
        ],
    }


def _make_manifest(
    version: str = "1.2.0",
    *,
    description: str = "Release description",
    contributes: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "manifestVersion": 2,
        "id": "nem-obsidian",
        "publisher": "nemreaper",
        "name": "Nem Obsidian",
        "version": version,
        "execution": "data",
        "description": description,
        "engines": {"orca": ">=1.4.246"},
        "contributes": contributes
        if contributes is not None
        else {
            "themes": [
                {
                    "id": "nem-obsidian-dark",
                    "title": "Nem Obsidian",
                    "path": "themes/nem-obsidian-dark.json",
                }
            ],
            "terminalThemes": [
                {
                    "id": "nem-obsidian-dark",
                    "title": "Nem Obsidian",
                    "path": "terminal/nem-obsidian-dark.json",
                }
            ],
            "iconThemes": [
                {
                    "id": "nem-obsidian-icons",
                    "title": "Nem Obsidian Icons",
                    "path": "icons/theme.json",
                }
            ],
        },
        "capabilities": [],
    }


class SemVerAndCatalogOrderingTests(unittest.TestCase):
    """P1-1: SemVer descending sort before MAX_RELEASES cut & newest description."""

    def test_semver_precedence_spec_order(self) -> None:
        ordered = [
            "1.0.0-alpha",
            "1.0.0-alpha.1",
            "1.0.0-alpha.beta",
            "1.0.0-beta",
            "1.0.0-beta.2",
            "1.0.0-beta.11",
            "1.0.0-rc.1",
            "1.0.0",
            "1.0.1",
            "1.1.0-rc.1",
            "1.1.0",
            "2.0.0-alpha.1",
            "2.0.0",
        ]
        parsed = [validate_orca_catalog.parse_semver(v) for v in ordered]
        for left, right in zip(parsed, parsed[1:], strict=False):
            self.assertLess(left, right)
        self.assertEqual(
            validate_orca_catalog.parse_semver("1.0.0+build.1"),
            validate_orca_catalog.parse_semver("1.0.0+build.2"),
        )

    def test_out_of_order_and_prerelease_sorting(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cat_path = Path(tmp) / "orca-catalog.json"
            existing_releases = [
                _make_release("1.0.0", commit="1" * 40),
                _make_release("2.0.0-rc.1", commit="2" * 40),
                _make_release("1.10.0", commit="3" * 40),
                _make_release("1.2.0", commit="4" * 40),
            ]
            cat_path.write_text(
                json.dumps(_make_catalog(existing_releases, description="Old desc")),
                encoding="utf-8",
            )

            new_manifest = _make_manifest("2.0.0", description="Stable 2.0.0 description")
            new_entry = _make_release("2.0.0", commit=SAMPLE_COMMIT_B)

            with (
                mock.patch.object(update_orca_catalog, "resolve_commit", return_value=SAMPLE_COMMIT_B),
                mock.patch.object(
                    update_orca_catalog,
                    "build_release_entry",
                    return_value=(new_manifest, new_entry),
                ),
            ):
                result = update_orca_catalog.update_catalog("v2.0.0", cat_path)

            versions = [r["version"] for r in result["plugins"][0]["releases"]]
            self.assertEqual(versions, ["2.0.0", "2.0.0-rc.1", "1.10.0", "1.2.0", "1.0.0"])
            self.assertEqual(result["plugins"][0]["description"], "Stable 2.0.0 description")

    def test_max_releases_truncation_keeps_highest_semver(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cat_path = Path(tmp) / "orca-catalog.json"
            # Intentionally store 32 existing releases in ASCENDING (wrong) order: 1.0.1 .. 1.0.32.
            existing_releases = [
                _make_release(f"1.0.{i}", commit=f"{i:040x}")
                for i in range(1, update_orca_catalog.MAX_RELEASES + 1)
            ]
            cat_path.write_text(
                json.dumps(_make_catalog(existing_releases, description="Top 1.0.32 desc")),
                encoding="utf-8",
            )

            # Sync an older patch 1.0.0; sorting BEFORE MAX_RELEASES cut must drop 1.0.0
            # and keep 1.0.32 down to 1.0.1.
            old_manifest = _make_manifest("1.0.0", description="Ancient 1.0.0 desc")
            old_entry = _make_release("1.0.0", commit=SAMPLE_COMMIT_C)
            newest_manifest = _make_manifest("1.0.32", description="Newest 1.0.32 desc")

            with (
                mock.patch.object(update_orca_catalog, "resolve_commit", return_value=SAMPLE_COMMIT_C),
                mock.patch.object(
                    update_orca_catalog,
                    "build_release_entry",
                    return_value=(old_manifest, old_entry),
                ),
                mock.patch.object(
                    update_orca_catalog,
                    "read_manifest_at_commit",
                    return_value=newest_manifest,
                ),
            ):
                result = update_orca_catalog.update_catalog("v1.0.0", cat_path)

            versions = [r["version"] for r in result["plugins"][0]["releases"]]
            self.assertEqual(len(versions), update_orca_catalog.MAX_RELEASES)
            self.assertEqual(versions[0], "1.0.32")
            self.assertEqual(versions[-1], "1.0.1")
            self.assertNotIn("1.0.0", versions)
            self.assertEqual(result["plugins"][0]["description"], "Newest 1.0.32 desc")

    def test_description_sourced_from_newest_release_when_backfilling_older_version(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cat_path = Path(tmp) / "orca-catalog.json"
            existing_releases = [_make_release("2.1.0", commit=SAMPLE_COMMIT_A)]
            cat_path.write_text(
                json.dumps(_make_catalog(existing_releases, description="Stale catalog desc")),
                encoding="utf-8",
            )

            backfill_manifest = _make_manifest("1.5.0", description="Old 1.5.0 description")
            backfill_entry = _make_release("1.5.0", commit=SAMPLE_COMMIT_B)
            newest_manifest = _make_manifest("2.1.0", description="Authoritative 2.1.0 description")

            with (
                mock.patch.object(update_orca_catalog, "resolve_commit", return_value=SAMPLE_COMMIT_B),
                mock.patch.object(
                    update_orca_catalog,
                    "build_release_entry",
                    return_value=(backfill_manifest, backfill_entry),
                ),
                mock.patch.object(
                    update_orca_catalog,
                    "read_manifest_at_commit",
                    return_value=newest_manifest,
                ),
            ):
                result = update_orca_catalog.update_catalog("v1.5.0", cat_path)

            self.assertEqual(
                [r["version"] for r in result["plugins"][0]["releases"]],
                ["2.1.0", "1.5.0"],
            )
            self.assertEqual(
                result["plugins"][0]["description"],
                "Authoritative 2.1.0 description",
            )


class TagImmutabilityGuardTests(unittest.TestCase):
    """P2-4: Same-commit succeeds, different-commit fails by default, override permits."""

    def _run_update(
        self,
        existing_commit: str,
        new_commit: str,
        *,
        allow_retag: bool = False,
    ) -> dict[str, object]:
        with tempfile.TemporaryDirectory() as tmp:
            cat_path = Path(tmp) / "orca-catalog.json"
            cat_path.write_text(
                json.dumps(
                    _make_catalog([_make_release("1.1.3", commit=existing_commit)])
                ),
                encoding="utf-8",
            )
            manifest = _make_manifest("1.1.3", description="Updated description")
            entry = _make_release("1.1.3", commit=new_commit)
            with (
                mock.patch.object(update_orca_catalog, "resolve_commit", return_value=new_commit),
                mock.patch.object(
                    update_orca_catalog,
                    "build_release_entry",
                    return_value=(manifest, entry),
                ),
            ):
                return update_orca_catalog.update_catalog(
                    "v1.1.3",
                    cat_path,
                    allow_retag=allow_retag,
                )

    def test_same_commit_rerun_succeeds(self) -> None:
        result = self._run_update(SAMPLE_COMMIT_A, SAMPLE_COMMIT_A, allow_retag=False)
        releases = result["plugins"][0]["releases"]
        self.assertEqual(len(releases), 1)
        self.assertEqual(releases[0]["commit"], SAMPLE_COMMIT_A)

    def test_different_commit_retag_fails_by_default(self) -> None:
        with self.assertRaises(update_orca_catalog.TagImmutabilityError) as ctx:
            self._run_update(SAMPLE_COMMIT_A, SAMPLE_COMMIT_B, allow_retag=False)
        self.assertIn("1.1.3", str(ctx.exception))
        self.assertIn("--allow-retag", str(ctx.exception))

    def test_different_commit_retag_succeeds_with_override_flag(self) -> None:
        result = self._run_update(SAMPLE_COMMIT_A, SAMPLE_COMMIT_B, allow_retag=True)
        releases = result["plugins"][0]["releases"]
        self.assertEqual(len(releases), 1)
        self.assertEqual(releases[0]["commit"], SAMPLE_COMMIT_B)

    def test_env_flag_helper(self) -> None:
        with mock.patch.dict(os.environ, {"ALLOW_RETAG": "true"}, clear=False):
            self.assertTrue(update_orca_catalog._env_flag("ALLOW_RETAG"))
        with mock.patch.dict(os.environ, {"ALLOW_RETAG": "false"}, clear=False):
            self.assertFalse(update_orca_catalog._env_flag("ALLOW_RETAG"))


class SchemaValidationTests(unittest.TestCase):
    """P2-3: Deterministic validation fails loudly on malformed catalog/manifest data."""

    def test_live_repo_manifest_and_catalog_pass(self) -> None:
        manifest = json.loads((REPO_ROOT / "orca-plugin.json").read_text(encoding="utf-8"))
        catalog = json.loads((REPO_ROOT / "orca-catalog.json").read_text(encoding="utf-8"))
        loader = validate_orca_catalog.disk_loader(REPO_ROOT)

        self.assertEqual(validate_orca_catalog.validate_manifest(manifest, loader=loader), [])
        self.assertEqual(
            validate_orca_catalog.validate_catalog(
                catalog,
                loader=loader,
                verify_image_digests=True,
            ),
            [],
        )

    def test_malformed_catalog_fails_loudly(self) -> None:
        base = _make_catalog(
            [_make_release("1.2.0", commit=SAMPLE_COMMIT_A), _make_release("1.1.0", commit=SAMPLE_COMMIT_B)]
        )
        self.assertEqual(
            validate_orca_catalog.validate_catalog(base, verify_image_digests=False),
            [],
        )

        # 1. Wrong catalogVersion
        bad_ver = copy.deepcopy(base)
        bad_ver["catalogVersion"] = 1
        self.assertTrue(validate_orca_catalog.validate_catalog(bad_ver, verify_image_digests=False))

        # 2. Invalid SemVer
        bad_semver = copy.deepcopy(base)
        bad_semver["plugins"][0]["releases"][0]["version"] = "v1.2"
        self.assertTrue(validate_orca_catalog.validate_catalog(bad_semver, verify_image_digests=False))

        # 3. Unsorted releases (ascending)
        unsorted = copy.deepcopy(base)
        unsorted["plugins"][0]["releases"].reverse()
        errs = validate_orca_catalog.validate_catalog(unsorted, verify_image_digests=False)
        self.assertTrue(any("not sorted by SemVer descending" in e for e in errs))

        # 4. Invalid source URL
        bad_url = copy.deepcopy(base)
        bad_url["plugins"][0]["source"]["url"] = "http://insecure.example.com/repo.git"
        self.assertTrue(validate_orca_catalog.validate_catalog(bad_url, verify_image_digests=False))

        # 5. Legacy invalid contribution kind
        bad_contrib = copy.deepcopy(base)
        bad_contrib["plugins"][0]["releases"][0]["contributes"].append(
            {"kind": "grammars", "name": "Legacy Grammar"}
        )
        self.assertTrue(validate_orca_catalog.validate_catalog(bad_contrib, verify_image_digests=False))

        # 6. Image SHA-256 digest mismatch
        bad_digest = copy.deepcopy(base)
        bad_digest["plugins"][0]["releases"][0]["images"] = {
            "icon": {
                "path": "images/icon.png",
                "alt": "Nem Obsidian",
                "sha256": "f" * 64,
                "width": 512,
                "height": 512,
            }
        }
        errs = validate_orca_catalog.validate_catalog(
            bad_digest,
            loader=validate_orca_catalog.disk_loader(REPO_ROOT),
            verify_image_digests=True,
        )
        self.assertTrue(any("sha256 mismatch" in e for e in errs))

    def test_malformed_manifest_fails_loudly(self) -> None:
        manifest = json.loads((REPO_ROOT / "orca-plugin.json").read_text(encoding="utf-8"))
        loader = validate_orca_catalog.disk_loader(REPO_ROOT)

        # Missing required version / invalid semver
        bad = copy.deepcopy(manifest)
        bad["version"] = "1.1"
        self.assertTrue(validate_orca_catalog.validate_manifest(bad, loader=loader))

        # Legacy contribution point rejected
        bad_legacy = copy.deepcopy(manifest)
        bad_legacy["contributes"]["translations"] = []
        errs = validate_orca_catalog.validate_manifest(bad_legacy, loader=loader)
        self.assertTrue(any("translations" in e for e in errs))

        # Missing icon reference inside icon theme fails loudly
        bad_icon_theme = {
            "schemaVersion": 1,
            "icons": {"file": "icons/svg/does-not-exist.svg"},
            "fileNames": {},
            "fileExtensions": {},
            "folderNames": {},
            "folderNamesExpanded": {},
        }
        errs = validate_orca_catalog.validate_icon_theme(
            bad_icon_theme,
            "icons/theme.json",
            loader=loader,
        )
        self.assertTrue(any("missing referenced icon file" in e for e in errs))

        # Unknown app theme token fails loudly
        bad_theme = {
            "schemaVersion": 1,
            "base": "dark",
            "tokens": {"--background": "#0F0F0F", "--foreground": "#CCCCCC", "--fake-token": "#123456"},
        }
        errs = validate_orca_catalog.validate_app_theme(bad_theme, "themes/bad.json")
        self.assertTrue(any("--fake-token" in e for e in errs))

    def test_workflow_validates_catalog_before_push_and_wires_retag(self) -> None:
        wf_text = (
            REPO_ROOT / ".github" / "workflows" / "update-orca-catalog.yml"
        ).read_text(encoding="utf-8")
        val_pos = wf_text.find("Validate updated catalog and manifest schema")
        push_pos = wf_text.find("Commit and push catalog update")
        self.assertNotEqual(val_pos, -1)
        self.assertNotEqual(push_pos, -1)
        self.assertLess(val_pos, push_pos)
        self.assertIn("allow_retag:", wf_text)
        self.assertIn("ALLOW_RETAG:", wf_text)


class P25TerminalThemesSyntaxesLanguagePacksTests(unittest.TestCase):
    """P2-5: terminal-themes, syntaxes, and languagePacks catalog/schema/packaging."""

    def test_catalog_categories_include_terminal_themes_and_dynamic_types(self) -> None:
        live_catalog = json.loads((REPO_ROOT / "orca-catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(
            live_catalog["plugins"][0]["categories"],
            ["themes", "terminal-themes", "icons"],
        )

        manifest = _make_manifest(
            contributes={
                "themes": [{"id": "dark", "title": "Dark", "path": "themes/dark.json"}],
                "terminalThemes": [{"id": "dark", "title": "Dark", "path": "terminal/dark.json"}],
                "iconThemes": [{"id": "icons", "title": "Icons", "path": "icons/theme.json"}],
                "syntaxes": [
                    {
                        "id": "wow-lua",
                        "title": "WoW Lua",
                        "scopeName": "source.wow-lua",
                        "path": "syntaxes/wow-lua.tmLanguage.json",
                        "configuration": "syntaxes/language-configuration.json",
                        "extensions": [".lua", ".toc"],
                        "filenames": ["Bindings.xml"],
                    }
                ],
                "languagePacks": [
                    {
                        "locale": "es-ES",
                        "displayName": "Espanol",
                        "path": "locales/es-ES.json",
                    }
                ],
            }
        )
        self.assertEqual(
            update_orca_catalog.build_categories(manifest),
            ["themes", "terminal-themes", "icons", "syntaxes", "language-packs"],
        )

        contribs = update_orca_catalog.build_contributes(manifest)
        self.assertIn({"kind": "terminalThemes", "name": "Dark"}, contribs)
        self.assertIn(
            {"kind": "syntaxes", "name": "WoW Lua", "detail": ".lua, .toc, Bindings.xml"},
            contribs,
        )
        self.assertIn({"kind": "languagePacks", "name": "es-ES"}, contribs)
        self.assertFalse(
            any(c["kind"] in {"grammars", "translations", "editors"} for c in contribs)
        )

        file_types, editor_file_types = update_orca_catalog.build_file_types(manifest)
        self.assertEqual(file_types, ["lua", "toc"])
        self.assertEqual(editor_file_types, [])

    def test_manifest_validation_and_zip_packaging_for_syntaxes_and_language_packs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)

            files: dict[str, str] = {
                "LICENSE": "MIT\n",
                "README.md": "# Test\n",
                "CHANGELOG.md": "# Changelog\n",
                "orca-catalog.json": "{}\n",
                "Tests/test_dummy.py": "pass\n",
                "scripts/helper.py": "pass\n",
                "pyproject.toml": "[tool.ruff]\n",
                ".ruff_cache/CACHEDIR.TAG": "Signature\n",
                "themes/dark.json": json.dumps(
                    {
                        "schemaVersion": 1,
                        "base": "dark",
                        "tokens": {"--background": "#0F0F0F", "--foreground": "#CCCCCC"},
                        "tokenColors": [],
                    }
                ),
                "terminal/dark.json": json.dumps(
                    {
                        "schemaVersion": 1,
                        "mode": "dark",
                        "terminal": {
                            k: "#112233"
                            for k in sorted(validate_orca_catalog.TERMINAL_REQUIRED_KEYS)
                        },
                    }
                ),
                "icons/svg/file.svg": '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"/>',
                "icons/theme.json": json.dumps(
                    {
                        "schemaVersion": 1,
                        "icons": {"file": "icons/svg/file.svg"},
                        "fileNames": {},
                        "fileExtensions": {},
                        "folderNames": {},
                        "folderNamesExpanded": {},
                    }
                ),
                "syntaxes/wow-lua.tmLanguage.json": json.dumps(
                    {"scopeName": "source.wow-lua", "patterns": []}
                ),
                "syntaxes/language-configuration.json": json.dumps(
                    {"comments": {"lineComment": "--"}}
                ),
                "locales/es-ES.json": json.dumps({"app.title": "Nem Obsidian"}),
                "orca-plugin.json": json.dumps(
                    _make_manifest(
                        version="1.2.0",
                        contributes={
                            "themes": [{"id": "dark", "title": "Dark", "path": "themes/dark.json"}],
                            "terminalThemes": [
                                {"id": "dark", "title": "Dark", "path": "terminal/dark.json"}
                            ],
                            "iconThemes": [
                                {"id": "icons", "title": "Icons", "path": "icons/theme.json"}
                            ],
                            "syntaxes": [
                                {
                                    "id": "wow-lua",
                                    "title": "WoW Lua",
                                    "scopeName": "source.wow-lua",
                                    "path": "syntaxes/wow-lua.tmLanguage.json",
                                    "configuration": "syntaxes/language-configuration.json",
                                    "extensions": [".lua"],
                                }
                            ],
                            "languagePacks": [
                                {
                                    "locale": "es-ES",
                                    "displayName": "Espanol",
                                    "path": "locales/es-ES.json",
                                }
                            ],
                        },
                    )
                ),
            }
            for rel, content in files.items():
                target = repo / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")

            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)
            subprocess.run(
                ["git", "tag", "-a", "v1.2.0", "-m", "Release v1.2.0"],
                cwd=repo,
                check=True,
            )

            zip_path = repo / "out" / "plugin.zip"
            checksums_path = repo / "out" / "SHA256SUMS.txt"
            packaged = package_orca_plugin.package_plugin_zip("v1.2.0", zip_path, cwd=repo)
            digest = package_orca_plugin.write_checksums(zip_path, checksums_path)

            self.assertEqual(digest, hashlib.sha256(zip_path.read_bytes()).hexdigest())
            self.assertIn("syntaxes/wow-lua.tmLanguage.json", packaged)
            self.assertIn("syntaxes/language-configuration.json", packaged)
            self.assertIn("locales/es-ES.json", packaged)
            self.assertIn("terminal/dark.json", packaged)
            self.assertIn("icons/svg/file.svg", packaged)
            self.assertNotIn("orca-catalog.json", packaged)
            self.assertNotIn("Tests/test_dummy.py", packaged)
            self.assertNotIn("scripts/helper.py", packaged)
            self.assertNotIn("pyproject.toml", packaged)
            self.assertNotIn(".ruff_cache/CACHEDIR.TAG", packaged)

    def test_forbidden_package_paths_block_pyproject_and_ruff_cache(self) -> None:
        self.assertTrue(validate_orca_catalog.is_forbidden_package_path("pyproject.toml"))
        self.assertTrue(validate_orca_catalog.is_forbidden_package_path(".ruff_cache"))
        self.assertTrue(validate_orca_catalog.is_forbidden_package_path(".ruff_cache/CACHEDIR.TAG"))

    def test_git_commit_loader_passes_timeout_and_check_false(self) -> None:
        fake_proc = subprocess.CompletedProcess(
            args=["git", "show", f"{SAMPLE_COMMIT_A}:orca-plugin.json"],
            returncode=0,
            stdout=b"{}",
            stderr=b"",
        )
        with mock.patch.object(validate_orca_catalog.subprocess, "run", return_value=fake_proc) as m_run:
            loader = validate_orca_catalog.git_commit_loader(SAMPLE_COMMIT_A)
            self.assertEqual(loader("orca-plugin.json"), b"{}")
        m_run.assert_called_once()
        _, kwargs = m_run.call_args
        self.assertIs(kwargs.get("check"), False)
        self.assertIsNotNone(kwargs.get("timeout"))
        self.assertGreater(kwargs["timeout"], 0)

    def test_validate_workflow_runs_pinned_ruff(self) -> None:
        wf_text = (REPO_ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
        self.assertIn("ruff==0.16.0", wf_text)
        self.assertIn("ruff check", wf_text)


if __name__ == "__main__":
    unittest.main()
