#!/usr/bin/env python3
"""Synchronize orca-catalog.json with a committed Git ref (tag or commit SHA).

Uses the exact `orca-plugin-tree-v1` SHA-256 hashing algorithm that Orca uses
when validating catalog releases, with zero external dependencies so it runs
cleanly in GitHub Actions without needing the Orca desktop binary.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_orca_catalog import (  # noqa: E402
    CATALOG_CONTRIBUTION_KINDS,
    FILE_TYPE_RE,
    MAX_CONTRIBUTES,
    MAX_RELEASES,
    assert_valid_catalog,
    assert_valid_manifest,
    git_commit_loader,
    parse_semver,
    png_dimensions,
)

SCHEMA_URL = (
    "https://raw.githubusercontent.com/stablyai/orca/main/"
    "docs/schemas/plugins/orca-catalog.v2.schema.json"
)
CATALOG_PATH = Path("orca-catalog.json")
CATALOG_VERSION = 2
CATALOG_NAME = "Nemreaper Orca Plugins"
CATALOG_OWNER = "Nemreaper"
PLUGIN_KEY = "nemreaper.nem-obsidian"
REPO_URL = "https://github.com/Nemreaper/Nem-Obsidian-Orca.git"
REPO_REF = "main"
CATEGORIES = ["themes", "terminal-themes", "icons"]

CONTRIBUTION_KINDS = CATALOG_CONTRIBUTION_KINDS

CATEGORY_BY_CONTRIBUTION: tuple[tuple[str, str], ...] = (
    ("themes", "themes"),
    ("terminalThemes", "terminal-themes"),
    ("iconThemes", "icons"),
    ("syntaxes", "syntaxes"),
    ("languagePacks", "language-packs"),
)


class TagImmutabilityError(ValueError):
    """Raised when a release tag moves an existing version to a different commit."""


def git(*args: str, text: bool = True) -> str | bytes:
    proc = subprocess.run(
        ["git", *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return proc.stdout.decode("utf-8") if text else proc.stdout


def resolve_commit(ref: str) -> str:
    commit = git("rev-parse", "--verify", f"{ref}^{{commit}}").strip()
    if len(commit) != 40:
        raise ValueError(f"Expected 40-char SHA-1 commit for {ref!r}, got {commit!r}")
    return commit


def compute_content_hash(commit: str) -> str:
    """Compute Orca's `orca-plugin-tree-v1` SHA-256 content hash for a commit."""
    raw = git("ls-tree", "-r", "-z", commit, text=False)
    tree: dict[str, object] = {}
    for entry in raw.split(b"\x00"):
        if not entry:
            continue
        meta, path_bytes = entry.split(b"\t", 1)
        _mode, obj_type, oid = meta.decode("ascii").split(" ")
        if obj_type != "blob":
            continue
        rel_path = path_bytes.decode("utf-8")
        parts = rel_path.split("/")
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part, {})  # type: ignore[assignment]
        node[parts[-1]] = oid

    files: list[tuple[str, str]] = []

    def walk(node: dict[str, object], prefix: str) -> None:
        for name in sorted(node.keys()):
            val = node[name]
            rel = f"{prefix}/{name}" if prefix else name
            if isinstance(val, dict):
                walk(val, rel)
            else:
                files.append((rel, val))  # type: ignore[arg-type]

    walk(tree, "")

    digest = hashlib.sha256()
    digest.update(b"orca-plugin-tree-v1\x00")
    for rel, oid in files:
        rel_bytes = rel.encode("utf-8")
        blob = git("cat-file", "blob", oid, text=False)
        digest.update(struct.pack(">Q", len(rel_bytes)))
        digest.update(rel_bytes)
        digest.update(struct.pack(">Q", len(blob)))
        digest.update(blob)
    return digest.hexdigest()


def image_entry(commit: str, path: str, alt: str) -> dict[str, object]:
    data = git("show", f"{commit}:{path}", text=False)
    width, height = png_dimensions(data)
    return {
        "path": path,
        "alt": alt,
        "sha256": hashlib.sha256(data).hexdigest(),
        "width": width,
        "height": height,
    }


def _file_match_detail(item: dict[str, Any]) -> str | None:
    extensions = [e for e in (item.get("extensions") or []) if isinstance(e, str) and e]
    filenames = [f for f in (item.get("filenames") or []) if isinstance(f, str) and f]
    joined = ", ".join([*extensions, *filenames])
    if not joined:
        return None
    return joined[:160]


def _contribution_entry(kind: str, item: dict[str, Any]) -> dict[str, str] | None:
    name: Any = None
    detail: str | None = None

    if kind in ("panels", "commands", "themes", "terminalThemes", "iconThemes"):
        name = item.get("title")
    elif kind == "events":
        name = item.get("on")
    elif kind == "hooks":
        name = item.get("event")
    elif kind == "languagePacks":
        name = item.get("locale")
    elif kind == "keybindings":
        name = item.get("key")
        cmd = item.get("command")
        if isinstance(cmd, str) and cmd:
            detail = cmd[:160]
    elif kind == "vmRecipes":
        name = item.get("path")
    elif kind == "fonts":
        name = item.get("family")
    elif kind in ("syntaxes", "customEditors"):
        name = item.get("title")
        detail = _file_match_detail(item)
    elif kind == "newFiles":
        name = item.get("title")
        ext = item.get("extension")
        if isinstance(ext, str) and ext:
            detail = ext[:160]
    elif kind == "statusBarItems":
        name = item.get("text") or item.get("id")
    elif kind == "mcpServers":
        name = item.get("name")
    else:
        name = item.get("title") or item.get("name") or item.get("label") or item.get("id")

    if not isinstance(name, str) or not name:
        return None
    entry: dict[str, str] = {"kind": kind, "name": name[:160]}
    if detail:
        entry["detail"] = detail
    return entry


def build_contributes(manifest: dict[str, Any]) -> list[dict[str, str]]:
    """Build catalog contribution summaries matching Orca's pluginContributionSummary."""
    contributes = manifest.get("contributes") or {}
    summary: list[dict[str, str]] = []
    if not isinstance(contributes, dict):
        return summary
    for kind in CONTRIBUTION_KINDS:
        items = contributes.get(kind)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            entry = _contribution_entry(kind, item)
            if entry is not None:
                summary.append(entry)
                if len(summary) >= MAX_CONTRIBUTES:
                    return summary
    return summary


def build_categories(manifest: dict[str, Any]) -> list[str]:
    """Derive catalog category slugs from manifest contributions."""
    contributes = manifest.get("contributes") or {}
    if not isinstance(contributes, dict):
        return list(CATEGORIES)
    derived: list[str] = []
    for contrib_key, slug in CATEGORY_BY_CONTRIBUTION:
        items = contributes.get(contrib_key)
        if isinstance(items, list) and items and slug not in derived:
            derived.append(slug)
    return derived or list(CATEGORIES)


def _extract_file_types(items: Any) -> list[str]:
    if not isinstance(items, list):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        for ext in item.get("extensions") or []:
            if not isinstance(ext, str) or not ext:
                continue
            cleaned = ext[1:].lower() if ext.startswith(".") else ext.lower()
            if FILE_TYPE_RE.match(cleaned) and cleaned not in seen:
                seen.add(cleaned)
                result.append(cleaned)
                if len(result) >= 32:
                    return result
    return result


def build_file_types(manifest: dict[str, Any]) -> tuple[list[str], list[str]]:
    contributes = manifest.get("contributes") or {}
    if not isinstance(contributes, dict):
        return [], []
    syntaxes = contributes.get("syntaxes") or []
    custom_editors = contributes.get("customEditors") or []
    handled = _extract_file_types([*(syntaxes if isinstance(syntaxes, list) else []), *(custom_editors if isinstance(custom_editors, list) else [])])
    editor_only = _extract_file_types(custom_editors)
    return handled, editor_only


def build_images(commit: str, manifest: dict[str, Any]) -> dict[str, object] | None:
    images: dict[str, object] = {}
    plugin_name = str(manifest.get("name", ""))

    icon = manifest.get("icon")
    if isinstance(icon, str) and icon:
        images["icon"] = image_entry(commit, icon, plugin_name)
    elif isinstance(icon, dict) and isinstance(icon.get("path"), str):
        images["icon"] = image_entry(
            commit, icon["path"], str(icon.get("alt") or plugin_name)
        )

    cover = manifest.get("cover")
    if isinstance(cover, str) and cover:
        images["cover"] = image_entry(commit, cover, plugin_name)
    elif isinstance(cover, dict) and isinstance(cover.get("path"), str):
        images["cover"] = image_entry(
            commit, cover["path"], str(cover.get("alt") or plugin_name)
        )

    return images or None


def read_manifest_at_commit(commit: str) -> dict[str, Any]:
    return json.loads(git("show", f"{commit}:orca-plugin.json"))


def build_release_entry(
    commit: str,
    *,
    validate: bool = True,
) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest = read_manifest_at_commit(commit)
    if validate:
        assert_valid_manifest(manifest, loader=git_commit_loader(commit))
    elif manifest.get("manifestVersion") != 2:
        raise ValueError("Catalog releases require manifestVersion 2")

    engines = manifest.get("engines") or {}
    orca_range = str(engines.get("orca", ""))
    if not orca_range.startswith(">="):
        raise ValueError(f"Expected engines.orca to start with '>=': {orca_range!r}")
    minimum_orca = orca_range.removeprefix(">=")

    entry: dict[str, Any] = {
        "version": manifest["version"],
        "commit": commit,
        "contentHash": compute_content_hash(commit),
        "execution": manifest["execution"],
        "minimumOrca": minimum_orca,
        "name": manifest["name"],
        "contributes": build_contributes(manifest),
    }

    capabilities = manifest.get("capabilities") or []
    if capabilities:
        cap_kinds = list(
            dict.fromkeys(
                c["kind"] if isinstance(c, dict) else str(c) for c in capabilities
            )
        )
        entry["capabilities"] = cap_kinds

    file_types, editor_file_types = build_file_types(manifest)
    if file_types:
        entry["fileTypes"] = file_types
    if editor_file_types:
        entry["editorFileTypes"] = editor_file_types

    images = build_images(commit, manifest)
    if images:
        entry["images"] = images

    return manifest, entry


def load_existing_plugin_entry(catalog_path: Path) -> dict[str, Any] | None:
    if not catalog_path.exists():
        return None
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    for plugin in data.get("plugins", []):
        if plugin.get("id") == PLUGIN_KEY:
            return plugin
    return None


def load_existing_releases(catalog_path: Path) -> list[dict[str, Any]]:
    plugin = load_existing_plugin_entry(catalog_path)
    if plugin and isinstance(plugin.get("releases"), list):
        return plugin["releases"]
    return []


def sort_releases_desc(releases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort catalog releases by SemVer 2.0.0 precedence descending."""
    return sorted(
        releases,
        key=lambda rel: parse_semver(str(rel["version"])),
        reverse=True,
    )


def check_tag_immutability(
    existing_releases: list[dict[str, Any]],
    new_entry: dict[str, Any],
    *,
    allow_retag: bool = False,
) -> None:
    """Fail if an existing version is moved to a different commit SHA without override."""
    target_version = new_entry.get("version")
    target_commit = new_entry.get("commit")
    for rel in existing_releases:
        if rel.get("version") != target_version:
            continue
        existing_commit = rel.get("commit")
        if existing_commit == target_commit:
            return
        if not allow_retag:
            raise TagImmutabilityError(
                f"Refusing to move existing release v{target_version} from commit "
                f"{existing_commit} to {target_commit}. Pass --allow-retag or set "
                f"ALLOW_RETAG=true to override."
            )
        return


def _resolve_newest_metadata(
    newest_release: dict[str, Any],
    new_entry: dict[str, Any],
    new_manifest: dict[str, Any],
    existing_plugin: dict[str, Any] | None,
) -> tuple[str, list[str]]:
    if newest_release.get("version") == new_entry.get("version"):
        return str(new_manifest["description"]), build_categories(new_manifest)

    newest_commit = newest_release.get("commit")
    if isinstance(newest_commit, str) and newest_commit:
        try:
            newest_manifest = read_manifest_at_commit(newest_commit)
            desc = newest_manifest.get("description")
            if isinstance(desc, str) and desc.strip():
                return desc, build_categories(newest_manifest)
        except (subprocess.CalledProcessError, ValueError, KeyError, json.JSONDecodeError):
            pass

    fallback_desc = (
        existing_plugin.get("description")
        if isinstance(existing_plugin, dict) and isinstance(existing_plugin.get("description"), str)
        else str(new_manifest["description"])
    )
    fallback_cats = (
        existing_plugin.get("categories")
        if isinstance(existing_plugin, dict) and isinstance(existing_plugin.get("categories"), list)
        else build_categories(new_manifest)
    )
    return fallback_desc, list(fallback_cats)


def update_catalog(
    ref: str,
    catalog_path: Path,
    *,
    allow_retag: bool = False,
    validate: bool = True,
) -> dict[str, Any]:
    commit = resolve_commit(ref)
    manifest, new_entry = build_release_entry(commit, validate=validate)

    existing_plugin = load_existing_plugin_entry(catalog_path)
    existing_releases = (
        existing_plugin["releases"]
        if existing_plugin and isinstance(existing_plugin.get("releases"), list)
        else []
    )
    check_tag_immutability(existing_releases, new_entry, allow_retag=allow_retag)

    merged = [
        new_entry,
        *(r for r in existing_releases if r.get("version") != new_entry["version"]),
    ]
    releases = sort_releases_desc(merged)[:MAX_RELEASES]
    newest_release = releases[0]

    description, categories = _resolve_newest_metadata(
        newest_release,
        new_entry,
        manifest,
        existing_plugin,
    )

    catalog: dict[str, Any] = {
        "$schema": SCHEMA_URL,
        "catalogVersion": CATALOG_VERSION,
        "name": CATALOG_NAME,
        "owner": CATALOG_OWNER,
        "plugins": [
            {
                "id": PLUGIN_KEY,
                "source": {
                    "kind": "git",
                    "url": REPO_URL,
                    "ref": REPO_REF,
                },
                "description": description,
                "categories": categories,
                "releases": releases,
            }
        ],
    }

    if validate:
        assert_valid_catalog(catalog, verify_image_digests=False)

    return catalog


def _env_flag(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate or update orca-catalog.json for a committed Git ref."
    )
    parser.add_argument(
        "--ref",
        required=True,
        help="Git tag or commit SHA to publish in orca-catalog.json (e.g. v1.1.3).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=CATALOG_PATH,
        help="Path to orca-catalog.json (default: orca-catalog.json).",
    )
    parser.add_argument(
        "--allow-retag",
        action="store_true",
        help="Explicitly allow moving an existing catalog version to a different commit SHA.",
    )
    args = parser.parse_args()

    allow_retag = args.allow_retag or _env_flag("ALLOW_RETAG")
    catalog = update_catalog(args.ref, args.output, allow_retag=allow_retag)
    rendered = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    args.output.write_text(rendered, encoding="utf-8", newline="\n")
    release = catalog["plugins"][0]["releases"][0]
    print(
        f"Updated {args.output} for {PLUGIN_KEY} "
        f"(newest v{release['version']} @ {release['commit'][:12]})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
