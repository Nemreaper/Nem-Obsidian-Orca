#!/usr/bin/env python3
"""Deterministic schema and asset validator for Orca plugins and catalogs.

Zero external dependencies so it runs directly in GitHub Actions and local
unit tests before committing or pushing orca-catalog.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

FileLoader = Callable[[str], bytes]
GIT_SUBPROCESS_TIMEOUT_SEC = 60.0

SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"(?:-((?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
QUALIFIED_KEY_RE = re.compile(
    r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]+(?:-[a-z0-9]+)*$"
)
OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$")
SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
ENGINE_ORCA_RE = re.compile(r"^>=(\d+\.\d+\.\d+)$")
MIN_ORCA_RE = re.compile(r"^\d+\.\d+\.\d+$")
HTTPS_URL_RE = re.compile(r"^https://\S+$")
GIT_URL_RE = re.compile(r"^(?:https://\S+|ssh://\S+|git@[^\s:]+:\S+)$")
HEX6_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
FILE_EXT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+._-]{0,31}$")
FILE_TYPE_RE = re.compile(r"^[a-z0-9][a-z0-9+_-]{0,15}$")
GRAMMAR_SCOPE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*(?:\.[A-Za-z0-9_-]+)+$")
LOCALE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")
SVG_START_RE = re.compile(
    r"^(?:<\?xml[^>]*\?>\s*)?(?:<!--[\s\S]*?-->\s*)*<svg[\s>/]",
    re.IGNORECASE,
)
SVG_FORBIDDEN_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)", re.IGNORECASE)

RESERVED_IDS = frozenset({"constructor", "prototype"})
WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)

PLUGIN_EXECUTION_PROFILES = (
    "data",
    "declarative",
    "sandboxed-ui",
    "trusted-worker",
)
EXECUTION_RANK = {name: idx for idx, name in enumerate(PLUGIN_EXECUTION_PROFILES)}

PLUGIN_CONTRIBUTION_POINTS = (
    "panels",
    "commands",
    "events",
    "hooks",
    "languagePacks",
    "keybindings",
    "vmRecipes",
    "themes",
    "terminalThemes",
    "iconThemes",
    "fonts",
    "syntaxes",
    "customEditors",
    "newFiles",
    "settings",
    "statusBarItems",
    "mcpServers",
)
PLUGIN_CONTRIBUTION_POINT_SET = frozenset(PLUGIN_CONTRIBUTION_POINTS)

CATALOG_CONTRIBUTION_KINDS = (
    "panels",
    "commands",
    "events",
    "hooks",
    "languagePacks",
    "keybindings",
    "vmRecipes",
    "themes",
    "terminalThemes",
    "iconThemes",
    "fonts",
    "syntaxes",
    "customEditors",
    "newFiles",
    "statusBarItems",
    "mcpServers",
)

PLUGIN_CAPABILITY_KINDS = frozenset(
    {
        "workspace:read",
        "workspace:write",
        "agent:read",
        "agent:launch",
        "terminal:send",
        "terminal:read",
        "notifications:show",
        "storage:own",
        "secrets:own",
        "settings:own",
        "appearance:write",
        "workspace:create",
        "automation:read",
        "automation:write",
        "history:read",
    }
)

PLUGIN_CATALOG_TYPES = (
    "interface-language",
    "app-theme",
    "terminal-theme",
    "icon-theme",
    "syntax",
    "instructions",
    "panel",
    "editor",
    "worker",
)
PLUGIN_CATALOG_TYPE_PROFILE = {
    "instructions": "declarative",
    "panel": "sandboxed-ui",
    "editor": "sandboxed-ui",
    "worker": "trusted-worker",
}
UNSUPPORTED_MARKETPLACE_CATEGORIES = frozenset({"skills"})

PLUGIN_APP_THEME_REQUIRED_TOKENS = frozenset({"--background", "--foreground"})
PLUGIN_APP_THEME_TOKENS = frozenset(
    {
        "--background",
        "--editor-surface",
        "--foreground",
        "--card",
        "--card-foreground",
        "--popover",
        "--popover-foreground",
        "--primary",
        "--primary-foreground",
        "--secondary",
        "--secondary-foreground",
        "--muted",
        "--muted-foreground",
        "--accent",
        "--accent-foreground",
        "--border",
        "--floating-border",
        "--menu-separator",
        "--input",
        "--ring",
        "--chart-1",
        "--chart-2",
        "--chart-3",
        "--chart-4",
        "--chart-5",
        "--sidebar",
        "--sidebar-foreground",
        "--sidebar-primary",
        "--sidebar-primary-foreground",
        "--sidebar-accent",
        "--sidebar-accent-foreground",
        "--sidebar-border",
        "--sidebar-ring",
        "--worktree-sidebar",
        "--worktree-sidebar-foreground",
        "--worktree-sidebar-accent",
        "--worktree-sidebar-accent-foreground",
        "--worktree-sidebar-border",
        "--worktree-sidebar-section-divider",
        "--worktree-sidebar-ring",
        "--worktree-sidebar-active",
        "--worktree-sidebar-active-border",
        "--host-badge",
        "--host-badge-foreground",
        "--tab-bar",
        "--tab-active",
        "--tab-active-foreground",
        "--tab-active-indicator",
        "--tab-inactive",
        "--tab-inactive-foreground",
        "--split-divider",
        "--split-divider-hover",
        "--chat-user-message",
        "--chat-bold-foreground",
        "--chat-muted-foreground",
        "--chat-inline-code",
        "--chat-inline-code-foreground",
        "--chat-inline-code-border",
        "--chat-code-block",
        "--chat-selection",
        "--chat-selection-foreground",
        "--text-link",
        "--theme-accent-foreground",
        "--editor-selection",
        "--diff-added",
        "--diff-added-background",
        "--diff-added-emphasis",
        "--diff-added-gutter",
        "--diff-removed",
        "--diff-removed-background",
        "--diff-removed-emphasis",
        "--diff-removed-gutter",
        "--git-decoration-added",
        "--git-decoration-modified",
        "--git-decoration-deleted",
        "--git-decoration-renamed",
        "--git-decoration-untracked",
        "--git-decoration-copied",
        "--git-decoration-ignored",
    }
)

TERMINAL_REQUIRED_KEYS = frozenset(
    {
        "background",
        "foreground",
        "cursor",
        "black",
        "red",
        "green",
        "yellow",
        "blue",
        "magenta",
        "cyan",
        "white",
        "brightBlack",
        "brightRed",
        "brightGreen",
        "brightYellow",
        "brightBlue",
        "brightMagenta",
        "brightCyan",
        "brightWhite",
    }
)

ICON_THEME_SLOTS = frozenset({"file", "folder", "folder-open"})
ICON_THEME_NAME_MAPS = (
    "fileNames",
    "fileExtensions",
    "folderNames",
    "folderNamesExpanded",
)
ICON_THEME_MAPPING_LIMIT = 512
ICON_SVG_MAX_BYTES = 64 * 1024
THEME_FILE_MAX_BYTES = 16 * 1024
MAX_RELEASES = 32
MAX_CONTRIBUTES = 64
MAX_CATEGORIES = 16
MAX_SCREENSHOTS = 6

ALLOWED_PACKAGE_ROOT_FILES = frozenset(
    {
        "orca-plugin.json",
        "LICENSE",
        "README.md",
        "CHANGELOG.md",
    }
)
ALLOWED_PACKAGE_PREFIXES = (
    "themes/",
    "terminal/",
    "icons/",
    "images/",
    "syntaxes/",
    "locales/",
)
FORBIDDEN_PACKAGE_EXACT = frozenset(
    {
        "orca-catalog.json",
        ".gitignore",
        ".gitattributes",
        "pyproject.toml",
        ".ruff_cache",
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
    }
)
FORBIDDEN_PACKAGE_PREFIXES = (
    ".git/",
    ".github/",
    ".claude/",
    ".agents/",
    ".orca/",
    ".ruff_cache/",
    "scripts/",
    "Docs/",
    "docs/",
    "Tests/",
    "tests/",
    "node_modules/",
)


class SchemaValidationError(ValueError):
    """Raised when an Orca plugin manifest or catalog fails schema validation."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = list(errors)
        bullet_list = "\n".join(f"- {err}" for err in self.errors)
        super().__init__(f"Schema validation failed ({len(self.errors)} error(s)):\n{bullet_list}")


@dataclass(frozen=True)
class SemVer:
    """SemVer 2.0.0 parsed version with full precedence ordering."""

    major: int
    minor: int
    patch: int
    prerelease: tuple[int | str, ...] = ()
    build: str = ""

    def _compare(self, other: SemVer) -> int:
        core_a = (self.major, self.minor, self.patch)
        core_b = (other.major, other.minor, other.patch)
        if core_a != core_b:
            return -1 if core_a < core_b else 1

        # Build metadata is ignored for SemVer 2.0.0 precedence.
        if not self.prerelease and not other.prerelease:
            return 0
        if not self.prerelease:
            return 1
        if not other.prerelease:
            return -1

        for left, right in zip(self.prerelease, other.prerelease, strict=False):
            if left == right:
                continue
            left_num = isinstance(left, int)
            right_num = isinstance(right, int)
            if left_num and right_num:
                return -1 if left < right else 1
            if left_num and not right_num:
                return -1
            if not left_num and right_num:
                return 1
            return -1 if str(left) < str(right) else 1

        if len(self.prerelease) != len(other.prerelease):
            return -1 if len(self.prerelease) < len(other.prerelease) else 1
        return 0

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) < 0

    def __le__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) <= 0

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) > 0

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) >= 0

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, SemVer):
            return NotImplemented
        return self._compare(other) == 0


def parse_semver(value: str) -> SemVer:
    if not isinstance(value, str):
        raise ValueError(f"SemVer must be a string, got {type(value).__name__}")
    match = SEMVER_RE.match(value)
    if not match:
        raise ValueError(f"Invalid SemVer 2.0.0 string: {value!r}")
    major, minor, patch = int(match.group(1)), int(match.group(2)), int(match.group(3))
    pre_raw = match.group(4)
    build = match.group(5) or ""
    prerelease: tuple[int | str, ...] = ()
    if pre_raw:
        parts: list[int | str] = []
        for ident in pre_raw.split("."):
            parts.append(int(ident) if ident.isdigit() else ident)
        prerelease = tuple(parts)
    return SemVer(major, minor, patch, prerelease, build)


def is_valid_semver(value: object) -> bool:
    if not isinstance(value, str) or not value or len(value) > 128:
        return False
    return SEMVER_RE.match(value) is not None


def _is_exact_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_safe_relative_path(path: object) -> bool:
    if not isinstance(path, str) or not path or len(path) > 1024:
        return False
    if "\\" in path or path.startswith("/") or path.endswith("/"):
        return False
    for ch in path:
        if ord(ch) <= 31 or ch in '<>:"|?*':
            return False
    for seg in path.split("/"):
        if not seg or seg in {".", ".."} or seg.endswith(".") or seg.endswith(" "):
            return False
        base = seg.split(".", 1)[0].upper()
        if base in WINDOWS_RESERVED_NAMES:
            return False
    return True


def is_forbidden_package_path(rel_path: str) -> bool:
    if rel_path in FORBIDDEN_PACKAGE_EXACT:
        return True
    lower = rel_path.lower()
    for prefix in FORBIDDEN_PACKAGE_PREFIXES:
        if lower.startswith(prefix.lower()):
            return True
    return False


def disk_loader(root: Path) -> FileLoader:
    resolved_root = root.resolve()

    def _load(rel_path: str) -> bytes:
        if not is_safe_relative_path(rel_path):
            raise FileNotFoundError(f"Unsafe relative path: {rel_path!r}")
        target = (resolved_root / rel_path).resolve()
        try:
            target.relative_to(resolved_root)
        except ValueError as exc:
            raise FileNotFoundError(f"Path escapes repo root: {rel_path!r}") from exc
        if not target.is_file():
            raise FileNotFoundError(f"File not found: {rel_path}")
        return target.read_bytes()

    return _load


def git_commit_loader(commit: str, cwd: Path | None = None) -> FileLoader:
    def _load(rel_path: str) -> bytes:
        if not is_safe_relative_path(rel_path):
            raise FileNotFoundError(f"Unsafe relative path: {rel_path!r}")
        proc = subprocess.run(
            ["git", "show", f"{commit}:{rel_path}"],
            cwd=cwd,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=GIT_SUBPROCESS_TIMEOUT_SEC,
        )
        if proc.returncode != 0:
            raise FileNotFoundError(f"{commit}:{rel_path} not found in git")
        return proc.stdout

    return _load


def png_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a valid PNG image")
    width, height = struct.unpack(">II", data[16:24])
    return int(width), int(height)


def is_plausible_svg(data: bytes) -> bool:
    if len(data) == 0 or len(data) > ICON_SVG_MAX_BYTES:
        return False
    try:
        text = data.decode("utf-8").strip()
    except UnicodeDecodeError:
        return False
    return bool(SVG_START_RE.match(text)) and not bool(SVG_FORBIDDEN_RE.search(text))


def validate_app_theme(data: Any, label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}: app theme must be a JSON object"]
    if not _is_exact_int(data.get("schemaVersion")) or data.get("schemaVersion") != 1:
        errors.append(f"{label}: schemaVersion must be 1")
    if data.get("base") not in {"dark", "light"}:
        errors.append(f"{label}: base must be 'dark' or 'light'")

    tokens = data.get("tokens")
    if not isinstance(tokens, dict):
        errors.append(f"{label}: tokens must be an object")
    else:
        for req in sorted(PLUGIN_APP_THEME_REQUIRED_TOKENS):
            if req not in tokens:
                errors.append(f"{label}: missing required token {req!r}")
        for key, val in tokens.items():
            if key not in PLUGIN_APP_THEME_TOKENS:
                errors.append(f"{label}: unknown app theme token {key!r}")
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{label}: token {key!r} must be a non-empty color string")

    token_colors = data.get("tokenColors")
    if token_colors is not None:
        if not isinstance(token_colors, list):
            errors.append(f"{label}: tokenColors must be an array")
        else:
            for idx, rule in enumerate(token_colors):
                if not isinstance(rule, dict):
                    errors.append(f"{label}: tokenColors[{idx}] must be an object")
                    continue
                scope = rule.get("scope")
                if not (
                    (isinstance(scope, str) and scope.strip())
                    or (
                        isinstance(scope, list)
                        and scope
                        and all(isinstance(s, str) and s.strip() for s in scope)
                    )
                ):
                    errors.append(f"{label}: tokenColors[{idx}].scope must be non-empty string or string list")
                settings = rule.get("settings")
                if not isinstance(settings, dict) or not settings:
                    errors.append(f"{label}: tokenColors[{idx}].settings must be a non-empty object")
    return errors


def validate_terminal_theme(data: Any, label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}: terminal theme must be a JSON object"]
    if not _is_exact_int(data.get("schemaVersion")) or data.get("schemaVersion") != 1:
        errors.append(f"{label}: schemaVersion must be 1")
    if data.get("mode") not in {"dark", "light"}:
        errors.append(f"{label}: mode must be 'dark' or 'light'")

    terminal = data.get("terminal")
    if not isinstance(terminal, dict):
        errors.append(f"{label}: terminal must be an object")
    else:
        for req in sorted(TERMINAL_REQUIRED_KEYS):
            val = terminal.get(req)
            if not isinstance(val, str) or not HEX_COLOR_RE.match(val):
                errors.append(f"{label}: terminal.{req} must be a #RRGGBB or #RRGGBBAA hex color")
        for key, val in terminal.items():
            if not isinstance(val, str) or not HEX_COLOR_RE.match(val):
                errors.append(f"{label}: terminal.{key} must be a #RRGGBB or #RRGGBBAA hex color")
    return errors


def validate_icon_theme(
    data: Any,
    label: str,
    *,
    loader: FileLoader | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}: icon theme must be a JSON object"]
    if not _is_exact_int(data.get("schemaVersion")) or data.get("schemaVersion") != 1:
        errors.append(f"{label}: schemaVersion must be 1")

    allowed_keys = {"schemaVersion", "icons", *ICON_THEME_NAME_MAPS}
    for key in data:
        if key not in allowed_keys:
            errors.append(f"{label}: unexpected top-level key {key!r}")

    referenced_paths: list[tuple[str, str]] = []
    total_mappings = 0

    icons = data.get("icons", {})
    if not isinstance(icons, dict):
        errors.append(f"{label}: icons must be an object")
    else:
        for slot, svg_path in icons.items():
            total_mappings += 1
            if slot not in ICON_THEME_SLOTS:
                errors.append(f"{label}: unknown icon slot {slot!r}")
            if not is_safe_relative_path(svg_path):
                errors.append(f"{label}: icons.{slot} has unsafe path {svg_path!r}")
            else:
                referenced_paths.append((f"icons.{slot}", svg_path))

    for map_name in ICON_THEME_NAME_MAPS:
        mapping = data.get(map_name, {})
        if not isinstance(mapping, dict):
            errors.append(f"{label}: {map_name} must be an object")
            continue
        seen_lower: set[str] = set()
        for key, svg_path in mapping.items():
            total_mappings += 1
            if not isinstance(key, str) or not key or len(key) > 128:
                errors.append(f"{label}: {map_name} has invalid key {key!r}")
                continue
            if "/" in key or "\\" in key or any(ord(ch) <= 31 for ch in key):
                errors.append(f"{label}: {map_name}.{key!r} contains unsafe characters")
            if map_name == "fileExtensions" and not FILE_EXT_RE.match(key):
                errors.append(f"{label}: {map_name}.{key!r} is not a valid extension key")
            canonical = key.lower()
            if canonical in seen_lower:
                errors.append(f"{label}: duplicate case-insensitive key {key!r} in {map_name}")
            seen_lower.add(canonical)
            if not is_safe_relative_path(svg_path):
                errors.append(f"{label}: {map_name}.{key} has unsafe path {svg_path!r}")
            else:
                referenced_paths.append((f"{map_name}.{key}", svg_path))

    if total_mappings > ICON_THEME_MAPPING_LIMIT:
        errors.append(
            f"{label}: icon theme has {total_mappings} mappings (max {ICON_THEME_MAPPING_LIMIT})"
        )

    if loader is not None:
        checked_svgs: dict[str, str | None] = {}
        for ctx_key, svg_path in referenced_paths:
            if svg_path not in checked_svgs:
                try:
                    raw = loader(svg_path)
                except (FileNotFoundError, OSError):
                    checked_svgs[svg_path] = f"missing referenced icon file {svg_path!r}"
                else:
                    if not is_plausible_svg(raw):
                        checked_svgs[svg_path] = f"invalid SVG file {svg_path!r}"
                    else:
                        checked_svgs[svg_path] = None
            err = checked_svgs[svg_path]
            if err:
                errors.append(f"{label}: {ctx_key}: {err}")
    return errors


def validate_syntax_artifact(data: Any, label: str) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}: syntax grammar must be a JSON object"]
    scope_name = data.get("scopeName")
    if scope_name is not None and (
        not isinstance(scope_name, str) or not GRAMMAR_SCOPE_RE.match(scope_name)
    ):
        errors.append(f"{label}: invalid grammar scopeName {scope_name!r}")
    return errors


def validate_language_pack_artifact(data: Any, label: str) -> list[str]:
    if not isinstance(data, dict):
        return [f"{label}: language pack must be a JSON object"]
    return []


def collect_required_plugin_files(
    manifest: dict[str, Any],
    loader: FileLoader,
) -> set[str]:
    """Return every runtime file required in a packaged plugin archive."""
    required: set[str] = set(ALLOWED_PACKAGE_ROOT_FILES)
    contributes = manifest.get("contributes") or {}
    if isinstance(contributes, dict):
        for kind in ("themes", "terminalThemes", "iconThemes", "syntaxes", "languagePacks"):
            items = contributes.get(kind) or []
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                rel_path = item.get("path")
                if isinstance(rel_path, str) and rel_path:
                    required.add(rel_path)
                    if kind == "iconThemes":
                        icon_theme = json.loads(loader(rel_path).decode("utf-8"))
                        for mapping_key in ("icons", *ICON_THEME_NAME_MAPS):
                            mapping = icon_theme.get(mapping_key) or {}
                            if isinstance(mapping, dict):
                                for svg_path in mapping.values():
                                    if isinstance(svg_path, str) and svg_path:
                                        required.add(svg_path)
                if kind == "syntaxes":
                    config_path = item.get("configuration")
                    if isinstance(config_path, str) and config_path:
                        required.add(config_path)

    for asset_key in ("icon", "cover"):
        asset = manifest.get(asset_key)
        if isinstance(asset, str) and asset:
            required.add(asset)
        elif isinstance(asset, dict) and isinstance(asset.get("path"), str) and asset["path"]:
            required.add(asset["path"])

    screenshots = manifest.get("screenshots") or []
    if isinstance(screenshots, list):
        for shot in screenshots:
            if isinstance(shot, dict) and isinstance(shot.get("path"), str) and shot["path"]:
                required.add(shot["path"])
    return required


def validate_manifest(
    manifest: Any,
    *,
    loader: FileLoader | None = None,
    expected_version: str | None = None,
) -> list[str]:
    """Validate an Orca v2 plugin manifest and optionally all referenced assets."""
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["orca-plugin.json must be a JSON object"]

    if not _is_exact_int(manifest.get("manifestVersion")) or manifest.get("manifestVersion") != 2:
        errors.append("manifestVersion must be integer 2")

    plugin_id = manifest.get("id")
    if (
        not isinstance(plugin_id, str)
        or not plugin_id
        or len(plugin_id) > 64
        or not SLUG_RE.match(plugin_id)
        or plugin_id in RESERVED_IDS
    ):
        errors.append(f"id must be a lowercase slug <= 64 chars (got {plugin_id!r})")

    name = manifest.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > 128:
        errors.append("name must be a non-empty string <= 128 chars")

    version = manifest.get("version")
    if not is_valid_semver(version):
        errors.append(f"version must be a valid SemVer 2.0.0 string (got {version!r})")
    elif expected_version is not None and version != expected_version:
        errors.append(
            f"manifest version {version!r} does not match expected version {expected_version!r}"
        )

    execution = manifest.get("execution")
    if execution not in PLUGIN_EXECUTION_PROFILES:
        errors.append(
            f"execution must be one of {PLUGIN_EXECUTION_PROFILES} (got {execution!r})"
        )

    description = manifest.get("description")
    if not isinstance(description, str) or not description.strip() or len(description) > 4096:
        errors.append("description must be a non-empty string <= 4096 chars")

    engines = manifest.get("engines")
    if not isinstance(engines, dict):
        errors.append("engines must be an object containing 'orca'")
    else:
        orca_range = engines.get("orca")
        if not isinstance(orca_range, str) or not ENGINE_ORCA_RE.match(orca_range):
            errors.append(
                f"engines.orca must match '>=x.y.z' (got {orca_range!r})"
            )

    for url_field in ("repository", "homepage"):
        if url_field in manifest and manifest[url_field] is not None:
            val = manifest[url_field]
            if not isinstance(val, str) or len(val) > 2048 or not HTTPS_URL_RE.match(val):
                errors.append(f"{url_field} must be an https:// URL (got {val!r})")

    capabilities = manifest.get("capabilities", [])
    if not isinstance(capabilities, list):
        errors.append("capabilities must be an array")
    else:
        if execution == "data" and len(capabilities) > 0:
            errors.append("execution='data' plugins cannot declare capabilities")
        for idx, cap in enumerate(capabilities):
            kind = cap.get("kind") if isinstance(cap, dict) else cap
            if kind not in PLUGIN_CAPABILITY_KINDS:
                errors.append(f"capabilities[{idx}] has unknown capability {kind!r}")

    for asset_key in ("icon", "cover"):
        asset = manifest.get(asset_key)
        if asset is None:
            continue
        asset_path: Any = None
        if isinstance(asset, str):
            asset_path = asset
        elif isinstance(asset, dict):
            asset_path = asset.get("path")
            if asset_key == "cover":
                alt = asset.get("alt")
                if not isinstance(alt, str) or not alt.strip() or len(alt) > 160:
                    errors.append("cover.alt must be a non-empty string <= 160 chars")
        else:
            errors.append(f"{asset_key} must be a path string or object")
            continue

        if not is_safe_relative_path(asset_path):
            errors.append(f"{asset_key} path is unsafe: {asset_path!r}")
        elif loader is not None:
            try:
                raw = loader(asset_path)
            except (FileNotFoundError, OSError):
                errors.append(f"{asset_key} file missing: {asset_path!r}")
            else:
                if asset_path.lower().endswith(".png"):
                    try:
                        w, h = png_dimensions(raw)
                        if asset_key == "icon" and (w < 128 or h < 128 or w != h):
                            errors.append(
                                f"icon PNG must be square and >= 128x128 (got {w}x{h})"
                            )
                        if asset_key == "cover" and (w < 800 or h < 500):
                            errors.append(
                                f"cover PNG must be >= 800x500 (got {w}x{h})"
                            )
                    except ValueError as exc:
                        errors.append(f"{asset_key} PNG invalid ({asset_path}): {exc}")

    contributes = manifest.get("contributes")
    if contributes is not None:
        if not isinstance(contributes, dict):
            errors.append("contributes must be an object")
        else:
            for key in contributes:
                if key not in PLUGIN_CONTRIBUTION_POINT_SET:
                    errors.append(
                        f"contributes.{key!r} is not a valid Orca v2 contribution point"
                    )

            for family in ("themes", "terminalThemes", "iconThemes"):
                items = contributes.get(family, [])
                if not isinstance(items, list):
                    errors.append(f"contributes.{family} must be an array")
                    continue
                seen_ids: set[str] = set()
                for idx, item in enumerate(items):
                    ctx = f"contributes.{family}[{idx}]"
                    if not isinstance(item, dict):
                        errors.append(f"{ctx} must be an object")
                        continue
                    item_id = item.get("id")
                    if (
                        not isinstance(item_id, str)
                        or not SLUG_RE.match(item_id)
                        or item_id in RESERVED_IDS
                    ):
                        errors.append(f"{ctx}.id is invalid: {item_id!r}")
                    elif item_id in seen_ids:
                        errors.append(f"{ctx}.id is duplicated: {item_id!r}")
                    else:
                        seen_ids.add(item_id)

                    title = item.get("title")
                    if not isinstance(title, str) or not title.strip() or len(title) > 128:
                        errors.append(f"{ctx}.title must be a non-empty string <= 128 chars")

                    rel_path = item.get("path")
                    if not is_safe_relative_path(rel_path):
                        errors.append(f"{ctx}.path is unsafe: {rel_path!r}")
                        continue
                    if loader is not None:
                        try:
                            raw = loader(rel_path)
                        except (FileNotFoundError, OSError):
                            errors.append(f"{ctx}.path file missing: {rel_path!r}")
                            continue
                        if family in ("themes", "terminalThemes") and len(raw) > THEME_FILE_MAX_BYTES:
                            errors.append(
                                f"{ctx}.path ({rel_path}) exceeds {THEME_FILE_MAX_BYTES} byte limit ({len(raw)} bytes)"
                            )
                        try:
                            parsed = json.loads(raw.decode("utf-8"))
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            errors.append(f"{ctx}.path ({rel_path}) is not valid JSON: {exc}")
                            continue
                        if family == "themes":
                            errors.extend(validate_app_theme(parsed, rel_path))
                        elif family == "terminalThemes":
                            errors.extend(validate_terminal_theme(parsed, rel_path))
                        elif family == "iconThemes":
                            errors.extend(validate_icon_theme(parsed, rel_path, loader=loader))

            syntaxes = contributes.get("syntaxes", [])
            if not isinstance(syntaxes, list):
                errors.append("contributes.syntaxes must be an array")
            else:
                seen_ids = set()
                seen_scopes: set[str] = set()
                for idx, item in enumerate(syntaxes):
                    ctx = f"contributes.syntaxes[{idx}]"
                    if not isinstance(item, dict):
                        errors.append(f"{ctx} must be an object")
                        continue
                    item_id = item.get("id")
                    if (
                        not isinstance(item_id, str)
                        or not SLUG_RE.match(item_id)
                        or item_id in RESERVED_IDS
                    ):
                        errors.append(f"{ctx}.id is invalid: {item_id!r}")
                    elif item_id in seen_ids:
                        errors.append(f"{ctx}.id is duplicated: {item_id!r}")
                    else:
                        seen_ids.add(item_id)

                    title = item.get("title")
                    if not isinstance(title, str) or not title.strip() or len(title) > 128:
                        errors.append(f"{ctx}.title must be a non-empty string <= 128 chars")

                    scope_name = item.get("scopeName")
                    if not isinstance(scope_name, str) or not GRAMMAR_SCOPE_RE.match(scope_name):
                        errors.append(f"{ctx}.scopeName is invalid: {scope_name!r}")
                    elif scope_name in seen_scopes:
                        errors.append(f"{ctx}.scopeName is duplicated: {scope_name!r}")
                    else:
                        seen_scopes.add(scope_name)

                    rel_path = item.get("path")
                    if not is_safe_relative_path(rel_path):
                        errors.append(f"{ctx}.path is unsafe: {rel_path!r}")
                    elif loader is not None:
                        try:
                            parsed = json.loads(loader(rel_path).decode("utf-8"))
                        except (FileNotFoundError, OSError):
                            errors.append(f"{ctx}.path file missing: {rel_path!r}")
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            errors.append(f"{ctx}.path ({rel_path}) is not valid JSON: {exc}")
                        else:
                            errors.extend(validate_syntax_artifact(parsed, rel_path))

                    config_path = item.get("configuration")
                    if config_path is not None:
                        if not is_safe_relative_path(config_path):
                            errors.append(f"{ctx}.configuration is unsafe: {config_path!r}")
                        elif loader is not None:
                            try:
                                cfg = json.loads(loader(config_path).decode("utf-8"))
                            except (FileNotFoundError, OSError):
                                errors.append(f"{ctx}.configuration file missing: {config_path!r}")
                            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                                errors.append(
                                    f"{ctx}.configuration ({config_path}) is not valid JSON: {exc}"
                                )
                            else:
                                if not isinstance(cfg, dict):
                                    errors.append(
                                        f"{ctx}.configuration ({config_path}) must be a JSON object"
                                    )

                    for match_key in ("extensions", "filenames"):
                        vals = item.get(match_key)
                        if vals is not None:
                            if not isinstance(vals, list) or not all(
                                isinstance(v, str) and v for v in vals
                            ):
                                errors.append(f"{ctx}.{match_key} must be a list of non-empty strings")

            language_packs = contributes.get("languagePacks", [])
            if not isinstance(language_packs, list):
                errors.append("contributes.languagePacks must be an array")
            else:
                seen_locales: set[str] = set()
                for idx, item in enumerate(language_packs):
                    ctx = f"contributes.languagePacks[{idx}]"
                    if not isinstance(item, dict):
                        errors.append(f"{ctx} must be an object")
                        continue
                    locale = item.get("locale")
                    if not isinstance(locale, str) or not LOCALE_RE.match(locale):
                        errors.append(f"{ctx}.locale is invalid: {locale!r}")
                    elif locale.lower() in seen_locales:
                        errors.append(f"{ctx}.locale is duplicated: {locale!r}")
                    else:
                        seen_locales.add(locale.lower())

                    display_name = item.get("displayName")
                    if display_name is not None and (
                        not isinstance(display_name, str)
                        or not display_name.strip()
                        or len(display_name) > 80
                    ):
                        errors.append(f"{ctx}.displayName must be a non-empty string <= 80 chars")

                    rel_path = item.get("path")
                    if not is_safe_relative_path(rel_path):
                        errors.append(f"{ctx}.path is unsafe: {rel_path!r}")
                    elif loader is not None:
                        try:
                            parsed = json.loads(loader(rel_path).decode("utf-8"))
                        except (FileNotFoundError, OSError):
                            errors.append(f"{ctx}.path file missing: {rel_path!r}")
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            errors.append(f"{ctx}.path ({rel_path}) is not valid JSON: {exc}")
                        else:
                            errors.extend(validate_language_pack_artifact(parsed, rel_path))

    return errors


def _validate_catalog_image(
    img: Any,
    ctx: str,
    *,
    loader: FileLoader | None,
    verify_digests: bool,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(img, dict):
        return [f"{ctx} must be an object"]
    required_keys = {"path", "alt", "sha256", "width", "height"}
    for extra in sorted(set(img.keys()) - required_keys):
        errors.append(f"{ctx} has unexpected field {extra!r}")
    for missing in sorted(required_keys - set(img.keys())):
        errors.append(f"{ctx} missing required field {missing!r}")

    path = img.get("path")
    if not is_safe_relative_path(path):
        errors.append(f"{ctx}.path is unsafe: {path!r}")
    alt = img.get("alt")
    if not isinstance(alt, str) or not alt.strip() or len(alt) > 160:
        errors.append(f"{ctx}.alt must be a non-empty string <= 160 chars")
    sha = img.get("sha256")
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        errors.append(f"{ctx}.sha256 must be a 64-char lowercase hex digest")
    for dim in ("width", "height"):
        val = img.get(dim)
        if not _is_exact_int(val) or val < 1 or val > 4096:
            errors.append(f"{ctx}.{dim} must be an integer in 1..4096 (got {val!r})")

    if (
        loader is not None
        and verify_digests
        and is_safe_relative_path(path)
        and isinstance(sha, str)
        and SHA256_RE.match(sha)
    ):
        try:
            raw = loader(path)
        except (FileNotFoundError, OSError):
            errors.append(f"{ctx}.path file missing: {path!r}")
        else:
            actual_sha = hashlib.sha256(raw).hexdigest()
            if actual_sha != sha:
                errors.append(
                    f"{ctx}.sha256 mismatch for {path!r}: catalog={sha}, actual={actual_sha}"
                )
            if path.lower().endswith(".png"):
                try:
                    w, h = png_dimensions(raw)
                except ValueError as exc:
                    errors.append(f"{ctx} ({path}) invalid PNG: {exc}")
                else:
                    if w != img.get("width") or h != img.get("height"):
                        errors.append(
                            f"{ctx} dimensions mismatch for {path!r}: "
                            f"catalog={img.get('width')}x{img.get('height')}, actual={w}x{h}"
                        )
    return errors


def validate_catalog(
    catalog: Any,
    *,
    loader: FileLoader | None = None,
    verify_image_digests: bool = True,
    commit_loader_factory: Callable[[str], FileLoader] | None = None,
) -> list[str]:
    """Validate an Orca v2 plugin catalog document."""
    errors: list[str] = []
    if not isinstance(catalog, dict):
        return ["orca-catalog.json must be a JSON object"]

    if "$schema" in catalog:
        schema_url = catalog["$schema"]
        if (
            not isinstance(schema_url, str)
            or len(schema_url) > 2048
            or not HTTPS_URL_RE.match(schema_url)
        ):
            errors.append(f"$schema must be an https:// URL (got {schema_url!r})")

    if not _is_exact_int(catalog.get("catalogVersion")) or catalog.get("catalogVersion") != 2:
        errors.append("catalogVersion must be integer 2")

    name = catalog.get("name")
    if not isinstance(name, str) or not name.strip() or len(name) > 256:
        errors.append("name must be a non-empty string <= 256 chars")

    owner = catalog.get("owner")
    if not isinstance(owner, str) or len(owner) > 128 or not OWNER_RE.match(owner):
        errors.append(f"owner is invalid: {owner!r}")

    plugins = catalog.get("plugins")
    if not isinstance(plugins, list) or len(plugins) > 2048:
        errors.append("plugins must be an array of at most 2048 entries")
        return errors

    seen_plugin_ids: set[str] = set()
    for p_idx, plugin in enumerate(plugins):
        p_ctx = f"plugins[{p_idx}]"
        if not isinstance(plugin, dict):
            errors.append(f"{p_ctx} must be an object")
            continue

        pid = plugin.get("id")
        if not isinstance(pid, str) or not QUALIFIED_KEY_RE.match(pid):
            errors.append(f"{p_ctx}.id must match '<publisher>.<id>' (got {pid!r})")
        else:
            pub, slug = pid.split(".", 1)
            if len(pub) > 64 or len(slug) > 64 or pub in RESERVED_IDS or slug in RESERVED_IDS:
                errors.append(f"{p_ctx}.id has invalid or reserved segment: {pid!r}")
            if pid in seen_plugin_ids:
                errors.append(f"{p_ctx}.id is duplicated: {pid!r}")
            seen_plugin_ids.add(pid)

        source = plugin.get("source")
        if not isinstance(source, dict):
            errors.append(f"{p_ctx}.source must be an object")
        else:
            if source.get("kind") != "git":
                errors.append(f"{p_ctx}.source.kind must be 'git'")
            url = source.get("url")
            if not isinstance(url, str) or len(url) > 32768 or not GIT_URL_RE.match(url):
                errors.append(f"{p_ctx}.source.url must be an HTTPS or SSH git URL (got {url!r})")
            ref = source.get("ref")
            if not isinstance(ref, str) or not ref.strip() or len(ref) > 4096:
                errors.append(f"{p_ctx}.source.ref must be a non-empty string")
            if "path" in source and not is_safe_relative_path(source["path"]):
                errors.append(f"{p_ctx}.source.path is unsafe: {source['path']!r}")

        if "description" in plugin:
            desc = plugin["description"]
            if not isinstance(desc, str) or not desc.strip() or len(desc) > 4096:
                errors.append(f"{p_ctx}.description must be a non-empty string <= 4096 chars")

        if "categories" in plugin:
            cats = plugin["categories"]
            if not isinstance(cats, list) or len(cats) > MAX_CATEGORIES:
                errors.append(f"{p_ctx}.categories must be an array of at most {MAX_CATEGORIES} slugs")
            else:
                seen_cats: set[str] = set()
                for c_idx, cat in enumerate(cats):
                    if not isinstance(cat, str) or len(cat) > 64 or not SLUG_RE.match(cat):
                        errors.append(f"{p_ctx}.categories[{c_idx}] must be a lowercase slug (got {cat!r})")
                    elif cat in UNSUPPORTED_MARKETPLACE_CATEGORIES:
                        errors.append(f"{p_ctx}.categories[{c_idx}] uses unsupported category {cat!r}")
                    elif cat in seen_cats:
                        errors.append(f"{p_ctx}.categories[{c_idx}] is duplicated: {cat!r}")
                    else:
                        seen_cats.add(cat)

        releases = plugin.get("releases")
        if not isinstance(releases, list) or not (1 <= len(releases) <= MAX_RELEASES):
            errors.append(
                f"{p_ctx}.releases must be an array with 1..{MAX_RELEASES} releases"
            )
            continue

        seen_versions: set[str] = set()
        parsed_versions: list[tuple[int, str, SemVer]] = []
        for r_idx, release in enumerate(releases):
            r_ctx = f"{p_ctx}.releases[{r_idx}]"
            if not isinstance(release, dict):
                errors.append(f"{r_ctx} must be an object")
                continue

            ver = release.get("version")
            if not is_valid_semver(ver):
                errors.append(f"{r_ctx}.version must be a valid SemVer 2.0.0 string (got {ver!r})")
            else:
                if ver in seen_versions:
                    errors.append(f"{r_ctx}.version is duplicated: {ver!r}")
                seen_versions.add(ver)
                parsed_versions.append((r_idx, ver, parse_semver(ver)))

            commit = release.get("commit")
            if not isinstance(commit, str) or not SHA1_RE.match(commit):
                errors.append(f"{r_ctx}.commit must be a 40-char lowercase SHA-1 hex string")

            content_hash = release.get("contentHash")
            if not isinstance(content_hash, str) or not SHA256_RE.match(content_hash):
                errors.append(f"{r_ctx}.contentHash must be a 64-char lowercase SHA-256 hex string")

            execution = release.get("execution")
            if execution not in PLUGIN_EXECUTION_PROFILES:
                errors.append(f"{r_ctx}.execution must be a valid execution profile (got {execution!r})")

            min_orca = release.get("minimumOrca")
            if not isinstance(min_orca, str) or not MIN_ORCA_RE.match(min_orca):
                errors.append(f"{r_ctx}.minimumOrca must match 'x.y.z' (got {min_orca!r})")

            if "name" in release:
                rname = release["name"]
                if not isinstance(rname, str) or not rname.strip() or len(rname) > 128:
                    errors.append(f"{r_ctx}.name must be a non-empty string <= 128 chars")

            for url_field in ("repository", "homepage"):
                if url_field in release:
                    val = release[url_field]
                    if not isinstance(val, str) or len(val) > 2048 or not HTTPS_URL_RE.match(val):
                        errors.append(f"{r_ctx}.{url_field} must be an https:// URL")

            if "types" in release:
                rtypes = release["types"]
                if not isinstance(rtypes, list) or not (1 <= len(rtypes) <= len(PLUGIN_CATALOG_TYPES)):
                    errors.append(f"{r_ctx}.types must be a non-empty array")
                else:
                    seen_t: set[str] = set()
                    for t_idx, rtype in enumerate(rtypes):
                        if rtype not in PLUGIN_CATALOG_TYPES:
                            errors.append(f"{r_ctx}.types[{t_idx}] unknown type {rtype!r}")
                        elif rtype in seen_t:
                            errors.append(f"{r_ctx}.types[{t_idx}] duplicated: {rtype!r}")
                        else:
                            seen_t.add(rtype)
                            req_exec = PLUGIN_CATALOG_TYPE_PROFILE.get(rtype)
                            if (
                                req_exec
                                and execution in EXECUTION_RANK
                                and EXECUTION_RANK[execution] < EXECUTION_RANK[req_exec]
                            ):
                                errors.append(
                                    f"{r_ctx}.types[{t_idx}] {rtype!r} requires execution >= {req_exec!r}"
                                )

            if "contributes" in release:
                contribs = release["contributes"]
                if not isinstance(contribs, list) or len(contribs) > MAX_CONTRIBUTES:
                    errors.append(
                        f"{r_ctx}.contributes must be an array of at most {MAX_CONTRIBUTES} items"
                    )
                else:
                    for c_idx, citem in enumerate(contribs):
                        c_ctx = f"{r_ctx}.contributes[{c_idx}]"
                        if not isinstance(citem, dict):
                            errors.append(f"{c_ctx} must be an object")
                            continue
                        ckind = citem.get("kind")
                        if ckind not in PLUGIN_CONTRIBUTION_POINT_SET:
                            errors.append(f"{c_ctx}.kind is not a valid Orca v2 contribution point: {ckind!r}")
                        cname = citem.get("name")
                        if not isinstance(cname, str) or not cname.strip() or len(cname) > 160:
                            errors.append(f"{c_ctx}.name must be a non-empty string <= 160 chars")
                        if "detail" in citem:
                            cdetail = citem["detail"]
                            if not isinstance(cdetail, str) or not cdetail.strip() or len(cdetail) > 160:
                                errors.append(f"{c_ctx}.detail must be a non-empty string <= 160 chars")

            if "capabilities" in release:
                caps = release["capabilities"]
                if not isinstance(caps, list) or len(caps) > len(PLUGIN_CAPABILITY_KINDS):
                    errors.append(f"{r_ctx}.capabilities must be a list of valid capabilities")
                else:
                    for cap_idx, cap in enumerate(caps):
                        if cap not in PLUGIN_CAPABILITY_KINDS:
                            errors.append(f"{r_ctx}.capabilities[{cap_idx}] unknown capability {cap!r}")

            for ft_field in ("fileTypes", "editorFileTypes"):
                if ft_field in release:
                    fts = release[ft_field]
                    if not isinstance(fts, list) or len(fts) > 32:
                        errors.append(f"{r_ctx}.{ft_field} must be an array of at most 32 extensions")
                    else:
                        for ft_idx, ft in enumerate(fts):
                            if not isinstance(ft, str) or not FILE_TYPE_RE.match(ft):
                                errors.append(f"{r_ctx}.{ft_field}[{ft_idx}] invalid file type {ft!r}")

            if "images" in release:
                images = release["images"]
                if not isinstance(images, dict):
                    errors.append(f"{r_ctx}.images must be an object")
                else:
                    release_loader = loader
                    if (
                        r_idx > 0
                        and commit_loader_factory is not None
                        and isinstance(commit, str)
                        and SHA1_RE.match(commit)
                    ):
                        release_loader = commit_loader_factory(commit)
                    allowed_img_keys = {"icon", "cover", "screenshots"}
                    for extra in sorted(set(images.keys()) - allowed_img_keys):
                        errors.append(f"{r_ctx}.images has unexpected key {extra!r}")
                    for slot in ("icon", "cover"):
                        if slot in images:
                            errors.extend(
                                _validate_catalog_image(
                                    images[slot],
                                    f"{r_ctx}.images.{slot}",
                                    loader=release_loader,
                                    verify_digests=verify_image_digests,
                                )
                            )
                    if "screenshots" in images:
                        shots = images["screenshots"]
                        if not isinstance(shots, list) or len(shots) > MAX_SCREENSHOTS:
                            errors.append(
                                f"{r_ctx}.images.screenshots must be an array of at most {MAX_SCREENSHOTS}"
                            )
                        else:
                            for s_idx, shot in enumerate(shots):
                                errors.extend(
                                    _validate_catalog_image(
                                        shot,
                                        f"{r_ctx}.images.screenshots[{s_idx}]",
                                        loader=release_loader,
                                        verify_digests=verify_image_digests,
                                    )
                                )

        for prev, curr in zip(parsed_versions, parsed_versions[1:], strict=False):
            if prev[2] < curr[2]:
                errors.append(
                    f"{p_ctx}.releases are not sorted by SemVer descending: "
                    f"releases[{prev[0]}]={prev[1]!r} precedes releases[{curr[0]}]={curr[1]!r}"
                )

    return errors


def assert_valid_manifest(
    manifest: Any,
    *,
    loader: FileLoader | None = None,
    expected_version: str | None = None,
) -> None:
    errors = validate_manifest(
        manifest,
        loader=loader,
        expected_version=expected_version,
    )
    if errors:
        raise SchemaValidationError(errors)


def assert_valid_catalog(
    catalog: Any,
    *,
    loader: FileLoader | None = None,
    verify_image_digests: bool = True,
) -> None:
    errors = validate_catalog(
        catalog,
        loader=loader,
        verify_image_digests=verify_image_digests,
    )
    if errors:
        raise SchemaValidationError(errors)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Orca plugin manifest and/or catalog JSON against Orca v2 schemas."
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
        help="Repository root directory for resolving relative asset paths (default: .).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        help="Path to orca-plugin.json to validate on disk.",
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        help="Path to orca-catalog.json to validate on disk.",
    )
    parser.add_argument(
        "--commit",
        help="Git ref/commit whose orca-plugin.json and assets should be validated.",
    )
    parser.add_argument(
        "--expected-version",
        help="Expected SemVer string for manifest validation (e.g. from release tag).",
    )
    parser.add_argument(
        "--no-verify-digests",
        action="store_true",
        help="Skip verifying catalog image file SHA-256 digests against repo-root.",
    )
    args = parser.parse_args()

    if not args.manifest and not args.catalog and not args.commit:
        parser.error("Provide at least one of --manifest, --catalog, or --commit")

    all_errors: list[str] = []

    if args.commit:
        loader = git_commit_loader(args.commit, cwd=args.repo_root)
        try:
            manifest = json.loads(loader("orca-plugin.json").decode("utf-8"))
        except (FileNotFoundError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            all_errors.append(f"Failed to load {args.commit}:orca-plugin.json: {exc}")
        else:
            all_errors.extend(
                validate_manifest(
                    manifest,
                    loader=loader,
                    expected_version=args.expected_version,
                )
            )

    if args.manifest:
        try:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            all_errors.append(f"Failed to load {args.manifest}: {exc}")
        else:
            all_errors.extend(
                validate_manifest(
                    manifest,
                    loader=disk_loader(args.repo_root),
                    expected_version=args.expected_version,
                )
            )

    if args.catalog:
        try:
            catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            all_errors.append(f"Failed to load {args.catalog}: {exc}")
        else:
            has_git = (args.repo_root / ".git").exists()
            all_errors.extend(
                validate_catalog(
                    catalog,
                    loader=disk_loader(args.repo_root),
                    verify_image_digests=not args.no_verify_digests,
                    commit_loader_factory=(
                        (lambda c: git_commit_loader(c, cwd=args.repo_root))
                        if has_git
                        else None
                    ),
                )
            )

    if all_errors:
        print(f"Schema validation failed ({len(all_errors)} error(s)):", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    checked: list[str] = []
    if args.commit:
        checked.append(f"commit={args.commit}")
    if args.manifest:
        checked.append(f"manifest={args.manifest}")
    if args.catalog:
        checked.append(f"catalog={args.catalog}")
    print(f"Schema validation passed ({', '.join(checked)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
