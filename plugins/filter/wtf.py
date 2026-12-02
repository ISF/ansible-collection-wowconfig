# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Filters that read WTF files into data, e.g. to export a character's
current bindings as inventory YAML (see examples/export.yml and
examples/export_all.yml)."""

import base64

from ansible.errors import AnsibleFilterError
from ansible.module_utils.common.text.converters import to_bytes

from ansible_collections.wowconfig.client.plugins.plugin_utils import wtf


def _data(content, b64):
    if b64:
        try:
            return base64.b64decode(content)
        except Exception as e:
            raise AnsibleFilterError("not valid base64: %s" % e)
    return to_bytes(content, errors="surrogate_or_strict")


def wtf_cvars(content, b64=False):
    return wtf.parse_cvars(_data(content, b64))


def wtf_bindings(content, b64=False):
    return wtf.parse_bindings(_data(content, b64))


def wtf_drop_state(cvars, patterns=None, extra=None):
    try:
        return wtf.drop_state(cvars, patterns, extra)
    except wtf.WTFError as e:
        raise AnsibleFilterError(str(e))


def wtf_common(dicts):
    try:
        return wtf.common_entries(dicts)
    except wtf.WTFError as e:
        raise AnsibleFilterError(str(e))


class FilterModule(object):
    def filters(self):
        return {
            "wtf_cvars": wtf_cvars,
            "wtf_bindings": wtf_bindings,
            "wtf_drop_state": wtf_drop_state,
            "wtf_common": wtf_common,
        }
