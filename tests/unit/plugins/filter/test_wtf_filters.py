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


# -- wtf_drop_state ---------------------------------------------------------------

def test_drop_state_default_patterns():
    cvars = {
        "showQuestLevel": "1",
        "trackedQuests": "v21",
        "hardTrackedWorldQuests": "v21",
        "reputationsCollapsed": "v21###&",
        "collapsedCurrencyCategoryDefaults": "v21",
        "numReputationHeaders": "2",
        "cameraSavedPitch": "22.5",
        "cameraDistanceMaxZoomFactor": "2.6",
        "closedInfoFramesAccountWide": "\x02E",
        "EJLootClass": "3",
        "minimapTrackedInfov3": "1",
        "minimapZoom": "0",
        "performedDeathTutorial": "1",
        "orderHallMissionTutorial": "1",
        "showTutorials": "0",
        "flaggedTutorials": "v21",
        "petJournalTab": "2",
        "toyBoxCollectedFilters": "\x02B",
        "lastCharacterIndex": "4",
        "lastAddonVersion": "110000",
        "CACHE-WQ-Something": "x",
        "accountName": "someone@example.com",
        "ACCOUNTLIST": "a|b",
        "realmName": "Some Realm",
        "portal": "EU",
        "agentUID": "wow_enus",
        "seenCharacterUpgradePopup": "1",
        "gameTip": "12",
        "ClientSettings_Foo": "1",
        "gxApi": "D3D12",
        "synchronizeSettings": "0",
    }
    assert F["wtf_drop_state"](cvars) == {
        "showQuestLevel": "1",
        "cameraDistanceMaxZoomFactor": "2.6",
        "showTutorials": "0",
        "gxApi": "D3D12",
        "synchronizeSettings": "0",
    }


def test_drop_state_matches_whole_name_only():
    # "portal" and "gameTip" are exact names, not prefixes.
    assert F["wtf_drop_state"]({"portalX": "1", "gameTips": "1"}) == {"portalX": "1", "gameTips": "1"}


def test_drop_state_custom_and_extra_patterns():
    cvars = {"trackedQuests": "v21", "chatStyle": "im", "showQuestLevel": "1"}
    assert F["wtf_drop_state"](cvars, ["chat.*"]) == {"trackedQuests": "v21", "showQuestLevel": "1"}
    assert F["wtf_drop_state"](cvars, extra=["CHAT.*"]) == {"showQuestLevel": "1"}
    assert F["wtf_drop_state"](cvars, []) == cvars


def test_drop_state_errors():
    with pytest.raises(AnsibleFilterError):
        F["wtf_drop_state"](["not", "a", "dict"])
    with pytest.raises(AnsibleFilterError):
        F["wtf_drop_state"]({}, ["("])


# -- wtf_common --------------------------------------------------------------------

def test_common():
    out = F["wtf_common"]([
        {"a": "1", "b": "2", "c": "3"},
        {"a": "1", "b": "9", "c": "3", "d": "4"},
        {"c": "3", "a": "1"},
    ])
    assert out == {"common": {"a": "1", "c": "3"},
                   "rest": [{"b": "2"}, {"b": "9", "d": "4"}, {}]}


def test_common_edge_cases():
    assert F["wtf_common"]([]) == {"common": {}, "rest": []}
    assert F["wtf_common"]([{"a": "1"}]) == {"common": {"a": "1"}, "rest": [{}]}
    assert F["wtf_common"]([{"a": "1"}, {}]) == {"common": {}, "rest": [{"a": "1"}, {}]}
    # Same key, different value: not common.
    assert F["wtf_common"]([{"a": "1"}, {"a": "2"}])["common"] == {}
    with pytest.raises(AnsibleFilterError):
        F["wtf_common"]([{"a": "1"}, "x"])
