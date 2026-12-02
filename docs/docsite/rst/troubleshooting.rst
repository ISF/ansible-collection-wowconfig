..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.troubleshooting:

Troubleshooting
===============

.. contents::
   :local:
   :depth: 1

"World of Warcraft is running"
------------------------------

The role found a game process (see ``wow_client_process_names``). Exit the
game, including the character select screen, and run again. The Battle.net
launcher itself is not a game process and can stay open.

"... changed while this task ran; is the game running? Nothing was written."
----------------------------------------------------------------------------

The file changed between reading and writing it, usually because the game was
started or exited meanwhile. Close the game and run again.

"wow_client_account is required"
--------------------------------

Character or account settings need the account folder name: set
``wow_client_account`` to the folder under ``<install>/<flavor>/WTF/Account/``.

A character is skipped, or "Character folder(s) not found"
----------------------------------------------------------

The folder ``WTF/Account/<account>/<realm>/<name>`` does not exist on this
install. Either the character has never logged in on this machine (log in
once, exit, and run again), or ``realm`` or ``name`` does not match the
folder. Use the folder names exactly as they appear; on some flavors realm
folders are numbers and character folders carry a suffix. Running
``examples/export_all.yml`` lists every character folder it finds.

"directory ... does not exist"
------------------------------

:ansplugin:`isf.wowconfig.wtf_file#module` creates a missing file, but not its
folder. Check ``wow_client_install_dir`` and ``wow_client_flavor`` (the
folder holding ``WTF``, such as ``_retail_`` or ``_classic_``).

My settings or bindings came back after logging in
--------------------------------------------------

Blizzard's server copy was probably restored over the files. Set
``wow_client_server_sync: false`` and run again; see
:ref:`ansible_collections.isf.wowconfig.docsite.server_sync`.

The bindings did not change in game
-----------------------------------

- The character may be using the **account** bindings: without its own
  ``bindings-cache.wtf``, bindings from ``wow_client_character_defaults`` are
  not applied to it. Put shared bindings in ``wow_client_account_bindings``
  too, or give the character its own ``bindings``. See
  :ref:`ansible_collections.isf.wowconfig.docsite.inventory`.
- Or the other way around: the character has its own bindings file
  ("Character Specific Key Bindings" is checked), and you changed the account
  bindings.
- The game was running during the run and rewrote the file on exit.

A key that should be unbound still works
----------------------------------------

``null`` removes the line, which restores the game's **default** for that key.
To unbind a key that has a default binding, use ``NONE``.

The diff shows ``<redacted>``
-----------------------------

Values of CVars whose names match ``diff_redact`` (by default, any name
containing ``account``) are hidden in diffs. The files are written with the
real values.

Windows connection problems
---------------------------

Check the connection on its own first:

.. code-block:: console

   $ ansible gaming-pc -i inventory -m ansible.windows.win_ping

With SSH, set ``ansible_shell_type: powershell`` (or ``cmd``) to match the SSH
server's default shell. If ``ansible.windows`` modules are not found, install
the collection: ``ansible-galaxy collection install ansible.windows``.

Getting help
------------

Open an issue in the `issue tracker
<https://github.com/ISF/ansible-collection-wowconfig/issues>`_ with the
command you ran and its output (``-v`` helps). Remove account, realm and
character names first.
