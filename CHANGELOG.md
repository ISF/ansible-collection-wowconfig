# isf\.wowconfig Release Notes

**Topics**

- <a href="#v0-3-0">v0\.3\.0</a>
    - <a href="#release-summary">Release Summary</a>
    - <a href="#minor-changes">Minor Changes</a>
    - <a href="#breaking-changes--porting-guide">Breaking Changes / Porting Guide</a>
- <a href="#v0-2-0">v0\.2\.0</a>
    - <a href="#release-summary-1">Release Summary</a>
    - <a href="#minor-changes-1">Minor Changes</a>
    - <a href="#new-plugins">New Plugins</a>
        - <a href="#filter">Filter</a>
- <a href="#v0-1-0">v0\.1\.0</a>
    - <a href="#release-summary-2">Release Summary</a>
    - <a href="#new-plugins-1">New Plugins</a>
        - <a href="#filter-1">Filter</a>
    - <a href="#new-modules">New Modules</a>
    - <a href="#new-roles">New Roles</a>

<a id="v0-3-0"></a>
## v0\.3\.0

<a id="release-summary"></a>
### Release Summary

The collection is renamed to <code>isf\.wowconfig</code> and gets a documentation site \(<code>docs/docsite/</code>\)\, a changelog and a release workflow that attaches the collection tarball to a GitHub release\. It is distributed from GitHub only \(git or the release tarball\)\, not through Ansible Galaxy\.

<a id="minor-changes"></a>
### Minor Changes

* Documentation \- collection docs site under <code>docs/docsite/</code> \(getting started\, inventory layout\, importing an existing install\, safety\, server sync\, troubleshooting\)\, complete role argument specs with examples\, and a changelog maintained with antsibull\-changelog\.

<a id="breaking-changes--porting-guide"></a>
### Breaking Changes / Porting Guide

* The collection is renamed from <code>wowconfig\.client</code> to <code>isf\.wowconfig</code>\. Use <code>isf\.wowconfig\.wow\_client</code>\, <code>isf\.wowconfig\.wtf\_file</code> and <code>isf\.wowconfig\.wtf\_cvars</code> \(and so on\) instead of the <code>wowconfig\.client\.\*</code> names\, and uninstall the old collection\. Role and variable names \(<code>wow\_client</code>\, <code>wow\_client\_\*</code>\) are unchanged\.

<a id="v0-2-0"></a>
## v0\.2\.0

<a id="release-summary-1"></a>
### Release Summary

Character defaults\, skipping characters that do not exist on an install\, and exporting a whole install as role variables\. Still published as <code>wowconfig\.client</code>\.

<a id="minor-changes-1"></a>
### Minor Changes

* examples/export\_all\.yml \- export <code>Config\.wtf</code>\, the account and every character as ready\-to\-paste role variables\, with the entries shared by all characters moved into <code>wow\_client\_character\_defaults</code>\. Applying the result changes nothing\, and account CVars are never printed\.
* wow\_client role \- new variable <code>wow\_client\_character\_defaults</code> \(<code>options</code>\, <code>bindings</code>\, <code>modified\_clicks</code>\) combined with each character\'s own entries\, the character\'s values winning\. Defaults never create a file\, so they never turn on character\-specific key bindings\.
* wow\_client role \- new variable <code>wow\_client\_missing\_characters</code> \(<code>skip</code> or <code>fail</code>\, default <code>skip</code>\)\. Before writing anything the role checks each character\'s folder\; missing characters are skipped with one line each and never created\, or the run fails\.
* wtf\_file \- new option <code>create</code>\. With <code>create\=false</code> a missing file is skipped instead of created\. An existing file no longer needs a stat of its parent directory\.

<a id="new-plugins"></a>
### New Plugins

<a id="filter"></a>
#### Filter

* isf\.wowconfig\.wtf\_common \- Split mappings into their common entries and the rest
* isf\.wowconfig\.wtf\_drop\_state \- Drop World of Warcraft CVars that hold UI state\, not settings

<a id="v0-1-0"></a>
## v0\.1\.0

<a id="release-summary-2"></a>
### Release Summary

Initial release\, published as <code>wowconfig\.client</code>\. Manages World of Warcraft client settings \(CVars\) and key bindings in the <code>WTF</code> folder\, per character\, per account and client\-wide\, on Windows\, macOS and Linux\. Refuses to run while the game is running\, re\-checks each file right before writing\, supports check mode and diff\, and redacts account CVars in diffs\. It takes no backups\; backing up <code>WTF</code> is left to the user\. Blizzard\'s server sync CVars are left alone unless <code>wow\_client\_server\_sync</code> is set\.

<a id="new-plugins-1"></a>
### New Plugins

<a id="filter-1"></a>
#### Filter

* isf\.wowconfig\.wtf\_bindings \- Parse a World of Warcraft WTF file
* isf\.wowconfig\.wtf\_cvars \- Parse a World of Warcraft WTF file

<a id="new-modules"></a>
### New Modules

* isf\.wowconfig\.wtf\_file \- Manage settings and key bindings in World of Warcraft WTF files

<a id="new-roles"></a>
### New Roles

* isf\.wowconfig\.wow\_client \- World of Warcraft client settings and key bindings as code
