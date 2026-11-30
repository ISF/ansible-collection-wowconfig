# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Write the synthetic WTF fixtures used by the unit and integration tests.

The content is made up, but the format matches what the client writes:
CRLF line endings with a trailing CRLF, no BOM, raw control bytes (0x02)
inside some config-cache.wtf values, ``v21###...`` packed values, CVar
names with mixed case, ``modifiedclick`` lines and binding actions with
spaces. Run from the repository root after changing it:

    python3 tests/unit/fixtures/generate.py
"""

import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DESTS = [
    os.path.join(ROOT, "tests", "unit", "fixtures"),
    os.path.join(ROOT, "tests", "integration", "targets", "wtf_file", "files"),
    os.path.join(ROOT, "tests", "integration", "targets", "wow_client", "files"),
]

FILES = {
    "account-bindings-cache.wtf": [
        b"bind F INTERACTTARGET",
        b"bind CTRL-M TOGGLEWORLDMAP",
        b"bind SHIFT-B OPENALLBAGS",
        b"bind MOUSEWHEELDOWN NONE",
        b"modifiedclick NONE SELFCAST",
    ],
    "character-bindings-cache.wtf": [
        b"bind BUTTON4 NONE",
        b"bind CTRL-1 MULTIACTIONBAR2BUTTON1",
        b"bind CTRL-2 MULTIACTIONBAR2BUTTON2",
        b"bind CTRL-3 MULTIACTIONBAR2BUTTON3",
        b"bind CTRL-4 MULTIACTIONBAR2BUTTON4",
        b"bind ALT-1 MULTIACTIONBAR4BUTTON1",
        b"bind ALT-2 MULTIACTIONBAR4BUTTON2",
        b"bind ALT-SHIFT-3 MULTIACTIONBAR4BUTTON3",
        b"bind G TOGGLEPINGLISTENER",
        b"bind CTRL-= MULTIACTIONBAR2BUTTON12",
        b"bind CTRL-- MULTIACTIONBAR2BUTTON11",
        b"bind ' TOGGLEAUTORUN",
        b"bind ; INTERACTTARGET",
        b"bind Q SPELL Mend Pet",
        b"bind CTRL-SHIFT-F MACRO Mount Up",
        b"bind MOUSEWHEELUP NONE",
        b"modifiedclick NONE SELFCAST",
    ],
    "account-config-cache.wtf": [
        b'SET cameraDistanceMaxZoomFactor "2.6"',
        b'SET interactOnLeftClick "0"',
        b'SET playerIdentityDefaultChoices "v21###$##%h##%h"',
        b'SET nameplateShowEnemies "1"',
        b'SET performedDeathTutorial "1"',
        b'SET ActionButtonUseKeyHeldSpell "0"',
        b'SET closedInfoFramesAccountWide "\x02E"',
        b'SET lootUnderMouse "1"',
        b'SET combinedBags "0"',
        b'SET flaggedTutorials "v21###$###E###%###(###N###8###]###;###)"',
        b'SET petJournalTab "2"',
        b'SET showTargetOfTarget "1"',
        b'SET playerColorOverrides "v21"',
        b'SET cameraYawMoveSpeed "160"',
        b'SET toyBoxCollectedFilters "\x02B"',
        b'SET countdownForCooldowns "1"',
        b'SET cameraView "5"',
        b'SET SoftTargetInteract "3"',
        b'SET cameraSmoothStyle "0"',
    ],
    "character-config-cache.wtf": [
        b'SET collapsedCurrencyCategoryDefaults "v21###$"',
        b'SET trackedProfessionRecipes "v21"',
        b'SET trackedWorldQuests "v21"',
        b'SET reputationsCollapsed "v21###&"',
        b'SET numReputationHeaders "2"',
        b'SET showQuestLevel "1"',
        b'SET cameraSavedPitch "22.5"',
        b'SET enableMultiActionBars "3"',
        b'SET hardTrackedQuests "v21#-aB##\'7###4##/c"',
        b'SET cameraSavedDistance "8.25"',
        b'SET minimapTrackedInfov4 "1048576"',
        b'SET closedInfoFrames "\x02@@`@@@@@@H"',
        b'SET trackedAchievements "v21"',
    ],
}


def main():
    for dest in DESTS:
        for name, lines in FILES.items():
            with open(os.path.join(dest, name), "wb") as f:
                f.write(b"".join(line + b"\r\n" for line in lines))


if __name__ == "__main__":
    main()
