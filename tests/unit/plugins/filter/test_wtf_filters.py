# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import base64

import pytest

from ansible.errors import AnsibleFilterError

from ansible_collections.wowconfig.client.plugins.filter.wtf import FilterModule

F = FilterModule().filters()


def test_cvars_text_and_b64():
    data = b'SET a "1"\r\nSET B "x y"\r\n'
    assert F["wtf_cvars"](data.decode()) == {"a": "1", "B": "x y"}
    assert F["wtf_cvars"](base64.b64encode(data).decode(), True) == {"a": "1", "B": "x y"}


def test_bindings_b64():
    data = b"bind CTRL-1 A\r\nmodifiedclick NONE SELFCAST\r\n"
    assert F["wtf_bindings"](base64.b64encode(data).decode(), b64=True) == {
        "bindings": {"CTRL-1": "A"}, "modified_clicks": {"SELFCAST": "NONE"}}


def test_bad_b64():
    with pytest.raises(AnsibleFilterError):
        F["wtf_cvars"]("not base64!", True)
