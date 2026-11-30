# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

import os

import pytest

from ansible_collections.wowconfig.client.plugins.plugin_utils import wtf

FIXTURES = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures")


def fixture(name):
    with open(os.path.join(FIXTURES, name), "rb") as f:
        return f.read()


# Synthetic files in the format a live client writes (see fixtures/generate.py).
CHAR_BINDINGS = fixture("character-bindings-cache.wtf")
ACCOUNT_BINDINGS = fixture("account-bindings-cache.wtf")
CHAR_CONFIG = fixture("character-config-cache.wtf")
ACCOUNT_CONFIG = fixture("account-config-cache.wtf")
REAL_FILES = [CHAR_BINDINGS, ACCOUNT_BINDINGS, CHAR_CONFIG, ACCOUNT_CONFIG]


# -- lines ---------------------------------------------------------------------

def test_real_files_are_crlf_without_bom():
    for data in REAL_FILES:
        assert data.endswith(b"\r\n")
        assert not data.startswith(b"\xef\xbb\xbf")
        assert wtf.detect_newline(data) == wtf.CRLF


def test_split_join_roundtrip_real_files():
    for data in REAL_FILES:
        assert wtf.join_lines(wtf.split_lines(data), wtf.detect_newline(data)) == data


def test_newline_detection():
    assert wtf.detect_newline(b"") == wtf.CRLF
    assert wtf.detect_newline(b"a\nb\n") == wtf.LF
    assert wtf.detect_newline(b"a\r\nb\r\n") == wtf.CRLF


def test_lf_file_stays_lf():
    out, dummy = wtf.merge_cvars(b'SET a "1"\n', {"b": 2})
    assert out == b'SET a "1"\nSET b "2"\n'


def test_empty_file_gets_crlf():
    out, changes = wtf.merge_cvars(b"", {"a": 1})
    assert out == b'SET a "1"\r\n'
    assert changes["added"] == ["SET a"]


# -- no-op merges are byte-identical (idempotence) ------------------------------

@pytest.mark.parametrize("data", [CHAR_CONFIG, ACCOUNT_CONFIG])
def test_empty_cvar_merge_is_identity(data):
    out, changes = wtf.merge_cvars(data, {})
    assert out == data
    assert changes == {"added": [], "updated": [], "removed": []}


@pytest.mark.parametrize("data", [CHAR_BINDINGS, ACCOUNT_BINDINGS])
def test_empty_binding_merge_is_identity(data):
    out, changes = wtf.merge_bindings(data, {}, {})
    assert out == data
    assert not any(changes.values())


def test_merge_with_current_values_is_identity():
    parsed = wtf.parse_bindings(CHAR_BINDINGS)
    out, changes = wtf.merge_bindings(CHAR_BINDINGS, parsed["bindings"], parsed["modified_clicks"])
    assert out == CHAR_BINDINGS
    assert not any(changes.values())
    out, changes = wtf.merge_bindings(CHAR_BINDINGS, parsed["bindings"], parsed["modified_clicks"],
                                      mode="replace")
    assert out == CHAR_BINDINGS
    assert not any(changes.values())


def test_second_merge_is_noop():
    managed = {"cameraView": 2, "newCVar": "x", "cameraSavedPitch": None}
    once, c1 = wtf.merge_cvars(CHAR_CONFIG, managed)
    twice, c2 = wtf.merge_cvars(once, managed)
    assert once == twice
    assert any(c1.values()) and not any(c2.values())


# -- cvars -----------------------------------------------------------------------

def test_cvar_control_bytes_preserved():
    assert b"\x02" in CHAR_CONFIG
    out, dummy = wtf.merge_cvars(CHAR_CONFIG, {"showQuestLevel": 0})
    closed = [l for l in wtf.split_lines(CHAR_CONFIG) if l.startswith(b"SET closedInfoFrames ")]
    assert closed and closed[0] in wtf.split_lines(out)


def test_cvar_update_in_place_and_append():
    data = b'SET a "1"\r\nSET b "2"\r\nSET c "3"\r\n'
    out, changes = wtf.merge_cvars(data, {"b": "20", "d": 4})
    assert out == b'SET a "1"\r\nSET b "20"\r\nSET c "3"\r\nSET d "4"\r\n'
    assert changes == {"added": ["SET d"], "updated": ["SET b"], "removed": []}


def test_cvar_names_case_insensitive_keep_file_spelling():
    data = b'SET SoftTargetInteract "1"\r\n'
    out, changes = wtf.merge_cvars(data, {"softTargetInteract": 3})
    assert out == b'SET SoftTargetInteract "3"\r\n'
    assert changes["updated"] == ["SET SoftTargetInteract"]


def test_cvar_null_removes():
    out, changes = wtf.merge_cvars(b'SET a "1"\r\nSET b "2"\r\n', {"a": None, "zz": None})
    assert out == b'SET b "2"\r\n'
    assert changes["removed"] == ["SET a"]


def test_cvar_value_types():
    out, dummy = wtf.merge_cvars(b"", {"t": True, "f": False, "i": 7, "x": 1.5, "s": "v21"})
    assert out == b'SET t "1"\r\nSET f "0"\r\nSET i "7"\r\nSET x "1.5"\r\nSET s "v21"\r\n'


def test_cvar_unicode_value_is_utf8():
    out, dummy = wtf.merge_cvars(b"", {"name": "Zoë"})
    assert out == 'SET name "Zoë"\r\n'.encode("utf-8")


@pytest.mark.parametrize("bad", ['a"b', "a\nb", "a\rb"])
def test_cvar_rejects_unstorable_values(bad):
    with pytest.raises(wtf.WTFError):
        wtf.merge_cvars(b"", {"a": bad})


@pytest.mark.parametrize("bad", ["", "a b", 'a"'])
def test_cvar_rejects_bad_names(bad):
    with pytest.raises(wtf.WTFError):
        wtf.merge_cvars(b"", {bad: 1})


def test_cvar_duplicate_names_rejected():
    with pytest.raises(wtf.WTFError):
        wtf.merge_cvars(b"", {"cameraView": 1, "CAMERAVIEW": 2})


def test_cvar_duplicate_lines_collapsed():
    out, changes = wtf.merge_cvars(b'SET a "1"\r\nSET A "2"\r\n', {"a": 1})
    assert out == b'SET a "1"\r\n'
    assert changes["removed"] == ["SET A (duplicate)"]


def test_cvar_replace_drops_unmanaged_keeps_unknown_lines():
    data = b'# comment\r\nSET a "1"\r\nSET b "2"\r\n'
    out, changes = wtf.merge_cvars(data, {"b": 2, "c": 3}, mode="replace")
    assert out == b'# comment\r\nSET b "2"\r\nSET c "3"\r\n'
    assert changes == {"added": ["SET c"], "updated": [], "removed": ["SET a"]}


def test_cvar_value_with_quote_in_file_roundtrips():
    # Not writable by us, but an existing one must survive a merge.
    data = b'SET odd "a"b"\r\n'
    assert wtf.parse_cvars(data) == {"odd": 'a"b'}
    assert wtf.merge_cvars(data, {"x": 1})[0] == data + b'SET x "1"\r\n'


def test_invalid_mode():
    with pytest.raises(wtf.WTFError):
        wtf.merge_cvars(b"", {}, mode="overwrite")


def test_parse_cvars_real():
    parsed = wtf.parse_cvars(ACCOUNT_CONFIG)
    assert parsed["cameraView"] == "5"
    assert parsed["closedInfoFramesAccountWide"] == "\x02E"


def test_redact():
    data = b'SET accountName "secret@example.com"\r\nSET gxApi "D3D12"\r\n'
    out = wtf.redact_cvars(data, ["(?i)account"])
    assert out == b'SET accountName "<redacted>"\r\nSET gxApi "D3D12"\r\n'
    assert wtf.redact_cvars(data, []) == data


# -- bindings ---------------------------------------------------------------------

@pytest.mark.parametrize("raw,canon", [
    ("ctrl-1", b"CTRL-1"),
    ("SHIFT-CTRL-1", b"CTRL-SHIFT-1"),
    ("shift-alt-ctrl-f", b"ALT-CTRL-SHIFT-F"),
    ("CTRL--", b"CTRL--"),
    ("SHIFT-=", b"SHIFT-="),
    ("-", b"-"),
    ("`", b"`"),
    ("button4", b"BUTTON4"),
    ("META-SHIFT-Q", b"SHIFT-META-Q"),
])
def test_binding_key_normalization(raw, canon):
    assert wtf.binding_key(raw) == canon


@pytest.mark.parametrize("bad", ["", "CTRL 1", "a\nb"])
def test_binding_key_invalid(bad):
    with pytest.raises(wtf.WTFError):
        wtf.binding_key(bad)


def test_parse_bindings_real():
    parsed = wtf.parse_bindings(CHAR_BINDINGS)
    assert parsed["bindings"]["CTRL-1"] == "MULTIACTIONBAR2BUTTON1"
    assert parsed["bindings"]["BUTTON4"] == "NONE"
    assert parsed["bindings"]["'"] == "TOGGLEAUTORUN"
    assert parsed["bindings"]["CTRL--"] == "MULTIACTIONBAR2BUTTON11"
    assert parsed["bindings"]["Q"] == "SPELL Mend Pet"
    assert parsed["bindings"]["CTRL-SHIFT-F"] == "MACRO Mount Up"
    assert parsed["modified_clicks"] == {"SELFCAST": "NONE"}


def test_binding_merge_update_append_remove():
    out, changes = wtf.merge_bindings(
        CHAR_BINDINGS,
        {"ctrl-1": "MULTIACTIONBAR3BUTTON1", "F": "SPELL Fishing", "BUTTON4": None},
        {"SELFCAST": "alt", "FOCUSCAST": "SHIFT"},
    )
    lines = wtf.split_lines(out)
    assert b"bind CTRL-1 MULTIACTIONBAR3BUTTON1" in lines
    assert lines.index(b"bind CTRL-1 MULTIACTIONBAR3BUTTON1") == 0  # in place (BUTTON4 removed)
    assert b"bind BUTTON4 NONE" not in lines
    assert b"modifiedclick ALT SELFCAST" in lines
    assert lines[-2:] == [b"bind F SPELL Fishing", b"modifiedclick SHIFT FOCUSCAST"]
    assert changes == {
        "added": ["bind F", "modifiedclick FOCUSCAST"],
        "updated": ["bind CTRL-1", "modifiedclick SELFCAST"],
        "removed": ["bind BUTTON4"],
    }
    assert out.endswith(b"\r\n") and b"\n" not in out.replace(b"\r\n", b"")


def test_binding_action_with_spaces_roundtrips():
    data = b"bind F SPELL Hunter's Mark\r\n"
    assert wtf.parse_bindings(data)["bindings"] == {"F": "SPELL Hunter's Mark"}
    out, changes = wtf.merge_bindings(data, {"F": "SPELL Hunter's Mark"})
    assert out == data and not any(changes.values())


def test_binding_none_vs_null():
    out, dummy = wtf.merge_bindings(b"", {"BUTTON4": "NONE", "BUTTON5": None})
    assert out == b"bind BUTTON4 NONE\r\n"


def test_binding_empty_action_rejected():
    with pytest.raises(wtf.WTFError):
        wtf.merge_bindings(b"", {"F": " "})


def test_binding_duplicate_keys_after_normalization_rejected():
    with pytest.raises(wtf.WTFError):
        wtf.merge_bindings(b"", {"ctrl-shift-1": "A", "SHIFT-CTRL-1": "B"})


def test_binding_unnormalized_key_in_file_matches():
    out, changes = wtf.merge_bindings(b"bind SHIFT-CTRL-1 A\r\n", {"CTRL-SHIFT-1": "B"})
    assert out == b"bind CTRL-SHIFT-1 B\r\n"
    assert changes["updated"] == ["bind CTRL-SHIFT-1"]


def test_binding_replace():
    out, changes = wtf.merge_bindings(CHAR_BINDINGS, {"G": "TOGGLEPINGLISTENER", "F": "SPELL Fishing"},
                                      mode="replace")
    assert out == b"bind G TOGGLEPINGLISTENER\r\nbind F SPELL Fishing\r\n"
    assert changes["added"] == ["bind F"]
    assert "modifiedclick SELFCAST" in changes["removed"]
    assert len(changes["removed"]) == len(wtf.split_lines(CHAR_BINDINGS)) - 1


def test_binding_replace_keeps_unknown_lines():
    out, dummy = wtf.merge_bindings(b"BINDINGMODE 0\r\nbind A B\r\n", {"C": "D"}, mode="replace")
    assert out == b"BINDINGMODE 0\r\nbind C D\r\n"


def test_seeding_from_account_file():
    # How the role creates a character's first own bindings file.
    out, changes = wtf.merge_bindings(ACCOUNT_BINDINGS, {"V": "MULTIACTIONBAR3BUTTON1"})
    assert out == ACCOUNT_BINDINGS + b"bind V MULTIACTIONBAR3BUTTON1\r\n"
    assert changes["added"] == ["bind V"]


def test_mapping_type_checked():
    with pytest.raises(wtf.WTFError):
        wtf.merge_bindings(b"", ["F"])
