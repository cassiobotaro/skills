"""The command line: one function per command."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import store
from .config import Settings, StashError, load


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stash", description="Copy a directory to an S3-compatible bucket, and get it back."
    )
    parser.add_argument("--config", type=Path, metavar="PATH", help="config file (default: ~/.stashrc)")
    parser.add_argument("-v", "--verbose", action="store_true", help="print each file or snapshot as stash handles it")
    commands = parser.add_subparsers(dest="command", required=True)

    push = commands.add_parser("push", help="upload a directory as a new snapshot")
    push.add_argument("directory", type=Path)
    push.add_argument("--exclude", action="append", default=[], metavar="PATTERN", help="skip files that match PATTERN")
    push.add_argument("--name", help="name of the snapshot")

    list_ = commands.add_parser("list", help="list the snapshots")
    list_.add_argument("--json", action="store_true", help="print JSON")

    restore = commands.add_parser("restore", help="download a snapshot into a directory")
    restore.add_argument("snapshot")
    restore.add_argument("directory", type=Path)
    restore.add_argument("--force", action="store_true", help="overwrite files that already exist")

    prune = commands.add_parser("prune", help="delete old snapshots")
    prune.add_argument("--keep", type=int, default=30, metavar="N", help="how much to keep (default: 30)")
    prune.add_argument("--yes", action="store_true", help="do not ask for confirmation")
    prune.add_argument("--dry-run", action="store_true", help="print what prune would delete, and delete nothing")
    return parser


def cmd_push(args: argparse.Namespace, settings: Settings) -> None:
    snapshot = store.push(settings, args.directory, args.name, args.exclude, args.verbose)
    print(snapshot.name)


def cmd_list(args: argparse.Namespace, settings: Settings) -> None:
    snapshots = store.list_snapshots(settings)
    if args.json:
        print(json.dumps([{"name": s.name, "created": s.created.isoformat()} for s in snapshots]))
        return
    width = max((len(s.name) for s in snapshots), default=0)
    for s in snapshots:
        print(f"{s.name:<{width}}  {s.created:%Y-%m-%d %H:%M}")


def cmd_restore(args: argparse.Namespace, settings: Settings) -> None:
    store.restore(settings, args.snapshot, args.directory, args.force, args.verbose)


def cmd_prune(args: argparse.Namespace, settings: Settings) -> None:
    cutoff = datetime.now(timezone.utc) - timedelta(days=args.keep)
    old = [s for s in store.list_snapshots(settings) if s.created < cutoff]
    if args.dry_run:
        for s in old:
            print(s.name)
        return
    if not old:
        return
    if not args.yes:
        answer = input(f"Delete {len(old)} snapshot(s)? [y/N] ")
        if answer.strip().lower() != "y":
            return
    for s in old:
        store.delete(settings, s.name)
        if args.verbose:
            print(f"deleted {s.name}")


COMMANDS = {"push": cmd_push, "list": cmd_list, "restore": cmd_restore, "prune": cmd_prune}


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.command](args, load(args.config))
    except StashError as error:
        print(f"stash: {error}", file=sys.stderr)
        return 1
    return 0
