#!/usr/bin/env python3
"""Baseline-based, transactional Morphe upstream synchronizer.

The baseline is an upstream commit recorded in .github/upstream-baseline.json.
Only changes made upstream after that baseline are considered. Local-only
customizations are preserved; simultaneous edits are merged with git merge-file
when possible and reported as conflicts otherwise. No network writes are done.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".github" / "upstream-baseline.json"


def git(*args: str, check: bool = True, text: bool = False):
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=check,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=text
    )


def load_config():
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    required = ("upstream_repository", "upstream_branch", "baseline_commit")
    for key in required:
        if not data.get(key):
            raise RuntimeError(f"Missing required baseline setting: {key}")
    if data["upstream_repository"] != "MorpheApp/morphe-patches-template":
        raise RuntimeError("Unexpected upstream repository; refusing to sync.")
    return data


def tree(ref: str):
    result = git("ls-tree", "-rz", "--full-tree", ref)
    entries = {}
    for record in result.stdout.split(b"\0"):
        if not record:
            continue
        meta, raw_path = record.split(b"\t", 1)
        mode, obj_type, sha = meta.decode("ascii").split()
        path = raw_path.decode("utf-8", "surrogateescape")
        if obj_type == "blob":
            entries[path] = {"mode": mode, "sha": sha}
    return entries


def blob(sha: str) -> bytes:
    return git("cat-file", "blob", sha).stdout


def same(a, b):
    if a is None or b is None:
        return a is b
    return a["mode"] == b["mode"] and a["sha"] == b["sha"]


def excluded(path: str, patterns):
    return any(fnmatch.fnmatchcase(path, pattern) for pattern in patterns)


def safe_path(path: str):
    p = pathlib.PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts:
        raise RuntimeError(f"Unsafe path in Git tree: {path!r}")
    return ROOT.joinpath(*p.parts)


def merge_text(path: str, local: bytes, base: bytes, incoming: bytes):
    if b"\0" in local or b"\0" in base or b"\0" in incoming:
        return None
    with tempfile.TemporaryDirectory(prefix="morphe-upstream-") as tmp:
        tmp_path = pathlib.Path(tmp)
        ours = tmp_path / "ours"
        ancestor = tmp_path / "base"
        theirs = tmp_path / "theirs"
        ours.write_bytes(local)
        ancestor.write_bytes(base)
        theirs.write_bytes(incoming)
        proc = subprocess.run(
            ["git", "merge-file", "-p", str(ours), str(ancestor), str(theirs)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )
        if proc.returncode == 0:
            return proc.stdout
        if proc.returncode == 1:
            return None
        raise RuntimeError(
            f"git merge-file failed for {path}: "
            + proc.stderr.decode("utf-8", "replace")
        )


def write_entry(path: str, entry, content: bytes | None):
    target = safe_path(path)
    if entry is None:
        if target.is_symlink() or target.is_file():
            target.unlink()
        elif target.exists():
            raise RuntimeError(f"Refusing to delete non-file path: {path}")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = entry["mode"]
    if mode == "120000":
        if target.exists() or target.is_symlink():
            target.unlink()
        os.symlink((content or b"").decode("utf-8", "surrogateescape"), target)
        return
    if mode not in ("100644", "100755"):
        raise RuntimeError(f"Unsupported Git file mode {mode} for {path}")
    if target.is_symlink():
        target.unlink()
    target.write_bytes(content or b"")
    target.chmod(0o755 if mode == "100755" else 0o644)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("dry-run", "apply"), required=True)
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    cfg = load_config()
    baseline = cfg["baseline_commit"]
    upstream_ref = f"refs/remotes/upstream/{cfg['upstream_branch']}"

    git("cat-file", "-e", f"{baseline}^{{commit}}")
    git("merge-base", "--is-ancestor", baseline, upstream_ref)

    base_tree = tree(baseline)
    local_tree = tree("HEAD")
    upstream_tree = tree(upstream_ref)
    patterns = cfg.get("excluded_paths", [])

    planned = {}
    conflicts = []
    preserved = []
    for path in sorted(set(base_tree) | set(local_tree) | set(upstream_tree)):
        if excluded(path, patterns):
            continue
        base_entry = base_tree.get(path)
        local_entry = local_tree.get(path)
        upstream_entry = upstream_tree.get(path)

        if same(base_entry, upstream_entry):
            continue  # Upstream did not change this path since baseline.
        if same(local_entry, base_entry):
            planned[path] = upstream_entry
            continue  # Only upstream changed.
        if same(local_entry, upstream_entry):
            continue  # Both sides already contain the same result.

        # Handle an unchanged-content file whose only difference is mode.
        if local_entry and upstream_entry and local_entry["sha"] == upstream_entry["sha"]:
            planned[path] = upstream_entry
            continue

        # A path created on both sides after the baseline cannot be merged
        # without a common file ancestor unless the content is identical.
        if base_entry is None:
            conflicts.append(path)
            continue

        # Local deletion vs upstream modification (or vice versa).
        if local_entry is None or upstream_entry is None:
            conflicts.append(path)
            continue

        merged = merge_text(
            path, blob(local_entry["sha"]), blob(base_entry["sha"]),
            blob(upstream_entry["sha"])
        )
        if merged is None:
            conflicts.append(path)
        else:
            planned[path] = {
                "mode": upstream_entry["mode"],
                "content": merged,
            }

    report = {
        "mode": args.mode,
        "upstream": cfg["upstream_repository"] + ":" + cfg["upstream_branch"],
        "baseline_commit": baseline,
        "upstream_commit": git("rev-parse", upstream_ref, text=True).stdout.strip(),
        "changed_files": sorted(planned),
        "conflicts": sorted(conflicts),
        "excluded_patterns": patterns,
        "status": "conflict" if conflicts else ("changes" if planned else "no-change"),
    }

    if conflicts:
        report["safety"] = "No files were changed because at least one conflict was found."
    elif args.mode == "apply" and not conflicts:
        # Apply only after the entire plan has passed conflict detection.
        for path, entry in planned.items():
            if entry is None:
                write_entry(path, None, None)
            elif "content" in entry:
                write_entry(path, entry, entry["content"])
            else:
                write_entry(path, entry, blob(entry["sha"]))
        if cfg["baseline_commit"] != report["upstream_commit"]:
            cfg["baseline_commit"] = report["upstream_commit"]
            cfg["baseline_established_at"] = __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ).isoformat()
            CONFIG.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
            report["baseline_advanced"] = True
        else:
            report["baseline_advanced"] = False
    else:
        report["baseline_advanced"] = False

    rendered = json.dumps(report, indent=2)
    print(rendered)
    if args.report:
        pathlib.Path(args.report).write_text(rendered + "\n", encoding="utf-8")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write("# Baseline-based Upstream Sync\n\n")
            out.write(f"- Status: **{report['status']}**\n")
            out.write(f"- Baseline: `{baseline}`\n")
            out.write(f"- Upstream HEAD: `{report['upstream_commit']}`\n")
            out.write(f"- Planned files: **{len(planned)}**\n")
            out.write(f"- Conflicts: **{len(conflicts)}**\n")
            if planned:
                out.write("\n## Changed files\n")
                out.writelines(f"- `{p}`\n" for p in sorted(planned))
            if conflicts:
                out.write("\n## Conflicting files (manual review required)\n")
                out.writelines(f"- `{p}`\n" for p in sorted(conflicts))
            out.write("\nNo force-push or automatic merge is performed.\n")

    if conflicts:
        print("::warning::Upstream sync has conflicts; no changes were applied.")
    elif planned:
        print(f"::notice::Planned {len(planned)} upstream file change(s).")
    else:
        print("::notice::No upstream changes since the recorded baseline.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"::error::{exc}", file=sys.stderr)
        raise
