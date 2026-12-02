..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.importing:

Importing an existing install
=============================

You probably already have settings and key bindings you like. Rather than
writing the inventory by hand, export them from the install and trim the
result.

.. contents::
   :local:
   :depth: 1

Exporting everything
--------------------

``examples/export_all.yml`` reads the whole install, read-only, and prints
ready-to-paste role variables: client-wide CVars, the account settings and
bindings, and every character folder it finds. The playbook ships with the
collection (``<collections path>/ansible_collections/isf/wowconfig/examples/``)
and is in the repository.

It needs ``wow_client_install_dir`` and ``wow_client_account`` (and
``wow_client_flavor``, default ``_retail_``) from the inventory or ``-e``:

.. code-block:: console

   $ ANSIBLE_CALLBACK_RESULT_FORMAT=yaml \
       ansible-playbook -i inventory examples/export_all.yml --limit gaming-pc \
       -e export_file=./gaming-pc-export.yml

``export_file`` is optional; it also writes the YAML to that file on the
controller (mode ``0600``).

Optional variables:

``export_extra_state_patterns``
  More CVar name regexes to leave out.

``export_redact``
  CVar name regexes whose values must never be printed; they are left out.
  Default: any name containing ``account``.

``export_hosts``
  Hosts to run on (default ``all``; ``--limit`` works too).

What you get
------------

The output looks like this (shortened):

.. code-block:: yaml

   wow_client_config:
     autoLootDefault: '1'
   wow_client_account_options: {}
   wow_client_account_bindings:
     "'": TOGGLEAUTORUN
   wow_client_account_modified_clicks: {}
   wow_client_character_defaults:
     options:
       showQuestLevel: '1'
     bindings:
       CTRL-1: MULTIACTIONBAR2BUTTON1
   wow_client_characters:
   - realm: Realm One
     name: Alpha
     bindings:
       ALT-1: BONUSACTIONBUTTON1
   - realm: Realm One
     name: Beta
     options:
       showQuestLevel: '0'

- ``wow_client_character_defaults.options`` holds the options every character
  with a ``config-cache.wtf`` shares; ``.bindings`` and ``.modified_clicks``
  the ones shared by every character with its **own** ``bindings-cache.wtf``.
  Each character keeps only what it does not share.
- Characters without their own bindings file get no ``bindings`` key, so they
  keep using the account bindings.
- CVars that hold UI state rather than settings are left out (see the
  :ansplugin:`isf.wowconfig.wtf_drop_state#filter` filter): tracked quests,
  collapsed headers, saved camera position, tutorial and "seen" flags,
  journal and collection filters, last-used choices, caches, and the
  login/account/realm CVars of ``Config.wtf``.
- The result is faithful: applying it unchanged with ``--check`` reports no
  changes.

Trimming the result
-------------------

Paste the output into the host's ``host_vars`` and cut it down to what you
care about. Anything you remove is simply no longer managed: the role leaves
unlisted entries alone (with the default ``merge`` mode). Then:

#. Run the playbook with ``--check --diff``. It should report no changes.
#. Move what several characters share into anchors or defaults; see
   :ref:`ansible_collections.isf.wowconfig.docsite.inventory`.
#. Run with ``--check --diff`` again after each larger edit.

One character
-------------

``examples/export.yml`` does the same for one character, without defaults:

.. code-block:: console

   $ ansible-playbook -i inventory examples/export.yml \
       -e realm='Realm One' -e character=Alpha

Using the filters yourself
--------------------------

The export playbooks are built on filters you can use in your own plays:

- :ansplugin:`isf.wowconfig.wtf_cvars#filter` parses ``Config.wtf`` or a
  ``config-cache.wtf``,
- :ansplugin:`isf.wowconfig.wtf_bindings#filter` parses a
  ``bindings-cache.wtf``,
- :ansplugin:`isf.wowconfig.wtf_drop_state#filter` drops UI-state CVars,
- :ansplugin:`isf.wowconfig.wtf_common#filter` splits mappings into their
  shared entries and the rest.

.. code-block:: yaml

   - name: Read a character's settings (Windows target)
     ansible.windows.slurp:
       src: 'C:/Program Files (x86)/World of Warcraft/_retail_/WTF/Account/ACC/Realm One/Alpha/config-cache.wtf'
     register: file

   - name: Show them without UI state
     ansible.builtin.debug:
       msg: "{{ file.content | isf.wowconfig.wtf_cvars(b64=true) | isf.wowconfig.wtf_drop_state }}"
