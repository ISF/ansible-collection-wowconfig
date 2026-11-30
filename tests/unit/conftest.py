"""Make the collection importable as ansible_collections.wowconfig.client
when running plain pytest from a checkout (ansible-test does this itself)."""

import os
import sys
import tempfile

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _install_path():
    parts = _ROOT.split(os.sep)
    if len(parts) >= 3 and parts[-3] == "ansible_collections":
        return os.sep.join(parts[:-3])
    base = os.path.join(tempfile.gettempdir(), "wowconfig-client-pytest")
    link = os.path.join(base, "ansible_collections", "wowconfig", "client")
    os.makedirs(os.path.dirname(link), exist_ok=True)
    if os.path.islink(link) and os.readlink(link) != _ROOT:
        os.unlink(link)
    if not os.path.lexists(link):
        os.symlink(_ROOT, link)
    return base


sys.path.insert(0, _install_path())
