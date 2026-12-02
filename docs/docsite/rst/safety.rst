..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.safety:

Safety
======

This collection edits the game client's own files. A mistake can reset a
character's key bindings or settings. This page lists what protects you and
what does not.

.. contents::
   :local:
   :depth: 1

No backups: back up WTF yourself
--------------------------------

The collection does not copy files before changing them; that is deliberately
left to you. Before the first real run, with the game closed, copy
``<install>/<flavor>/WTF`` somewhere safe, and keep copies whenever you want a
restore point. A version-controlled folder or your normal backup tool both
work.

Without a backup, the only way back from a bad ``replace`` run is to fix the
variables and run again, or redo the settings in game.

The game must be closed
-----------------------

The game rewrites these files when it exits, so changes made while it runs are
lost or half applied.

- The role checks the process list first and fails if the game is running
  (``Wow``, ``WowClassic``, ``World of Warcraft`` and the other names in
  ``wow_client_process_names``). ``wow_client_fail_if_running: false`` turns
  the check off.
- Right before writing, :ansplugin:`isf.wowconfig.wtf_file#module` checks that
  the file has not changed since it was read, and fails without writing if it
  has.

Check mode and diff
-------------------

``--check --diff`` shows exactly which lines would change, file by file,
without writing anything. Values of CVars whose names contain ``account``
(such as ``accountName``) are shown as ``<redacted>``; see the module's
``diff_redact`` option.

A second run of the same inventory changes nothing and reports ``ok``.
Unchanged files are never rewritten.

Missing characters are skipped, never created
---------------------------------------------

The game creates a character's folder (``WTF/Account/<account>/<realm>/<name>``)
on the character's first login on that install, so a list shared between PCs
usually names characters some PCs have never seen. Before writing anything,
the role checks each character's folder:

- ``wow_client_missing_characters: skip`` (default): the character is left
  alone and nothing is created for it. The task *Skip characters without a
  folder* prints one line per such character:
  ``Realm One/Alpha: character folder not found (not created yet on this install), skipped``.
- ``wow_client_missing_characters: fail``: the run fails before anything is
  written, listing the missing ``realm/name`` pairs. Useful to catch typos.

Defaults never create files
---------------------------

``wow_client_character_defaults`` only updates files that already exist:

- ``options`` go into each character's ``config-cache.wtf``. The game writes
  that file for every character that has logged in, so in practice this
  always applies.
- ``bindings`` and ``modified_clicks`` only update a character's **own**
  ``bindings-cache.wtf``, and only if it already has one.

A character's own entries can create files: ``options`` creates its
``config-cache.wtf`` when missing, ``bindings`` or ``modified_clicks`` its
``bindings-cache.wtf``.

Creating a character's bindings file switches it to character bindings
----------------------------------------------------------------------

A character with its own ``bindings-cache.wtf`` uses it *instead of* the
account bindings; in game this is the "Character Specific Key Bindings"
checkbox. When the role creates that file (because the character entry sets
``bindings`` or ``modified_clicks``), the character switches to character
bindings.

So that the character does not lose the account bindings, the new file starts
as a copy of the account file (``bindings_seed: account``, the default) and
the managed bindings are merged in. ``bindings_seed: none`` starts from an
empty file instead: game defaults plus the managed bindings.

Replace drops what you did not list
-----------------------------------

``replace`` mode removes every entry you did not list. On a bindings file that
resets all other keys to the game defaults; on ``config-cache.wtf`` it also
drops state the game keeps there. Use ``merge`` (the default) unless you mean
it, and look at the diff first.
