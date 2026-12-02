# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

# This is a documentation stub: the work is done by the action plugin of the
# same name (plugins/action/wtf_file.py), on the controller.

DOCUMENTATION = r"""
---
module: wtf_file
short_description: Manage settings and key bindings in World of Warcraft WTF files
version_added: 0.1.0
description:
  - Merges managed entries into a World of Warcraft client config file, or
    replaces the file's entries with them, keeping everything else byte for byte.
  - O(format=cvars) handles C(SET name "value") files - C(Config.wtf) and the
    account or character C(config-cache.wtf).
  - O(format=bindings) handles C(bindings-cache.wtf) - C(bind KEY ACTION) and
    C(modifiedclick MODIFIER ACTION) lines.
  - Parsing and merging run on the controller; the target only runs stock
    stat/slurp/file/copy modules (C(ansible.windows) ones on Windows), so the
    module works the same against Windows, macOS and Linux.
  - The game must not be running; it rewrites these files when it exits. The
    module re-checks the file right before writing and fails if it changed
    since it was read. The C(wowconfig.client.wow_client) role also checks for
    the game process first.
  - The module does not back up the file before changing it. Back up the
    C(WTF) folder yourself before the first real run; use check mode with
    diff to see what would change.
author:
  - Ivan Sichmann Freitas (@ISF)
options:
  path:
    description:
      - Path of the file on the target. Forward slashes are converted to
        backslashes on Windows targets.
      - When the file does not exist, its parent directory must; for
        character files it is created by the game the first time the
        character logs in. With O(create=false) a missing file is skipped
        instead.
    type: str
    required: true
  format:
    description: File format.
    type: str
    required: true
    choices: [cvars, bindings]
  mode:
    description:
      - V(merge) updates managed entries in place, appends missing ones and
        keeps every other line.
      - V(replace) also drops every entry (C(SET), C(bind), C(modifiedclick)
        line) that is not managed. For bindings that means the game's default
        for every key not listed; for C(config-cache.wtf) it drops tracked
        quests, camera position and so on.
    type: str
    default: merge
    choices: [merge, replace]
  cvars:
    description:
      - O(format=cvars) only. Mapping of CVar name to value. Names are
        case-insensitive (the file's spelling is kept on update).
      - Booleans are written as V(1)/V(0); numbers with their string form.
        A value cannot contain a double quote or newline.
      - A V(null) value removes the line, so the game uses its default.
    type: dict
    default: {}
  bindings:
    description:
      - O(format=bindings) only. Mapping of key chord to binding action, for
        example C(CTRL-1) to C(MULTIACTIONBAR2BUTTON1), or C(F) to C(SPELL Fishing).
      - Keys are upper-cased and modifiers put in the game's order
        (C(ALT-CTRL-SHIFT-META-)).
      - V(NONE) explicitly unbinds a key that has a default binding;
        V(null) removes the line, so the game's default applies.
    type: dict
    default: {}
  modified_clicks:
    description:
      - O(format=bindings) only. Mapping of modified-click action to modifier,
        for example C(SELFCAST) to C(ALT) or C(NONE). V(null) removes the line.
    type: dict
    default: {}
  seed_path:
    description:
      - When O(path) does not exist, start from this file instead of an empty
        one. Use the account-level C(bindings-cache.wtf) when creating a
        character's first own bindings file, so the character keeps the
        account bindings plus the managed ones.
    type: str
  create:
    description:
      - Whether to create O(path) when it does not exist.
      - With V(false), a missing file is left alone and the task is reported
        as skipped (with the reason in C(msg)) instead of changed. Use it for
        entries that should only update a file the game already wrote, e.g. a
        character's C(bindings-cache.wtf), whose existence switches the
        character to "Character Specific Key Bindings".
    type: bool
    default: true
    version_added: 0.2.0
  diff_redact:
    description:
      - O(format=cvars) only. Regexes; CVars whose name matches have their value
        shown as C(<redacted>) in diff output. The default hides C(accountName)
        and C(accountList) in C(Config.wtf). Files are written unredacted.
    type: list
    elements: str
    default: ['(?i)account']
attributes:
  check_mode:
    description: Can run in check_mode and return changed status prediction without modifying target.
    support: full
  diff_mode:
    description: Will return details on what has changed (or possibly needs changing in check_mode), when in diff mode.
    support: full
  platform:
    description: Target OS/families that can be operated against.
    support: full
    platforms: [posix, windows]
notes:
  - Writes are atomic per file as provided by M(ansible.builtin.copy) /
    M(ansible.windows.win_copy).
seealso:
  - module: ansible.windows.win_copy
  - module: ansible.builtin.copy
"""

EXAMPLES = r"""
- name: Character key bindings, merged into the existing file
  wowconfig.client.wtf_file:
    path: 'C:/Program Files (x86)/World of Warcraft/_retail_/WTF/Account/12345678#1/Realm/Charname/bindings-cache.wtf'
    format: bindings
    seed_path: 'C:/Program Files (x86)/World of Warcraft/_retail_/WTF/Account/12345678#1/bindings-cache.wtf'
    bindings:
      CTRL-1: MULTIACTIONBAR2BUTTON1
      "'": TOGGLEAUTORUN
      BUTTON4: NONE
    modified_clicks:
      SELFCAST: NONE

- name: Update a character's own bindings file only if the game already wrote one
  wowconfig.client.wtf_file:
    path: 'C:/Program Files (x86)/World of Warcraft/_retail_/WTF/Account/12345678#1/Realm/Charname/bindings-cache.wtf'
    format: bindings
    create: false
    bindings:
      "`": INTERACTTARGET

- name: Turn off server sync of settings, bindings and macros
  wowconfig.client.wtf_file:
    path: /Applications/World of Warcraft/_retail_/WTF/Config.wtf
    format: cvars
    cvars:
      synchronizeSettings: 0
      synchronizeConfig: 0
      synchronizeBindings: 0
      synchronizeMacros: 0
"""

RETURN = r"""
msg:
  description: Why nothing was done, when O(path) is missing and O(create=false).
  returned: when skipped
  type: str
path:
  description: The file, as used on the target.
  returned: always
  type: str
created:
  description: Whether the file did not exist and was (or would be) created.
  returned: always
  type: bool
changes:
  description: Labels of the entries added, updated and removed.
  returned: always
  type: dict
  sample: {"added": ["bind CTRL-1"], "updated": ["SET cameraView"], "removed": []}
seeded_from:
  description: O(seed_path), when the new file was started from it.
  returned: when the file was created from O(seed_path)
  type: str
"""
