# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""The wtf_file action plugin's decisions, against a fake target filesystem."""

import hashlib
import posixpath

import pytest

from ansible.errors import AnsibleActionFail

from ansible_collections.wowconfig.client.plugins.action.wtf_file import ActionModule


class FakeTask(object):
    diff = False
    check_mode = False


class Target(ActionModule):
    """ActionModule with the target's stat/slurp/copy replaced by a dict."""

    def __init__(self, files, dirs, check_mode=False):  # pylint: disable=super-init-not-called
        self.files = dict(files)
        self.dirs = set(dirs)
        self.stats = []
        self._windows = False
        self._pathmod = posixpath
        self._task = FakeTask()
        self._task.check_mode = check_mode

    def _stat(self, path, task_vars):
        self.stats.append(path)
        if path in self.files:
            return {"exists": True, "isdir": False, "checksum": hashlib.sha1(self.files[path]).hexdigest()}
        if path in self.dirs:
            return {"exists": True, "isdir": True}
        return {"exists": False}

    def _slurp(self, path, task_vars):
        return self.files[path]

    def _write(self, dest, data, task_vars):
        self.files[dest] = data


def args(**kw):
    out = dict(path="/c/bindings-cache.wtf", format="bindings", mode="merge", cvars={},
               bindings={}, modified_clicks={}, seed_path=None, create=True,
               diff_redact=["(?i)account"])
    out.update(kw)
    return out


def test_create_false_skips_missing_file():
    t = Target({}, ["/c"])
    res = t._apply(args(bindings={"V": "JUMP"}, create=False), {})
    assert res["skipped"] is True and res["changed"] is False and res["created"] is False
    assert "does not exist and create=false" in res["msg"]
    assert t.files == {}
    assert t.stats == ["/c/bindings-cache.wtf"]  # one stat, no parent check


def test_create_false_skips_even_without_parent():
    t = Target({}, [])
    res = t._apply(args(bindings={"V": "JUMP"}, create=False), {})
    assert res["skipped"] is True


def test_create_false_updates_existing_file():
    t = Target({"/c/bindings-cache.wtf": b"bind V NONE\r\n"}, ["/c"])
    res = t._apply(args(bindings={"V": "JUMP"}, create=False), {})
    assert res["changed"] is True and "skipped" not in res
    assert t.files["/c/bindings-cache.wtf"] == b"bind V JUMP\r\n"


def test_create_true_creates_and_seeds():
    t = Target({"/acc/bindings-cache.wtf": b"bind F INTERACTTARGET\r\n"}, ["/c"])
    res = t._apply(args(bindings={"V": "JUMP"}, seed_path="/acc/bindings-cache.wtf"), {})
    assert res["changed"] and res["created"] and res["seeded_from"] == "/acc/bindings-cache.wtf"
    assert t.files["/c/bindings-cache.wtf"] == b"bind F INTERACTTARGET\r\nbind V JUMP\r\n"


def test_missing_parent_fails_when_creating():
    t = Target({}, [])
    with pytest.raises(AnsibleActionFail, match="does not exist"):
        t._apply(args(bindings={"V": "JUMP"}), {})


def test_existing_file_needs_no_parent_stat():
    t = Target({"/c/config-cache.wtf": b'SET a "1"\r\n'}, ["/c"])
    res = t._apply(args(path="/c/config-cache.wtf", format="cvars", cvars={"a": 1}), {})
    assert res["changed"] is False
    assert "/c" not in t.stats


def test_check_mode_writes_nothing():
    t = Target({"/c/config-cache.wtf": b'SET a "1"\r\n'}, ["/c"], check_mode=True)
    res = t._apply(args(path="/c/config-cache.wtf", format="cvars", cvars={"a": 2}, create=False), {})
    assert res["changed"] is True
    assert t.files["/c/config-cache.wtf"] == b'SET a "1"\r\n'
