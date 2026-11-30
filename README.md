# wowconfig.client: World of Warcraft client config as code

An Ansible collection that manages World of Warcraft **client** settings
and key bindings from inventory variables: per character, per account,
and client-wide. Windows is the primary target. macOS and Linux (Wine)
installs work too, because the same code handles all of them.

> **Warning: this edits the game client's files.** It writes to the
> `WTF` folder of your WoW install, the same files the game itself writes
> when you change settings or key bindings in game. A mistake can reset a
> character's key bindings or settings. **This collection does not back up
> anything: back up your `WTF` folder yourself** before the first real run (and
> whenever you want a restore point), and try it with `--check --diff` first.
> See [Safety](#safety).

> **Terms of service.** This collection only writes the client's own plain-text
> config files, while the game is closed. It does not read or modify game
> memory, the game executable, network traffic or add-on code, and it does not
> automate gameplay. That is the same thing you do by hand when you copy a
> `WTF` folder to a new PC, which Blizzard's own support articles describe. As
> far as the author understands, that does not conflict with Blizzard's terms
> of use. This is not legal advice, and Blizzard is not affiliated with or
> endorsing this project. Use it at your own risk.

## Scope

The collection only edits the game client's config files (and creates a
character's own bindings file when asked to). It does not install the game
or add-ons, does not take backups, and does not copy anything off the
machine. Backups, versioning and syncing between machines are left to you.

## What it manages (v0.1)

| What | File | Variable |
|---|---|---|
| Character settings (CVars) | `WTF/Account/<account>/<realm>/<character>/config-cache.wtf` | `wow_client_characters[].options` |
| Character key bindings | `…/<realm>/<character>/bindings-cache.wtf` | `wow_client_characters[].bindings`, `.modified_clicks` |
| Account settings | `WTF/Account/<account>/config-cache.wtf` | `wow_client_account_options` |
| Account key bindings | `WTF/Account/<account>/bindings-cache.wtf` | `wow_client_account_bindings`, `wow_client_account_modified_clicks` |
| Client-wide CVars | `WTF/Config.wtf` | `wow_client_config` |
| Blizzard server sync on/off | `WTF/Config.wtf` | `wow_client_server_sync` |

Content:

- role `wowconfig.client.wow_client`: the entry point described below.
- module `wowconfig.client.wtf_file`: merge or replace entries in one WTF
  file. The role uses it, and you can use it directly.
- filters `wowconfig.client.wtf_cvars`, `wowconfig.client.wtf_bindings`:
  parse a file into data. `examples/export.yml` uses them to print a
  character's current settings and bindings as role variables.

## Quick start

```sh
ansible-galaxy collection install ansible.windows   # for Windows targets
# from a checkout (not on Galaxy yet):
ansible-galaxy collection build && ansible-galaxy collection install wowconfig-client-*.tar.gz
```

```yaml
# host_vars/gaming-pc.yml
wow_client_install_dir: 'C:/Program Files (x86)/World of Warcraft'
wow_client_flavor: _retail_          # _classic_, _classic_era_, _ptr_, _forever_, ...
wow_client_account: '12345678#1'     # folder under WTF/Account/
wow_client_server_sync: false        # optional, see "Server sync"; unset = leave alone

wow_client_characters:
  - realm: Realm                     # folder names under WTF/Account/<account>/
    name: Charname
    options:
      showQuestLevel: 1
    bindings:
      CTRL-1: MULTIACTIONBAR2BUTTON1
      "'": TOGGLEAUTORUN
      BUTTON4: NONE                  # unbind a key that has a default
    modified_clicks:
      SELFCAST: NONE
```

```yaml
# playbook.yml
- hosts: gaming-pc
  gather_facts: false
  roles:
    - wowconfig.client.wow_client
```

```sh
ansible-playbook playbook.yml --check --diff    # what would change
ansible-playbook playbook.yml                   # with the game closed
```

To start from what a character already has:

```sh
ANSIBLE_CALLBACK_RESULT_FORMAT=yaml ansible-playbook -i inventory examples/export.yml -e realm=Realm -e character=Charname
```

Copy the settings you care about into inventory. `config-cache.wtf` also holds
client state such as tracked quests, collapsed headers and camera position,
which you usually do not want to pin.

See `examples/` and `roles/wow_client/meta/argument_specs.yml` (or
`ansible-doc -t role wowconfig.client.wow_client`) for all variables.

## Semantics

**Merge (default) or replace**, per file (`options_mode`, `bindings_mode`,
`wow_client_account_*_mode`):

- `merge`: managed entries are updated in place and missing ones are
  appended. Every other line stays byte for byte, including the raw control
  bytes the client stores in some values.
- `replace`: also drops every unmanaged entry. For bindings that means the
  game's default for every unlisted key, because the file only stores the
  differences from the defaults. For `config-cache.wtf` it drops tracked
  quests, camera position and so on, so prefer `merge` there.

**Values**:

- `null` removes the line, so the game falls back to its default.
- For bindings, `NONE` explicitly unbinds a key that has a default.
- Booleans are written as `1`/`0`.
- A value cannot contain `"` or a newline, because the format has no escaping.
- CVar names are case-insensitive, as in the game, and the file's spelling
  is kept.
- Key chords are upper-cased and their modifiers ordered `ALT-CTRL-SHIFT-META-`,
  as the game writes them. `CTRL--` is Ctrl + minus.

**Character bindings vs account bindings.** A character with its own
`bindings-cache.wtf` uses it *instead of* the account file ("Character
Specific Key Bindings" in game). When the role creates that file for a
character that has none yet, it starts from the account file
(`bindings_seed: account`, the default), so the character keeps the account
bindings plus the managed ones. With `bindings_seed: none` it starts empty,
which means game defaults plus the managed bindings.

### Server sync

By default the game keeps a copy of your settings, key bindings and macros
on Blizzard's servers, in addition to the local files, and on login it may
restore that server copy over the local files. That copy is controlled by
client-wide CVars in `WTF/Config.wtf` (all default to `1`, meaning on):

| CVar | What it syncs |
|---|---|
| `synchronizeSettings` | Master switch: whether client settings are stored on and restored from the server at all. |
| `synchronizeConfig` | Account and character CVars, i.e. `config-cache.wtf`. |
| `synchronizeBindings` | Key bindings, i.e. `bindings-cache.wtf`. |
| `synchronizeMacros` | Macros (`macros-cache.txt`; not managed by this collection). |

Blizzard does not document these CVars officially; the descriptions above
are the commonly documented behaviour. The `cache.md5` file next to the
cached files appears to be the client's bookkeeping for this sync.

`wow_client_server_sync` sets the four CVars listed in
`wow_client_server_sync_cvars`:

- **unset / `null` (default)**: the role leaves them alone and does not touch
  `Config.wtf` for this at all.
- **`false`**: sets them to `0`. The client then keeps these settings only in
  the local files, so the files managed here stay the source of truth and a
  stale server copy cannot come back over them on the next login. The
  catch: changes no longer follow your account to another PC through
  Blizzard.
- **`true`**: sets them to `1`, the game's default. The server copy may then
  win over what this collection wrote.

Chat window sync (`synchronizeChatFrames`) is not in that list; set it with
`wow_client_config` if you want to.

## Safety

- **No backups.** The collection does not copy files before changing them;
  that is deliberately left to you. Back up `<install>/<flavor>/WTF` (the game
  must be closed) before the first real run and keep your own copies. Without
  a backup, the only way back from a bad `replace` run is to fix the
  variables and rerun, or redo the settings in game.
- **Fails if the game is running.** The game rewrites these files when it
  exits, so it must be closed. The role checks the process list first
  (`Wow`, `WowClassic`, `World of Warcraft`, …; see
  `wow_client_process_names`). Right before writing, the module also checks
  that the file has not changed since it was read, and fails without
  writing if it has.
- **Idempotent.** A second run changes nothing and reports `ok`. Unchanged
  files are never rewritten.
- **Check mode and diff.** `--check --diff` shows exactly which lines would
  change. Values of CVars whose names contain `account` (such as
  `accountName`) are shown as `<redacted>` in diffs; see `diff_redact`.
- **Missing characters fail.** The game creates a character's folder on its
  first login. A typo in `realm`/`name` fails with a message instead of
  creating a stray folder.

## Design

All parsing and merging is plain Python in `plugins/plugin_utils/wtf.py`
and runs **on the controller**, called from the `wtf_file` action plugin. The
target only runs stock modules: `stat`/`slurp` to read and `copy` to
write. On Windows those are the `ansible.windows`
versions.

Why not a PowerShell module? Windows modules must be PowerShell, so the
format logic would exist twice (PowerShell for Windows, Python for
macOS/Linux) and the PowerShell copy would be hard to unit-test. With an
action plugin, one implementation, covered by pytest against files in the
client's format, serves every platform. File contents travel as files and base64, never
as module-argument strings, so the control bytes some values contain survive
unchanged, and PowerShell 5.1 encoding pitfalls (BOMs) don't apply.

## File formats (as observed on a live client, 2026)

- `Config.wtf` and `config-cache.wtf`: one `SET name "value"` per line, CRLF
  line endings with a trailing CRLF, no BOM. Some values contain raw control
  bytes (e.g. `\x02` in `closedInfoFrames`).
- `bindings-cache.wtf`: `bind KEY ACTION` and `modifiedclick MODIFIER ACTION`
  lines, CRLF, no header line. Only bindings that differ from the defaults
  are listed. `ACTION` may contain spaces (`SPELL …`, `MACRO …`).
- Next to them, `cache.md5` records an MD5 and a timestamp per file. It
  appears to be the client's server-sync bookkeeping. This collection leaves
  it alone.
- Realm folders can be numeric and character folders can carry more than
  the plain name (e.g. `1234/Name-Suffix` on some flavors). Use the folder names
  exactly as they appear.

## Development

```sh
make unit          # pytest: format parsing/merging
make integration   # the action plugin and role against localhost, in a temp dir (needs ansible.windows installed)
make sanity        # ansible-test sanity --venv (copies the tree into an ansible_collections/ layout)
make hooks         # install the pre-push hook that refuses direct pushes to main
```

The test fixtures are synthetic files in the client's format (CRLF, no BOM,
raw `\x02` bytes in some values), written by `tests/unit/fixtures/generate.py`
into the unit and integration fixture folders. Do not commit files copied
from a real install: they contain account, realm and character names.

CI (`.github/workflows/ci.yml`) runs the unit tests, `ansible-test sanity`
and the local integration targets on every push and pull request. Changes
go through pull requests; `main` only moves by merging one.

## License

GPL-3.0-or-later, see [COPYING](COPYING).
