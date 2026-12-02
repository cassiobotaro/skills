"""Snapshots in the bucket: one key prefix per snapshot, with a manifest written last."""
from __future__ import annotations

import fnmatch
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings, StashError

MANIFEST = "manifest.json"


@dataclass
class Snapshot:
    name: str
    created: datetime


def _client(settings: Settings):
    import boto3  # imported late so that `stash --help` answers without it

    return boto3.client("s3", endpoint_url=settings.endpoint)


def list_snapshots(settings: Settings) -> list[Snapshot]:
    """Every snapshot that has a manifest, oldest first."""
    found = []
    pages = _client(settings).get_paginator("list_objects_v2")
    for page in pages.paginate(Bucket=settings.bucket, Prefix=settings.prefix + "/"):
        for obj in page.get("Contents", []):
            if obj["Key"].endswith("/" + MANIFEST):
                found.append(Snapshot(obj["Key"].split("/")[-2], obj["LastModified"]))
    return sorted(found, key=lambda s: s.created)


def push(settings: Settings, directory: Path, name: str | None, exclude: list[str], verbose: bool) -> Snapshot:
    if not directory.is_dir():
        raise StashError(f"not a directory: {directory}")
    name = name or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    client = _client(settings)
    files = []
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        rel = path.relative_to(directory).as_posix()
        if any(fnmatch.fnmatch(rel, pattern) for pattern in exclude):
            continue
        try:
            client.upload_file(str(path), settings.bucket, f"{settings.prefix}/{name}/files/{rel}")
        except PermissionError:
            print(f"stash: skipped {rel}: permission denied", file=sys.stderr)
            continue
        files.append(rel)
        if verbose:
            print(rel)
    # The manifest goes last: a prefix without one is an interrupted push, and list ignores it.
    client.put_object(
        Bucket=settings.bucket,
        Key=f"{settings.prefix}/{name}/{MANIFEST}",
        Body=json.dumps({"files": files}).encode(),
    )
    return Snapshot(name, datetime.now(timezone.utc))


def restore(settings: Settings, name: str, directory: Path, force: bool, verbose: bool) -> None:
    client = _client(settings)
    if name == "latest":
        snapshots = list_snapshots(settings)
        if not snapshots:
            raise StashError("no snapshot to restore")
        name = snapshots[-1].name
    try:
        manifest = client.get_object(Bucket=settings.bucket, Key=f"{settings.prefix}/{name}/{MANIFEST}")
    except client.exceptions.NoSuchKey:
        raise StashError(f"no such snapshot: {name}") from None
    files = json.loads(manifest["Body"].read())["files"]
    directory.mkdir(parents=True, exist_ok=True)
    if not force:
        existing = [rel for rel in files if (directory / rel).exists()]
        if existing:
            raise StashError(
                f"{len(existing)} file(s) already exist in {directory}, the first is {existing[0]}; "
                "pass --force to overwrite"
            )
    for rel in files:
        target = directory / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        client.download_file(settings.bucket, f"{settings.prefix}/{name}/files/{rel}", str(target))
        if verbose:
            print(rel)


def delete(settings: Settings, name: str) -> None:
    client = _client(settings)
    pages = client.get_paginator("list_objects_v2")
    for page in pages.paginate(Bucket=settings.bucket, Prefix=f"{settings.prefix}/{name}/"):
        keys = [{"Key": obj["Key"]} for obj in page.get("Contents", [])]
        if keys:
            client.delete_objects(Bucket=settings.bucket, Delete={"Objects": keys})
