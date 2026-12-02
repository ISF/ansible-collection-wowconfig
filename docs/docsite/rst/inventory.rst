..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.inventory:

Inventory layout
================

Everything the :ansplugin:`isf.wowconfig.wow_client#role` role writes comes from
inventory variables. This guide shows how they map to the game's files and how
to keep a large character list short.

.. contents::
   :local:
   :depth: 1

Which variable goes where
-------------------------

Paths are relative to ``<wow_client_install_dir>/<wow_client_flavor>/WTF``.

.. list-table::
   :header-rows: 1

   * - What
     - File
     - Variables
   * - Client-wide CVars
     - ``Config.wtf``
     - ``wow_client_config``, ``wow_client_server_sync``
   * - Account settings
     - ``Account/<account>/config-cache.wtf``
     - ``wow_client_account_options``
   * - Account key bindings
     - ``Account/<account>/bindings-cache.wtf``
     - ``wow_client_account_bindings``, ``wow_client_account_modified_clicks``
   * - Settings for every character
     - each character's ``config-cache.wtf``
     - ``wow_client_character_defaults.options``
   * - Bindings for every character
     - each character's own ``bindings-cache.wtf`` (only where one exists)
     - ``wow_client_character_defaults.bindings``, ``.modified_clicks``
   * - One character
     - ``Account/<account>/<realm>/<name>/``
     - an entry of ``wow_client_characters``

``wow_client_account`` is the account folder name, ``realm`` and ``name`` are
the folder names below it, exactly as the game created them (some flavors use
numeric realm folders or add a suffix to the character folder).

A typical host
--------------

Global settings first, then defaults for every character, then the characters
with only what differs:

.. code-block:: yaml

   # host_vars/gaming-pc.yml
   wow_client_install_dir: 'C:/Program Files (x86)/World of Warcraft'
   wow_client_flavor: _retail_
   wow_client_account: ACC
   wow_client_server_sync: false

   # Config.wtf
   wow_client_config:
     autoLootDefault: 1

   # Account bindings: used by every character without its own bindings file.
   wow_client_account_bindings:
     "`": INTERACTTARGET
     "'": TOGGLEAUTORUN

   # Every character; the character's own entries win, key by key.
   wow_client_character_defaults:
     options:
       showQuestLevel: 1
       showTargetOfTarget: 1

   wow_client_characters:
     - realm: Realm One
       name: Alpha
     - realm: Realm One
       name: Beta
       options:
         showQuestLevel: 0        # Beta differs from the default

Characters listed here but never logged in on this machine are skipped (see
:ref:`ansible_collections.isf.wowconfig.docsite.safety`), so one list can be
shared by several PCs, for example in ``group_vars``.

Account bindings versus character bindings
------------------------------------------

The game keeps key bindings in two places. The account file applies to every
character, unless a character has its **own** ``bindings-cache.wtf``: then that
file is used instead ("Character Specific Key Bindings" in the game's key
binding options).

- A character entry that sets ``bindings`` or ``modified_clicks`` makes sure
  the character has its own file. When the file does not exist yet, it is
  created from the account file (``bindings_seed: account``, the default), so
  the character keeps the account bindings plus its own. With
  ``bindings_seed: none`` it starts empty: game defaults plus its own.
- ``wow_client_character_defaults.bindings`` never creates that file. It only
  updates characters that already have one.

So a binding you want everywhere belongs in both places. A YAML anchor saves
writing it twice:

.. code-block:: yaml

   wow_client_account_bindings: &common_bindings
     "`": INTERACTTARGET
     "'": TOGGLEAUTORUN

   wow_client_character_defaults:
     bindings: *common_bindings

Shared binding sets with YAML anchors
-------------------------------------

Characters of the same kind often share most of their bindings. Define each
set once with an anchor and merge it into the characters with ``<<:``. Here a
"pet" style (characters with a pet action bar) and a "melee" style share a base
set. The ``my_`` variables are only there to hold the anchors; the role does
not read them.

.. code-block:: yaml

   my_base_bindings: &base_bindings
     "`": INTERACTTARGET
     "'": TOGGLEAUTORUN
     CTRL-1: MULTIACTIONBAR2BUTTON1
     CTRL-2: MULTIACTIONBAR2BUTTON2

   my_pet_bindings: &pet_bindings
     <<: *base_bindings
     ALT-1: BONUSACTIONBUTTON1    # pet action bar
     ALT-2: BONUSACTIONBUTTON2
     ALT-3: BONUSACTIONBUTTON3

   my_melee_bindings: &melee_bindings
     <<: *base_bindings
     ALT-1: MULTIACTIONBAR3BUTTON1
     ALT-2: MULTIACTIONBAR3BUTTON2

   wow_client_characters:
     - realm: Realm One
       name: Alpha                # pet style
       bindings: *pet_bindings
     - realm: Realm One
       name: Beta                 # melee style
       bindings:
         <<: *melee_bindings
         ALT-3: MULTIACTIONBAR3BUTTON3   # one more, only for Beta
     - realm: Realm Two
       name: Gamma                # pet style, one key changed
       bindings:
         <<: *pet_bindings
         CTRL-2: NONE

Anchors only work inside one YAML file. To share a set across files, use a
variable and Jinja instead, for example
``bindings: "{{ my_pet_bindings | combine({'CTRL-2': 'NONE'}) }}"``.

Merge or replace
----------------

Each file is merged by default: the entries you list are updated in place or
appended, and every other line stays exactly as it was, including entries the
game wrote that you did not list.

``replace`` also drops every entry you did not list. It is set per file:
``options_mode`` and ``bindings_mode`` per character,
``wow_client_account_options_mode`` and ``wow_client_account_bindings_mode``
for the account.

- For a bindings file, ``replace`` means "exactly these bindings, game
  defaults for everything else", because the file only stores the bindings
  that differ from the defaults.
- For ``config-cache.wtf``, ``replace`` also drops what the game keeps there
  for itself (tracked quests, camera position, and so on). Prefer ``merge``.

.. code-block:: yaml

   wow_client_characters:
     - realm: Realm One
       name: Alpha
       bindings_mode: replace     # exactly the bindings below
       bindings:
         CTRL-1: MULTIACTIONBAR2BUTTON1

Removing an entry
-----------------

``null`` (or ``~``) removes the line, so the game falls back to its default.
For key bindings that is different from ``NONE``, which explicitly unbinds a
key that has a default binding:

.. code-block:: yaml

   wow_client_characters:
     - realm: Realm One
       name: Alpha
       options:
         cameraSavedDistance: ~   # drop the line: game default
       bindings:
         BUTTON4: NONE            # BUTTON4 does nothing
         CTRL-3: ~                # CTRL-3 back to its default binding

A ``null`` in a character entry also wins over a value from
``wow_client_character_defaults``.

Value rules
-----------

- Booleans are written as ``1`` and ``0``, numbers as their string form.
- A value cannot contain a double quote or a newline (the file format has no
  escaping).
- CVar names are case-insensitive, as in the game; the spelling already in
  the file is kept.
- Key chords are upper-cased and their modifiers put in the game's order,
  ``ALT-CTRL-SHIFT-META-``. ``CTRL--`` is Ctrl and the minus key.
