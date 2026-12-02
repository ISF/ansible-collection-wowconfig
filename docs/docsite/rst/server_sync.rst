..
  Copyright (c) 2026, Ivan Sichmann Freitas
  GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

.. _ansible_collections.isf.wowconfig.docsite.server_sync:

Server sync
===========

By default the game keeps a copy of your settings, key bindings and macros on
Blizzard's servers, in addition to the local files, and on login it may
restore that server copy over the local files. Then the files this collection
wrote can be overwritten by an older server copy.

The sync CVars
--------------

The server copy is controlled by client-wide CVars in ``WTF/Config.wtf``. They
all default to ``1`` (on):

.. list-table::
   :header-rows: 1

   * - CVar
     - What it syncs
   * - ``synchronizeSettings``
     - Master switch: whether client settings are stored on and restored from
       the server at all.
   * - ``synchronizeConfig``
     - Account and character CVars (``config-cache.wtf``).
   * - ``synchronizeBindings``
     - Key bindings (``bindings-cache.wtf``).
   * - ``synchronizeMacros``
     - Macros (``macros-cache.txt``; not managed by this collection).

Blizzard does not document these CVars officially; the descriptions above are
the commonly documented behaviour. The ``cache.md5`` file next to the cached
files appears to be the client's bookkeeping for this sync. This collection
leaves ``cache.md5`` alone.

wow_client_server_sync
----------------------

``wow_client_server_sync`` sets the CVars listed in
``wow_client_server_sync_cvars`` (the four above):

unset or ``null`` (default)
  The role leaves them alone and does not touch ``Config.wtf`` for this.

``false``
  Sets them to ``0``. The client then keeps these settings only in the local
  files, so the files managed here stay the source of truth and a stale
  server copy cannot come back over them on the next login. The catch:
  changes no longer follow your account to another PC through Blizzard.
  Running the role on each PC replaces that.

``true``
  Sets them to ``1``, the game's default. The server copy may then win over
  what this collection wrote.

.. code-block:: yaml

   wow_client_server_sync: false

Chat window sync (``synchronizeChatFrames``) is not in the list; set it with
``wow_client_config`` if you want to:

.. code-block:: yaml

   wow_client_config:
     synchronizeChatFrames: 0
