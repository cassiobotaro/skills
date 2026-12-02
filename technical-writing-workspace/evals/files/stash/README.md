# stash

stash copies a directory to an S3-compatible bucket as a snapshot, and restores a snapshot
into a directory.

## Install

From a checkout of this repository:

```bash
pip install .
```

## Use

```bash
export STASH_BUCKET=my-backups
stash push ~/photos
stash list
stash restore latest ~/photos-restored
```

stash reads the name of the bucket from `STASH_BUCKET`, or from the `bucket` key of its
config file.

## Documentation

- [How to restore a directory](docs/restore-a-directory.md)

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version.
