"""Settings: the config file, then the environment on top of it."""
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "stash" / "config.toml"


class StashError(Exception):
    """An error the CLI prints on stderr before it exits with status 1."""


@dataclass
class Settings:
    bucket: str
    endpoint: str | None = None
    prefix: str = "snapshots"


def load(path: Path | None = None) -> Settings:
    path = path or CONFIG_PATH
    data = {}
    if path.exists():
        with path.open("rb") as f:
            data = tomllib.load(f)
    elif path != CONFIG_PATH:
        raise StashError(f"config file not found: {path}")
    bucket = os.environ.get("STASH_BUCKET") or data.get("bucket")
    if not bucket:
        raise StashError("no bucket configured: set `bucket` in the config file or STASH_BUCKET")
    return Settings(
        bucket=bucket,
        endpoint=os.environ.get("STASH_ENDPOINT") or data.get("endpoint"),
        prefix=data.get("prefix", "snapshots"),
    )
