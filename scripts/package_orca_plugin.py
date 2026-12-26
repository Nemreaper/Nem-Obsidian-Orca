#!/usr/bin/env python3
"""Build and verify a clean, deterministic Orca plugin release ZIP from a Git commit."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_orca_catalog import (  # noqa: E402
    ALLOWED_PACKAGE_PREFIXES,
    ALLOWED_PACKAGE_ROOT_FILES,
    assert_valid_manifest,
    collect_required_plugin_files,
    git_commit_loader,
    is_forbidden_package_path,
)

GIT_SUBPROCESS_TIMEOUT_SEC = 60.0


def package_plugin_zip(
    commit: str,
    zip_path: Path,
    *,
    cwd: Path | None = None,
) -> set[str]:
    """Package a Git commit or tag into a deterministic ZIP and verify its contents."""
    resolved_commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{commit}^{{commit}}"],
        cwd=cwd,
        text=True,
        encoding="utf-8",
        timeout=GIT_SUBPROCESS_TIMEOUT_SEC,
    ).strip()
    loader = git_commit_loader(resolved_commit, cwd=cwd)
    manifest = json.loads(loader("orca-plugin.json").decode("utf-8"))
    assert_valid_manifest(manifest, loader=loader)

    required = collect_required_plugin_files(manifest, loader)

    epoch = int(
        subprocess.check_output(
            ["git", "show", "-s", "--format=%ct", resolved_commit],
            cwd=cwd,
            text=True,
            encoding="utf-8",
            timeout=GIT_SUBPROCESS_TIMEOUT_SEC,
        ).strip()
    )
    ts = time.gmtime(max(epoch, 315532800))[:6]

    raw = subprocess.check_output(
        ["git", "ls-tree", "-r", "-z", resolved_commit],
        cwd=cwd,
        timeout=GIT_SUBPROCESS_TIMEOUT_SEC,
    )
    entries: list[tuple[str, str]] = []
    for record in raw.split(b"\x00"):
        if not record:
            continue
        meta, path_bytes = record.split(b"\t", 1)
        _mode, obj_type, oid = meta.decode("ascii").split(" ")
        if obj_type != "blob":
            continue
        rel = path_bytes.decode("utf-8")
        if is_forbidden_package_path(rel):
            continue
        if (
            rel in ALLOWED_PACKAGE_ROOT_FILES
            or rel.startswith(ALLOWED_PACKAGE_PREFIXES)
            or rel in required
        ):
            entries.append((rel, oid))

    entries.sort(key=lambda item: item[0])

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, oid in entries:
            blob = subprocess.check_output(
                ["git", "cat-file", "blob", oid],
                cwd=cwd,
                timeout=GIT_SUBPROCESS_TIMEOUT_SEC,
            )
            info = zipfile.ZipInfo(filename=rel, date_time=ts)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, blob)

    with zipfile.ZipFile(zip_path, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise ValueError(f"Corrupt ZIP member: {bad}")
        names = set(zf.namelist())
        zip_manifest = json.loads(zf.read("orca-plugin.json").decode("utf-8"))
        zip_required = collect_required_plugin_files(
            zip_manifest,
            lambda rel: zf.read(rel),
        )

    missing = sorted(zip_required - names)
    if missing:
        raise ValueError(f"ZIP missing required plugin files: {missing}")

    leaked = sorted(n for n in names if is_forbidden_package_path(n))
    if leaked:
        raise ValueError(f"ZIP contains forbidden files: {leaked}")

    return names


def write_checksums(zip_path: Path, checksums_path: Path) -> str:
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    checksums_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8", newline="\n")
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build and verify a deterministic Orca plugin release ZIP from a Git commit."
    )
    parser.add_argument("--commit", required=True, help="Git commit SHA or ref to package.")
    parser.add_argument("--output", required=True, type=Path, help="Output ZIP file path.")
    parser.add_argument(
        "--checksums",
        type=Path,
        help="Optional SHA256SUMS.txt output path.",
    )
    args = parser.parse_args()

    names = package_plugin_zip(args.commit, args.output)
    if args.checksums:
        write_checksums(args.output, args.checksums)
    print(f"Verified plugin ZIP: {args.output} ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
