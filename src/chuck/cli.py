"""Chuck CLI — command-line interface wrapping the library."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import List, Optional


def _find_root() -> Path:
    """Walk up from cwd looking for .chuck/ or use cwd."""
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        if (parent / ".chuck").exists():
            return parent
    return cwd


def _get_chuck(root: Optional[Path] = None):
    from .core import Chuck
    r = root or _find_root()
    if not (r / ".chuck").exists():
        print(f"No .chuck/ directory found. Run: chuck init", file=sys.stderr)
        sys.exit(1)
    return Chuck(r)


def _print_result(result, output_file: Optional[str] = None):
    """Print string or list of strings (chunks) to stdout or file."""
    if isinstance(result, list):
        output = "\n\n---\n\n".join(result)
    else:
        output = result

    if output_file:
        Path(output_file).write_text(output, encoding="utf-8")
        print(f"Written to {output_file}")
    else:
        print(output)


# ─── Command handlers ─────────────────────────────────────────────────────────

def cmd_init(args):
    from .core import Chuck
    path = args.path or "."
    Chuck.init(path)
    print(f"Initialized .chuck/ in {Path(path).resolve()}")


def cmd_add(args):
    c = _get_chuck()
    ignore = args.ignore.split(",") if args.ignore else []
    c.context(args.name, args.paths, ignore=ignore)
    print(f"Context '{args.name}' defined with {len(args.paths)} path pattern(s).")


def cmd_snap(args):
    c = _get_chuck()
    snap = c.snapshot(args.name)
    print(f"Snapshot taken for '{args.name}': {snap.file_count} files, {snap.total_tokens:,} tokens")
    print(f"Timestamp: {snap.timestamp}")


def cmd_diff(args):
    c = _get_chuck()
    diff = c.diff(args.name)

    if args.json:
        data = {
            "context": diff.context_name,
            "from": diff.from_timestamp,
            "to": diff.to_timestamp,
            "has_changes": diff.has_changes,
            "added": [{"path": f.path, "tokens": f.new_tokens} for f in diff.added],
            "removed": [{"path": f.path, "tokens": f.old_tokens} for f in diff.removed],
            "modified": [
                {"path": f.path, "old_tokens": f.old_tokens, "new_tokens": f.new_tokens}
                for f in diff.modified
            ],
        }
        print(json.dumps(data, indent=2))
        return

    if not diff.has_changes:
        print(f"No changes in '{diff.context_name}' since last snapshot.")
        return

    print(f"Diff for '{diff.context_name}'")
    print(f"From: {diff.from_timestamp or 'initial'}")
    print(f"  To: {diff.to_timestamp}")
    print()

    if diff.added:
        print(f"Added ({len(diff.added)}):")
        for f in diff.added:
            print(f"  + {f.path} ({f.new_tokens} tokens)")

    if diff.removed:
        print(f"Removed ({len(diff.removed)}):")
        for f in diff.removed:
            print(f"  - {f.path} ({f.old_tokens} tokens)")

    if diff.modified:
        print(f"Modified ({len(diff.modified)}):")
        for f in diff.modified:
            delta = f.tokens_delta()
            sign = "+" if delta >= 0 else ""
            print(f"  ~ {f.path} ({sign}{delta} tokens)")

    print()
    delta = diff.tokens_changed
    sign = "+" if delta >= 0 else ""
    print(f"Total token delta: {sign}{delta}")


def cmd_digest(args):
    c = _get_chuck()
    result = c.digest(
        args.name,
        token_budget=args.budget,
        format=args.format,
    )
    _print_result(result, args.output)


def cmd_diff_digest(args):
    c = _get_chuck()
    result = c.diff_digest(
        args.name,
        token_budget=args.budget,
        format=args.format,
    )
    _print_result(result, args.output)


def cmd_status(args):
    c = _get_chuck()
    name = getattr(args, "name", None)
    status = c.status(name)

    if name:
        status = {name: status}

    for ctx_name, info in status.items():
        print(f"\nContext: {ctx_name}")
        print(f"  Paths:     {', '.join(info['paths'])}")
        print(f"  Files:     {info['file_count']}")
        print(f"  Tokens:    {info['total_tokens']:,}")
        print(f"  Snapshots: {info['snapshot_count']}")
        print(f"  Last snap: {info['last_snapshot'] or 'never'}")
        if info["files_changed_since_snapshot"] is not None:
            print(f"  Changed:   {info['files_changed_since_snapshot']} files since snapshot")


def cmd_ls(args):
    c = _get_chuck()
    contexts = c.contexts()
    if not contexts:
        print("No contexts defined. Use: chuck add <name> <paths...>")
        return
    for name in contexts:
        print(name)


def cmd_reset(args):
    c = _get_chuck()
    c.reset(args.name)
    if args.name:
        print(f"Reset snapshots for context '{args.name}'.")
    else:
        print("Reset snapshots for all contexts.")


def cmd_docs(args):
    c = _get_chuck()
    paths = c.docs(args.name)
    print(f"Generated:")
    print(f"  {paths['chuck_md']}")
    print(f"  {paths['agents_md']}")


# ─── Argument parser ──────────────────────────────────────────────────────────

def build_parser():
    import argparse

    parser = argparse.ArgumentParser(
        prog="chuck",
        description="Chuck — context pre-processor for agents and humans.",
    )
    parser.add_argument("--version", action="version", version=f"chuck 1.0.0")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.required = True

    # init
    p_init = sub.add_parser("init", help="Initialize .chuck/ in a directory")
    p_init.add_argument("path", nargs="?", default=".", help="Directory to initialize (default: .)")
    p_init.set_defaults(func=cmd_init)

    # add
    p_add = sub.add_parser("add", help="Define a context")
    p_add.add_argument("name", help="Context name")
    p_add.add_argument("paths", nargs="+", help="File paths or glob patterns")
    p_add.add_argument("--ignore", help="Comma-separated ignore patterns")
    p_add.set_defaults(func=cmd_add)

    # snap
    p_snap = sub.add_parser("snap", help="Take a snapshot of a context")
    p_snap.add_argument("name", help="Context name")
    p_snap.set_defaults(func=cmd_snap)

    # diff
    p_diff = sub.add_parser("diff", help="Show what changed since last snapshot")
    p_diff.add_argument("name", help="Context name")
    p_diff.add_argument("--json", action="store_true", help="Output as JSON")
    p_diff.set_defaults(func=cmd_diff)

    # digest
    p_digest = sub.add_parser("digest", help="Output full context digest")
    p_digest.add_argument("name", help="Context name")
    p_digest.add_argument("--budget", type=int, default=None, help="Token budget per chunk")
    p_digest.add_argument(
        "--format", choices=["markdown", "xml", "json"], default="markdown",
        help="Output format (default: markdown)"
    )
    p_digest.add_argument("--output", "-o", default=None, help="Write to file instead of stdout")
    p_digest.set_defaults(func=cmd_digest)

    # diff-digest
    p_dd = sub.add_parser("diff-digest", help="Output digest of changes only")
    p_dd.add_argument("name", help="Context name")
    p_dd.add_argument("--budget", type=int, default=None, help="Token budget per chunk")
    p_dd.add_argument(
        "--format", choices=["markdown", "xml", "json"], default="markdown",
        help="Output format (default: markdown)"
    )
    p_dd.add_argument("--output", "-o", default=None, help="Write to file instead of stdout")
    p_dd.set_defaults(func=cmd_diff_digest)

    # status
    p_status = sub.add_parser("status", help="Show context metadata")
    p_status.add_argument("name", nargs="?", default=None, help="Context name (omit for all)")
    p_status.set_defaults(func=cmd_status)

    # ls
    p_ls = sub.add_parser("ls", help="List all contexts")
    p_ls.set_defaults(func=cmd_ls)

    # reset
    p_reset = sub.add_parser("reset", help="Clear a context's snapshot history")
    p_reset.add_argument("name", nargs="?", default=None, help="Context name (omit for all)")
    p_reset.set_defaults(func=cmd_reset)

    # docs
    p_docs = sub.add_parser("docs", help="Generate CHUCK.md and AGENTS.md")
    p_docs.add_argument("name", help="Context name")
    p_docs.set_defaults(func=cmd_docs)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        sys.exit(130)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
