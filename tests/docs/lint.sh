#!/usr/bin/env bash
# Lint the collection docs (plugin/module/role docs, docs/docsite/) with
# antsibull-docs, from a copy at .../ansible_collections/isf/wowconfig
# (the layout antsibull-docs needs, like tests/sanity/run.sh).
# Needs antsibull-docs and ansible-core on PATH, and ansible.windows
# installed (ansible-galaxy collection install ansible.windows); extra
# collection paths can come in ANSIBLE_COLLECTIONS_PATH.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
dest="$work/ansible_collections/isf/wowconfig"
mkdir -p "$dest"
(cd "$root" && git ls-files -co --exclude-standard -z) |
  (cd "$root" && xargs -0 tar cf -) | tar xf - -C "$dest"
cd "$dest"
# This copy first, so an installed copy cannot shadow it.
export ANSIBLE_COLLECTIONS_PATH="$work${ANSIBLE_COLLECTIONS_PATH:+:$ANSIBLE_COLLECTIONS_PATH}:$HOME/.ansible/collections:/usr/share/ansible/collections"
antsibull-docs lint-collection-docs --plugin-docs . "$@"
