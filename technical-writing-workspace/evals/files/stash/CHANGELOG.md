# Changelog

What changed in each version of stash, newest first.

## 1.4.0

### Added

- `stash restore` accepts `latest` in place of a snapshot name and restores the newest snapshot. (#205)
- `stash list --json` prints the snapshots as a JSON array, for scripts. (#201)

### Fixed

- `stash push` skips a file it has no permission to read and names it on stderr. Before, it stopped at the first such file and left the snapshot incomplete. (#207)

## 1.3.1

### Fixed

- `stash restore` creates the target directory when it does not exist. (#196)

## 1.3.0

### Changed

- `stash prune` asks for confirmation before it deletes anything. Pass `--yes` to skip the question, for example in a cron job. (#188)

### Fixed

- `stash list` ignores a snapshot whose upload was interrupted. (#190)
