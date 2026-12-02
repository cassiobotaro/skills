# Postmortem: search outage, 2026-10-03

Status: Draft

## Summary

On October 3 search was down for 47 minutes. The root cause was human error.

## Timeline (UTC)

- 09:02 The products index was dropped.
- 09:04 Search started returning empty results.
- 09:21 Support escalated to engineering.
- 09:30 Tom realized he had run the cleanup script against production.
- 09:49 The index was rebuilt and search recovered.

## Root cause

Tom ran `scripts/cleanup_indices.sh` in the wrong terminal. He should have checked which
cluster he was connected to before running it. The alert that would have caught this was
not noticed.

## What went well

Great teamwork across the board.

## Action items

- Be more careful when running scripts in production.
- Improve monitoring.
- Add a confirmation prompt to `scripts/cleanup_indices.sh` when the target is production
  (search team, by 2026-10-17).
