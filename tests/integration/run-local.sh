#!/usr/bin/env bash
# Run the integration targets against localhost with ansible-playbook, without
# ansible-test. Only touches a temporary directory. Needs ansible.windows
# installed (the role references its modules even on POSIX targets).
# Usage: tests/integration/run-local.sh [target ...]   (default: all)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/ansible_collections/wowconfig"
ln -s "$root" "$work/ansible_collections/wowconfig/client"
printf '[defaults]\ninterpreter_python = auto_silent\n' > "$work/ansible.cfg"
cat > "$work/play.yml" <<'PLAY'
- hosts: localhost
  connection: local
  gather_facts: false
  tasks:
    - ansible.builtin.include_role:
        name: "{{ target }}"
PLAY
targets=("$@")
if [ ${#targets[@]} -eq 0 ]; then
  for d in "$here"/targets/*/; do targets+=("$(basename "$d")"); done
fi
for t in "${targets[@]}"; do
  echo "== $t"
  ANSIBLE_CONFIG="$work/ansible.cfg" \
    ANSIBLE_COLLECTIONS_PATH="$work:${ANSIBLE_COLLECTIONS_PATH:-$HOME/.ansible/collections:/usr/share/ansible/collections}" \
    ANSIBLE_ROLES_PATH="$here/targets" \
    ansible-playbook -i localhost, "$work/play.yml" -e "target=$t"
done
