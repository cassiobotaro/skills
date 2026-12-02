# How to restore a directory

This guide restores a snapshot that `stash push` uploaded, into a directory on your machine.

## Before you start

You need the name of the bucket in `STASH_BUCKET` or in the config file, and credentials
that can read the bucket.

## Steps

1. List the snapshots:

   ```bash
   stash list
   ```

   stash prints one line per snapshot, oldest first, with its name and the time the upload
   finished:

   ```text
   20261104T020000Z  2026-11-04 02:03
   20261105T020000Z  2026-11-05 02:02
   ```

2. Restore the snapshot you chose into a directory:

   ```bash
   stash restore 20261105T020000Z ~/restored
   ```

   To restore the newest snapshot, write `latest` in place of the name. stash creates
   `~/restored` when it does not exist.

3. If stash stops with `already exist`, the directory holds files that the snapshot also
   holds, and stash has downloaded nothing. Choose another directory, or run the command
   again with `--force` to overwrite those files:

   ```bash
   stash restore --force 20261105T020000Z ~/restored
   ```
