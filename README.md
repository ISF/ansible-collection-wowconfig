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

## What it manages (v0.2)

| What | File | Variable |
|---|---|---|
| Character settings (CVars) | `WTF/Account/<account>/<realm>/<character>/config-cache.wtf` | `wow_client_characters[].options`, `wow_client_character_defaults.options` |
| Character key bindings | `…/<realm>/<character>/bindings-cache.wtf` | `wow_client_characters[].bindings`, `.modified_clicks`, `wow_client_character_defaults.bindings`, `.modified_clicks` |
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
- filter `wowconfig.client.wtf_drop_state`: drop the CVars that hold UI
  state rather than settings (see [Exporting](#exporting-what-you-have)).
- filter `wowconfig.client.wtf_common`: split a list of mappings into the
  entries they all share and the rest of each.
- `examples/export_all.yml`: print the whole install (client-wide, account,
  every character) as ready-to-paste role variables.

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

To start from what you already have, see
[Exporting what you have](#exporting-what-you-have).

See `examples/` and `roles/wow_client/meta/argument_specs.yml` (or
`ansible-doc -t role wowconfig.client.wow_client`) for all variables.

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
`modified_clicks` (all optional) that apply to every character in
`wow_client_characters`. For each character they are combined with its own
entries, key by key, and the character's value wins (`null` in the character
still removes the line).

Defaults never create a file; they only update a file that exists:

- **Options** go into the character's `config-cache.wtf` (with the
  character's `options_mode`, `merge` by default). The game writes that file
  for every character that has logged in, so in practice this always applies.
  If the character sets `options` itself, the file is created when missing.
- **Bindings and modified clicks** from the defaults alone (the character
  sets neither `bindings` nor `modified_clicks`) only update a character's
  **own** `bindings-cache.wtf` if it already has one. They never create it,
  because creating it switches the character to "Character Specific Key
  Bindings". If the character sets `bindings` or `modified_clicks` itself,
  the file is created as before (seeded per `bindings_seed`), with the
  defaults merged in.

So a character without its own bindings file keeps using the **account**
bindings (`wow_client_account_bindings`). To apply a binding everywhere, put
it in both places, e.g. with a YAML anchor:

```yaml
wow_client_account_bindings: &common_bindings
  "`": INTERACTTARGET
  "'": TOGGLEAUTORUN

wow_client_character_defaults:
  options:
    showQuestLevel: 1
  bindings: *common_bindings     # characters with their own bindings file
  # or merge more in:  bindings: "{{ wow_client_account_bindings | combine({'V': 'JUMP'}) }}"

wow_client_characters:
  - realm: Realm
    name: Charname               # gets showQuestLevel and, if it has its own file, the bindings
  - realm: Realm
    name: Altname
    options:
      showQuestLevel: 0          # the character wins
```

### Missing characters

The game creates a character's folder (`WTF/Account/<account>/<realm>/<name>`)
on the character's first login on that install, so a character list shared
between several PCs usually names characters some PCs have never seen.
Before writing anything, the role checks each character's folder (one `stat`
per character):

- `wow_client_missing_characters: skip` (default): the character is left
  alone and nothing is created for it. The run prints one line per such
  character, in the task "Skip characters without a folder":
  `Realm/Name: character folder not found (not created yet on this install), skipped`.
- `wow_client_missing_characters: fail`: the run fails before anything is
  written, listing the missing `realm/name`s. Useful to catch typos.

## Exporting what you have

`examples/export_all.yml` reads the whole install, read-only, and prints
ready-to-paste variables: `wow_client_config` (from `Config.wtf`),
`wow_client_account_options`, `wow_client_account_bindings`,
`wow_client_account_modified_clicks`, `wow_client_character_defaults` and
`wow_client_characters` (every character folder found, each with only what it
does not share with the defaults).

```sh
ANSIBLE_CALLBACK_RESULT_FORMAT=yaml \
  ansible-playbook -i inventory examples/export_all.yml --limit gaming-pc \
  -e export_file=/tmp/wow-vars.yml      # optional: also write the YAML on the controller
```

It needs `wow_client_install_dir` and `wow_client_account` (and
`wow_client_flavor`, default `_retail_`) from the inventory or `-e`. Optional:
`export_extra_state_patterns` (more CVar regexes to leave out) and
`export_redact` (CVar regexes whose values must never be printed; default any
name containing `account`).

- `wow_client_character_defaults.options` holds the options common to every
  character that has a `config-cache.wtf`; `.bindings` and `.modified_clicks`
  the ones common to every character with its **own** `bindings-cache.wtf`.
  Characters without their own bindings file get no `bindings` key, so they
  keep using the account bindings.
- CVars that hold UI state rather than settings are left out (filter
  `wowconfig.client.wtf_drop_state`): tracked quests, collapsed headers,
  saved camera position, tutorial and "seen" flags, journal and collection
  filters, last-used choices, caches, and the login/account/realm CVars of
  `Config.wtf`. The list, with a comment per group, is `STATE_CVAR_PATTERNS`
  in `plugins/plugin_utils/wtf.py`. Names are matched case-insensitively
  against the whole name.
- The result is faithful: applying it with `--check` reports no changes.

Trim it to what you care about. `examples/export.yml` does the same for one
character (`-e realm=Realm -e character=Charname`), without defaults.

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
- **Missing characters are skipped, never created.** The game creates a
  character's folder on its first login. A character whose folder does not
  exist is skipped with one line of output (or, with
  `wow_client_missing_characters: fail`, fails the run before anything is
  written); no stray folder is ever created. See
  [Missing characters](#missing-characters).
- **Defaults never create files.** `wow_client_character_defaults` only
  updates files that exist; in particular it never turns on character-specific
  key bindings. See [Character defaults](#character-defaults).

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
