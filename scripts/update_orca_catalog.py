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
import struct
import subprocess
import sys
from pathlib import Path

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
CATEGORIES = ["themes", "icons"]
MAX_RELEASES = 32

CONTRIBUTION_KINDS = (
    "themes",
    "terminalThemes",
    "iconThemes",
    "grammars",
    "translations",
    "commands",
    "keybindings",
    "panels",
    "editors",
)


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


def png_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Only PNG images are supported for dimension extraction")
    width, height = struct.unpack(">II", data[16:24])
    return int(width), int(height)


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


def build_contributes(manifest: dict[str, object]) -> list[dict[str, str]]:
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
            name = item.get("title") or item.get("name") or item.get("label") or item.get("id")
            if isinstance(name, str) and name:
                summary.append({"kind": kind, "name": name})
    return summary


def build_images(commit: str, manifest: dict[str, object]) -> dict[str, object] | None:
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


def build_release_entry(commit: str) -> tuple[dict[str, object], dict[str, object]]:
    manifest = json.loads(git("show", f"{commit}:orca-plugin.json"))
    if manifest.get("manifestVersion") != 2:
        raise ValueError("Catalog releases require manifestVersion 2")

    engines = manifest.get("engines") or {}
    orca_range = str(engines.get("orca", ""))
    if not orca_range.startswith(">="):
        raise ValueError(f"Expected engines.orca to start with '>=': {orca_range!r}")
    minimum_orca = orca_range.removeprefix(">=")

    entry: dict[str, object] = {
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

    images = build_images(commit, manifest)
    if images:
        entry["images"] = images

    return manifest, entry


def load_existing_releases(catalog_path: Path) -> list[dict[str, object]]:
    if not catalog_path.exists():
        return []
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    for plugin in data.get("plugins", []):
        if plugin.get("id") == PLUGIN_KEY and isinstance(plugin.get("releases"), list):
            return plugin["releases"]
    return []


def update_catalog(ref: str, catalog_path: Path) -> dict[str, object]:
    commit = resolve_commit(ref)
    manifest, new_entry = build_release_entry(commit)

    existing = [
        r
        for r in load_existing_releases(catalog_path)
        if r.get("version") != new_entry["version"]
    ]
    releases = [new_entry, *existing][:MAX_RELEASES]

    catalog: dict[str, object] = {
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
                "description": manifest["description"],
                "categories": CATEGORIES,
                "releases": releases,
            }
        ],
    }
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate or update orca-catalog.json for a committed Git ref."
    )
    parser.add_argument(
        "--ref",
        required=True,
        help="Git tag or commit SHA to publish in orca-catalog.json (e.g. v1.1.2).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=CATALOG_PATH,
        help="Path to orca-catalog.json (default: orca-catalog.json).",
    )
    args = parser.parse_args()

    catalog = update_catalog(args.ref, args.output)
    rendered = json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
    args.output.write_text(rendered, encoding="utf-8", newline="\n")
    release = catalog["plugins"][0]["releases"][0]  # type: ignore[index]
    print(
        f"Updated {args.output} for {PLUGIN_KEY} "
        f"v{release['version']} ({release['commit'][:12]})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
