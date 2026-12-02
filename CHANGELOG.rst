===========================
isf.wowconfig Release Notes
===========================

.. contents:: Topics

v0.3.0
======

Release Summary
---------------

The collection is renamed to ``isf.wowconfig`` and gets a documentation site (``docs/docsite/``), a changelog and a release workflow that attaches the collection tarball to a GitHub release. It is distributed from GitHub only (git or the release tarball), not through Ansible Galaxy.

Minor Changes
-------------

- Documentation - collection docs site under ``docs/docsite/`` (getting started, inventory layout, importing an existing install, safety, server sync, troubleshooting), complete role argument specs with examples, and a changelog maintained with antsibull-changelog.

Breaking Changes / Porting Guide
--------------------------------

- The collection is renamed from ``wowconfig.client`` to ``isf.wowconfig``. Use ``isf.wowconfig.wow_client``, ``isf.wowconfig.wtf_file`` and ``isf.wowconfig.wtf_cvars`` (and so on) instead of the ``wowconfig.client.*`` names, and uninstall the old collection. Role and variable names (``wow_client``, ``wow_client_*``) are unchanged.

v0.2.0
======

Release Summary
---------------

Character defaults, skipping characters that do not exist on an install, and exporting a whole install as role variables. Still published as ``wowconfig.client``.

Minor Changes
-------------

- examples/export_all.yml - export ``Config.wtf``, the account and every character as ready-to-paste role variables, with the entries shared by all characters moved into ``wow_client_character_defaults``. Applying the result changes nothing, and account CVars are never printed.
- wow_client role - new variable ``wow_client_character_defaults`` (``options``, ``bindings``, ``modified_clicks``) combined with each character's own entries, the character's values winning. Defaults never create a file, so they never turn on character-specific key bindings.
- wow_client role - new variable ``wow_client_missing_characters`` (``skip`` or ``fail``, default ``skip``). Before writing anything the role checks each character's folder; missing characters are skipped with one line each and never created, or the run fails.
- wtf_file - new option ``create``. With ``create=false`` a missing file is skipped instead of created. An existing file no longer needs a stat of its parent directory.

New Plugins
-----------

Filter
~~~~~~

- isf.wowconfig.wtf_common - Split mappings into their common entries and the rest
- isf.wowconfig.wtf_drop_state - Drop World of Warcraft CVars that hold UI state, not settings

v0.1.0
======

Release Summary
---------------

Initial release, published as ``wowconfig.client``. Manages World of Warcraft client settings (CVars) and key bindings in the ``WTF`` folder, per character, per account and client-wide, on Windows, macOS and Linux. Refuses to run while the game is running, re-checks each file right before writing, supports check mode and diff, and redacts account CVars in diffs. It takes no backups; backing up ``WTF`` is left to the user. Blizzard's server sync CVars are left alone unless ``wow_client_server_sync`` is set.

New Plugins
-----------

Filter
~~~~~~

- isf.wowconfig.wtf_bindings - Parse a World of Warcraft WTF file
- isf.wowconfig.wtf_cvars - Parse a World of Warcraft WTF file

New Modules
-----------

- isf.wowconfig.wtf_file - Manage settings and key bindings in World of Warcraft WTF files

New Roles
---------

- isf.wowconfig.wow_client - World of Warcraft client settings and key bindings as code
