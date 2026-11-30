#!/usr/bin/env bash
# ansible-test sanity from a copy at .../ansible_collections/wowconfig/client
# (ansible-test requires that layout). Extra args go to ansible-test.
# Usage: tests/sanity/run.sh [--test <name>] ...   default: --venv
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
dest="$work/ansible_collections/wowconfig/client"
mkdir -p "$dest"
# Tracked + new (not ignored) files, like a git checkout would have.
(cd "$root" && git ls-files -co --exclude-standard -z) |
  (cd "$root" && xargs -0 tar cf -) | tar xf - -C "$dest"
cd "$dest"
git init -q && git add -A
args=("$@")
[ ${#args[@]} -eq 0 ] && args=(--venv)
ansible-test sanity "${args[@]}"
