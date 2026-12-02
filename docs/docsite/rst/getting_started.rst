..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.getting_started:

Getting started
===============

The ``isf.wowconfig`` collection manages World of Warcraft **client** settings
(CVars) and key bindings from inventory variables: per character, per account
and client-wide. It edits the plain-text files in the game's ``WTF`` folder,
the same files the game writes when you change settings in game.

.. warning::

   This collection does not back up anything. Back up your ``WTF`` folder
   yourself before the first real run, and run with ``--check --diff`` first.
   See :ref:`ansible_collections.isf.wowconfig.docsite.safety`.

.. contents::
   :local:
   :depth: 1

Requirements
------------

- ansible-core 2.16 or later on the controller (the machine running
  ``ansible-playbook``). The controller can be Linux, macOS or WSL.
- For Windows targets, the ``ansible.windows`` collection. It is a declared
  dependency, so installing this collection installs it too.
- A target machine with World of Warcraft installed: Windows (the primary
  target), macOS, or Linux running the game through Wine. The controller and
  the target can be the same machine.

Installing the collection
-------------------------

The collection is distributed from its GitHub repository only, not through
Ansible Galaxy. Install a tagged release straight from git:

.. code-block:: console

   $ ansible-galaxy collection install \
       git+https://github.com/ISF/ansible-collection-wowconfig.git,v0.3.0

or download ``isf-wowconfig-<version>.tar.gz`` from the
`releases page <https://github.com/ISF/ansible-collection-wowconfig/releases>`_
and install the file:

.. code-block:: console

   $ ansible-galaxy collection install isf-wowconfig-0.3.0.tar.gz

To pin it in a ``requirements.yml``:

.. code-block:: yaml

   collections:
     - name: https://github.com/ISF/ansible-collection-wowconfig.git
       type: git
       version: v0.3.0

From a checkout of the repository, ``ansible-galaxy collection build`` creates
the same tarball.

Preparing a Windows target
--------------------------

Ansible manages Windows over SSH (OpenSSH Server, built into current Windows
versions as an optional feature) or WinRM. The examples use SSH with
PowerShell as the shell:

#. Install and start the *OpenSSH Server* optional feature, and allow your
   controller's key to log in.
#. Make PowerShell the default shell of the SSH server, or set
   ``ansible_shell_type: powershell`` in the inventory (as below).
#. Check the connection with ``ansible gaming-pc -i inventory -m ansible.windows.win_ping``.

The account you connect with needs write access to the game's ``WTF``
folder. The game writes there as the user who plays, so connecting as that
user is the simplest choice.

See the `Windows guides in the Ansible documentation
<https://docs.ansible.com/ansible/latest/os_guide/windows_setup.html>`_ for
details.

A first inventory
-----------------

All names below are placeholders. Use the folder names you find under
``<install>/<flavor>/WTF/Account/`` on your machine: the account folder, then
one folder per realm, then one per character.

.. code-block:: yaml

   # inventory/hosts.yml
   all:
     hosts:
       gaming-pc:
         ansible_host: 192.0.2.10
         ansible_connection: ssh
         ansible_shell_type: powershell
         ansible_user: ansible

.. code-block:: yaml

   # inventory/host_vars/gaming-pc.yml
   wow_client_install_dir: 'C:/Program Files (x86)/World of Warcraft'
   wow_client_flavor: _retail_     # _classic_, _classic_era_, _ptr_, ...
   wow_client_account: ACC         # folder under WTF/Account/

   wow_client_characters:
     - realm: Realm One
       name: Alpha
       options:
         showQuestLevel: 1
       bindings:
         CTRL-1: MULTIACTIONBAR2BUTTON1
         BUTTON4: NONE             # unbind a key that has a default

.. code-block:: yaml

   # playbook.yml
   - name: Configure the World of Warcraft client
     hosts: gaming-pc
     gather_facts: false
     roles:
       - isf.wowconfig.wow_client

If you would rather start from the settings you already have, export them
first: see :ref:`ansible_collections.isf.wowconfig.docsite.importing`.

The first run
-------------

#. Close the game.
#. Back up ``<install>/<flavor>/WTF`` (copy the folder somewhere safe).
#. See what would change, without changing anything:

   .. code-block:: console

      $ ansible-playbook -i inventory playbook.yml --check --diff

   The diff shows each line that would be added, changed or removed, per
   file. Values of CVars with ``account`` in their name are shown as
   ``<redacted>``.

#. If the diff is what you expect, run it for real:

   .. code-block:: console

      $ ansible-playbook -i inventory playbook.yml

#. Run it again: it should report no changes. Then start the game and check
   the settings.

Next steps
----------

- :ref:`ansible_collections.isf.wowconfig.docsite.inventory`: defaults for
  every character, shared binding sets, merge versus replace.
- :ref:`ansible_collections.isf.wowconfig.docsite.server_sync`: keep Blizzard's
  server copy of your settings from overwriting the files.
- :ansplugin:`isf.wowconfig.wow_client#role`: every role variable.
