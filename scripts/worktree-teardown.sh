#!/bin/sh
# Remove this worktree's Compose project (containers, database volume, and
# images) before the worktree itself is removed. Refuses the primary checkout,
# where the same command would delete the dev database.
set -eu
cd "$(git rev-parse --show-toplevel)"
if [ "$(git rev-parse --absolute-git-dir)" = \
    "$(git rev-parse --path-format=absolute --git-common-dir)" ]; then
    echo "worktree-teardown: this is the primary checkout; nothing removed." >&2
    exit 1
fi
docker compose --profile test down --volumes --rmi local
