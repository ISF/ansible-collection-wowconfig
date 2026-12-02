# isf.wowconfig: World of Warcraft client config as code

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
> See [Safety](docs/docsite/rst/safety.rst).

> **Terms of service.** This collection only writes the client's own plain-text
> config files, while the game is closed. It does not read or modify game
> memory, the game executable, network traffic or add-on code, and it does not
> automate gameplay. That is the same thing you do by hand when you copy a
> `WTF` folder to a new PC, which Blizzard's own support articles describe. As
> far as the author understands, that does not conflict with Blizzard's terms
> of use. This is not legal advice, and Blizzard is not affiliated with or
> endorsing this project. Use it at your own risk.

> **Status / support.** A personal project, maintained on a best-effort
> basis. Issues and pull requests are welcome in the
> [issue tracker](https://github.com/ISF/ansible-collection-wowconfig/issues).

## Documentation

The guides live in [`docs/docsite/rst/`](docs/docsite/rst/):
[Getting started](docs/docsite/rst/getting_started.rst),
[Inventory layout](docs/docsite/rst/inventory.rst),
[Importing an existing install](docs/docsite/rst/importing.rst),
[Safety](docs/docsite/rst/safety.rst),
[Server sync](docs/docsite/rst/server_sync.rst),
[Troubleshooting](docs/docsite/rst/troubleshooting.rst),
[Terms of service](docs/docsite/rst/terms_of_service.rst).
Module, filter and role reference: `ansible-doc isf.wowconfig.wtf_file`,
`ansible-doc -t filter isf.wowconfig.wtf_cvars`,
`ansible-doc -t role isf.wowconfig.wow_client`. Changes per release:
[CHANGELOG.md](CHANGELOG.md).

## Scope

The collection only edits the game client's config files (and creates a
character's own bindings file when asked to). It does not install the game
or add-ons, does not take backups, and does not copy anything off the
machine. Backups, versioning and syncing between machines are left to you.

## What it manages

| What | File | Variable |
|---|---|---|
| Character settings (CVars) | `WTF/Account/<account>/<realm>/<character>/config-cache.wtf` | `wow_client_characters[].options`, `wow_client_character_defaults.options` |
| Character key bindings | `…/<realm>/<character>/bindings-cache.wtf` | `wow_client_characters[].bindings`, `.modified_clicks`, `wow_client_character_defaults.bindings`, `.modified_clicks` |
| Account settings | `WTF/Account/<account>/config-cache.wtf` | `wow_client_account_options` |
| Account key bindings | `WTF/Account/<account>/bindings-cache.wtf` | `wow_client_account_bindings`, `wow_client_account_modified_clicks` |
| Client-wide CVars | `WTF/Config.wtf` | `wow_client_config` |
| Blizzard server sync on/off | `WTF/Config.wtf` | `wow_client_server_sync` |

Content:

- role `isf.wowconfig.wow_client`: the entry point described below.
- module `isf.wowconfig.wtf_file`: merge or replace entries in one WTF
  file. The role uses it, and you can use it directly.
- filters `isf.wowconfig.wtf_cvars`, `isf.wowconfig.wtf_bindings`:
  parse a file into data. `examples/export.yml` uses them to print a
  character's current settings and bindings as role variables.
- filter `isf.wowconfig.wtf_drop_state`: drop the CVars that hold UI
  state rather than settings (see [Exporting](#exporting-what-you-have)).
- filter `isf.wowconfig.wtf_common`: split a list of mappings into the
  entries they all share and the rest of each.
- `examples/export_all.yml`: print the whole install (client-wide, account,
  every character) as ready-to-paste role variables.

## Quick start

The collection is distributed from GitHub only (not Ansible Galaxy). Install
a release from git, or download the tarball from the
[releases page](https://github.com/ISF/ansible-collection-wowconfig/releases):

```sh
ansible-galaxy collection install git+https://github.com/ISF/ansible-collection-wowconfig.git,v0.3.0
# or: ansible-galaxy collection install isf-wowconfig-0.3.0.tar.gz
```

This also installs `ansible.windows`, needed for Windows targets. See
[Getting started](docs/docsite/rst/getting_started.rst) for Windows prerequisites
and the first run.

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
    - isf.wowconfig.wow_client
```

```sh
ansible-playbook playbook.yml --check --diff    # what would change
ansible-playbook playbook.yml                   # with the game closed
```

To start from what you already have, see
[Importing an existing install](docs/docsite/rst/importing.rst).

See `examples/` and `roles/wow_client/meta/argument_specs.yml` (or
`ansible-doc -t role isf.wowconfig.wow_client`) for all variables.

## Variables

| Variable | Default | Meaning |
|---|---|---|
| `wow_client_install_dir` | installer default for the platform | Game folder (holding `_retail_` etc.). |
| `wow_client_flavor` | `_retail_` | Flavor folder: `_retail_`, `_classic_`, `_classic_era_`, `_ptr_`, `_forever_`, … |
| `wow_client_account` | `""` | Folder under `WTF/Account/`. Required for account and character settings. |
| `wow_client_characters` | `[]` | Characters: `realm`, `name`, and optionally `options`, `options_mode`, `bindings`, `modified_clicks`, `bindings_mode`, `bindings_seed`. |
| `wow_client_character_defaults` | `{}` | `options`, `bindings`, `modified_clicks` applied to every character; the character's own entries win. See [Character defaults](#character-defaults). |
| `wow_client_missing_characters` | `skip` | `skip` or `fail`: what to do with a character whose folder does not exist. See [Missing characters](#missing-characters). |
| `wow_client_account_options` / `_mode` | `{}` / `merge` | Account `config-cache.wtf`. |
| `wow_client_account_bindings`, `wow_client_account_modified_clicks` / `wow_client_account_bindings_mode` | `{}`, `{}` / `merge` | Account `bindings-cache.wtf`. |
| `wow_client_config` | `{}` | Client-wide CVars in `Config.wtf`. |
| `wow_client_server_sync` | `null` | See [Server sync](#server-sync). |
| `wow_client_server_sync_cvars` | the four `synchronize*` CVars | CVars set by `wow_client_server_sync`. |
| `wow_client_fail_if_running` / `wow_client_process_names` | `true` / `Wow`, `WowClassic`, … | Fail when the game is running. |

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

### Character defaults

`wow_client_character_defaults` holds `options`, `bindings` and
`modified_clicks` applied to every character; the character's own entries
win, key by key. Defaults never create a file, so they never switch a
character to "Character Specific Key Bindings"; put bindings meant for
everyone in `wow_client_account_bindings` too (a YAML anchor avoids writing
them twice). See [Inventory layout](docs/docsite/rst/inventory.rst).

### Missing characters

A character whose folder does not exist on this install (it was never logged
in here) is skipped with one line of output, never created
(`wow_client_missing_characters: skip`, the default), or fails the run before
anything is written (`fail`). See [Safety](docs/docsite/rst/safety.rst).

## Exporting what you have

`examples/export_all.yml` reads the whole install, read-only, and prints
ready-to-paste variables (client-wide, account, every character, with the
shared entries in `wow_client_character_defaults`). Applying the result with
`--check` reports no changes. See
[Importing an existing install](docs/docsite/rst/importing.rst).

```sh
ANSIBLE_CALLBACK_RESULT_FORMAT=yaml \
  ansible-playbook -i inventory examples/export_all.yml --limit gaming-pc
```

## Server sync

By default the game keeps a copy of settings, key bindings and macros on
Blizzard's servers and may restore it over the local files on login.
`wow_client_server_sync: false` turns that off (the four `synchronize*` CVars
in `Config.wtf`), so the managed files stay the source of truth; unset leaves
them alone. See [Server sync](docs/docsite/rst/server_sync.rst).

## Safety

- **No backups.** Back up `<install>/<flavor>/WTF` yourself (game closed)
  before the first real run.
- **Fails if the game is running**, and each file is re-checked right before
  writing.
- **Idempotent**, with full `--check --diff` support; account CVars are
  redacted in diffs.
- **Missing characters are skipped, never created; defaults never create
  files.**

Details in [Safety](docs/docsite/rst/safety.rst); common errors in
[Troubleshooting](docs/docsite/rst/troubleshooting.rst).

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
make docs-lint     # antsibull-docs lint-collection-docs (needs antsibull-docs)
make docs DEST=dir # build the HTML docs site into dir/html (needs antsibull-docs, sphinx-ansible-theme)
make hooks         # install the pre-push hook that refuses direct pushes to main
```

Every change that users should know about gets a changelog fragment; see
[CONTRIBUTING.md](CONTRIBUTING.md).

The test fixtures are synthetic files in the client's format (CRLF, no BOM,
raw `\x02` bytes in some values), written by `tests/unit/fixtures/generate.py`
into the unit and integration fixture folders. Do not commit files copied
from a real install: they contain account, realm and character names.

CI (`.github/workflows/ci.yml`) runs the unit tests, `ansible-test sanity`,
the local integration targets (also on the oldest supported ansible-core,
2.16), the docs lint and `antsibull-changelog lint` on every push and pull
request. Pushing a `v*` tag runs `.github/workflows/release.yml`, which
builds the collection and attaches the tarball to a GitHub release. Changes
go through pull requests; `main` only moves by merging one.

## License

GPL-3.0-or-later, see [COPYING](COPYING).
