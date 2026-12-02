#!/usr/bin/env bash
# Build the collection docs site (HTML) with antsibull-docs and Sphinx.
# Usage: scripts/build-docs.sh <output-dir>
# The site lands in <output-dir>/html (entry page: index.html); the Sphinx
# sources go to <output-dir>/src. Needs antsibull-docs, ansible-core, sphinx
# and sphinx-ansible-theme on PATH (pip install antsibull-docs
# sphinx-ansible-theme), and ansible.windows installed; extra collection
# paths can come in ANSIBLE_COLLECTIONS_PATH. Nothing is written to the repo.
set -euo pipefail
[ $# -eq 1 ] || { echo "usage: $0 <output-dir>" >&2; exit 2; }
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)
repo=https://github.com/ISF/ansible-collection-wowconfig
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# The collection, laid out as ansible_collections/isf/wowconfig.
dest="$work/ansible_collections/isf/wowconfig"
mkdir -p "$dest"
(cd "$root" && git ls-files -co --exclude-standard -z) |
  (cd "$root" && xargs -0 tar cf -) | tar xf - -C "$dest"
export ANSIBLE_COLLECTIONS_PATH="$work${ANSIBLE_COLLECTIONS_PATH:+:$ANSIBLE_COLLECTIONS_PATH}:$HOME/.ansible/collections:/usr/share/ansible/collections"

src="$out/src"
rm -rf "$src" "$out/html"
mkdir -p "$src"
antsibull-docs sphinx-init --use-current --squash-hierarchy --fail-on-error \
  --dest-dir "$src" \
  --project isf.wowconfig --copyright "2026, Ivan Sichmann Freitas" \
  --title "isf.wowconfig documentation" --html-short-title isf.wowconfig \
  isf.wowconfig >/dev/null

# Not on Galaxy: point the collection link and install command at GitHub.
sed -i.bak \
  -e "s|^  \* = \"https://galaxy.ansible.com/.*\"|  * = \"$repo\"|" \
  -e "s|^  \* = \"ansible-galaxy collection install {namespace}.{name}\"|  * = \"ansible-galaxy collection install git+$repo.git\"|" \
  "$src/antsibull-docs.cfg"
rm -f "$src/antsibull-docs.cfg.bak"
# No Ansible-project header links or ads.
cat >> "$src/conf.py" <<CONF

html_theme_options = globals().get('html_theme_options', {})
html_theme_options['show_extranav'] = False
html_theme_options['show_rtd_ethical_ads'] = False
html_theme_options['topbar_links'] = {
    'Repository': '$repo',
    'Issues': '$repo/issues',
}
CONF

"$src/build.sh"
mv "$src/build/html" "$out/html"
echo "Docs site: $out/html/index.html"
