# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Parse, merge and render World of Warcraft client config ("WTF") files.

Controller-side only (plugin_utils): used by the ``wtf_file`` action plugin
and the ``parse_*`` filters, and importable from plain pytest. No Ansible
imports.

Everything works on ``bytes``. The files are ASCII in practice, but
``config-cache.wtf`` values carry raw control bytes (e.g. ``\\x02`` in
``closedInfoFrames``) that must survive byte for byte. Unmanaged lines are
never decoded or re-rendered, so a merge only touches the lines it manages.

Formats (as written by the client, verified on a live install):

* ``Config.wtf``, ``config-cache.wtf``: one ``SET <name> "<value>"`` per
  line. No escaping exists, so a value cannot contain ``"`` or a newline.
  CVar names are case-insensitive in the client.
* ``bindings-cache.wtf``: ``bind <KEY> <ACTION>`` and
  ``modifiedclick <MODIFIER> <ACTION>`` lines. ``<ACTION>`` may contain
  spaces (``SPELL Fishing``, ``MACRO Name``). The file only lists bindings
  that differ from the client defaults; ``bind <KEY> NONE`` unbinds a
  default.
* CRLF line endings, a trailing CRLF, no BOM.
"""

import re

CRLF = b"\r\n"
LF = b"\n"

MODES = ("merge", "replace")

# Order the client uses when it writes key chords (ALT-CTRL-SHIFT-META-KEY).
MODIFIER_ORDER = ("ALT", "CTRL", "SHIFT", "META")

_SET_RE = re.compile(rb'^SET (\S+) "(.*)"$', re.DOTALL)
_LINE_SPLIT_RE = re.compile(rb"\r?\n")


class WTFError(ValueError):
    """Invalid input for a WTF file (bad value, key or option)."""


# --------------------------------------------------------------------------
# Lines
# --------------------------------------------------------------------------

def detect_newline(data):
    """Return the newline style of ``data``; CRLF (the client's) by default."""
    if CRLF in data:
        return CRLF
    if LF in data:
        return LF
    return CRLF


def split_lines(data):
    """Split ``data`` into lines without terminators."""
    if not data:
        return []
    lines = _LINE_SPLIT_RE.split(data)
    if lines and lines[-1] == b"":
        lines.pop()
    return lines


def join_lines(lines, newline=CRLF):
    """Join lines with ``newline``, with a trailing newline like the client."""
    if not lines:
        return b""
    return newline.join(lines) + newline


# --------------------------------------------------------------------------
# Value / key normalization
# --------------------------------------------------------------------------

def _to_bytes(value, what):
    if isinstance(value, bytes):
        out = value
    else:
        out = str(value).encode("utf-8")
    if b"\r" in out or b"\n" in out:
        raise WTFError("%s must not contain a newline: %r" % (what, value))
    return out


def cvar_value(value, name="value"):
    """Normalize a CVar value to the bytes written between the quotes.

    ``None`` means "remove the line" (back to the client default) and is
    returned unchanged. Booleans become ``1``/``0`` (the client's
    convention); numbers are written with ``str()``.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        return b"1" if value else b"0"
    out = _to_bytes(value, "CVar %s" % name)
    if b'"' in out:
        raise WTFError('CVar %s: the WTF format cannot store a double quote: %r' % (name, value))
    return out


def cvar_name(name):
    out = _to_bytes(name, "CVar name").strip()
    if not out or re.search(rb'[\s"]', out):
        raise WTFError("invalid CVar name: %r" % (name,))
    return out


def binding_key(key):
    """Canonical key chord: upper case, modifiers in the client's order.

    ``ctrl-shift-1`` -> ``CTRL-SHIFT-1``; ``shift-ctrl-1`` -> ``CTRL-SHIFT-1``;
    ``CTRL--`` (Ctrl + minus) stays ``CTRL--``.
    """
    raw = _to_bytes(key, "binding key").strip().upper()
    if not raw or b" " in raw:
        raise WTFError("invalid binding key: %r" % (key,))
    mods = set()
    rest = raw
    while True:
        for mod in MODIFIER_ORDER:
            prefix = mod.encode("ascii") + b"-"
            if rest.startswith(prefix) and len(rest) > len(prefix):
                mods.add(mod)
                rest = rest[len(prefix):]
                break
        else:
            break
    ordered = [m.encode("ascii") for m in MODIFIER_ORDER if m in mods]
    return b"-".join(ordered + [rest])


def binding_action(action, key="?"):
    """Normalize a binding action. ``None`` = remove the line (client default)."""
    if action is None:
        return None
    out = _to_bytes(action, "binding action for %s" % key).strip()
    if not out:
        raise WTFError("empty binding action for key %s (use NONE to unbind)" % (key,))
    return out


def click_modifier(modifier, action="?"):
    if modifier is None:
        return None
    out = _to_bytes(modifier, "modifier for %s" % action).strip().upper()
    if not out or b" " in out:
        raise WTFError("invalid modifier for modifiedclick %s: %r" % (action, modifier))
    return out


def click_action(action):
    out = _to_bytes(action, "modifiedclick action").strip().upper()
    if not out or b" " in out:
        raise WTFError("invalid modifiedclick action: %r" % (action,))
    return out


# --------------------------------------------------------------------------
# Entries: (kind, ident) identifies a line; value is compared for changes.
# --------------------------------------------------------------------------

class Entry(object):
    __slots__ = ("kind", "ident", "label", "value", "spelling")

    def __init__(self, kind, ident, label, value, spelling):
        self.kind = kind          # "set" | "bind" | "modifiedclick"
        self.ident = ident        # normalized identity (bytes)
        self.label = label        # as written in the file (bytes)
        self.value = value        # bytes
        self.spelling = spelling  # bytes; name/key as written

    @property
    def key(self):
        return (self.kind, self.ident)


def parse_cvar_line(line):
    m = _SET_RE.match(line)
    if not m:
        return None
    name, value = m.group(1), m.group(2)
    return Entry("set", name.lower(), name, value, name)


def parse_binding_line(line):
    parts = line.split(b" ", 2)
    if len(parts) == 3 and parts[0] == b"bind":
        try:
            ident = binding_key(parts[1])
        except WTFError:
            return None
        return Entry("bind", ident, parts[1], parts[2], parts[1])
    if len(parts) == 3 and parts[0] == b"modifiedclick" and b" " not in parts[2]:
        # modifiedclick <MODIFIER> <ACTION>: identity is the action.
        return Entry("modifiedclick", parts[2].upper(), parts[2], parts[1], parts[2])
    return None


def render_cvar(spelling, value):
    return b"SET " + spelling + b' "' + value + b'"'


def render_bind(key, action):
    return b"bind " + key + b" " + action


def render_modifiedclick(action, modifier):
    return b"modifiedclick " + modifier + b" " + action


# --------------------------------------------------------------------------
# Generic merge
# --------------------------------------------------------------------------

class Managed(object):
    """One managed line: identity, desired value (None = absent), renderer."""
    __slots__ = ("kind", "ident", "spelling", "value", "render")

    def __init__(self, kind, ident, spelling, value, render):
        self.kind = kind
        self.ident = ident
        self.spelling = spelling
        self.value = value
        self.render = render

    @property
    def key(self):
        return (self.kind, self.ident)


def _label(kind, spelling):
    if kind == "set":
        return "SET " + spelling.decode("utf-8", "backslashreplace")
    return kind + " " + spelling.decode("utf-8", "backslashreplace")


def _merge(data, parse, managed, mode):
    """Apply ``managed`` (ordered list of Managed) to ``data``.

    merge:   managed lines are updated in place, missing ones appended,
             ``None`` values removed; everything else is kept verbatim.
    replace: like merge, but every parsed line (SET / bind / modifiedclick)
             that is not managed is dropped. Lines the parser does not
             understand are kept.

    Returns ``(new_bytes, changes)``; ``changes`` has ``added``,
    ``updated`` and ``removed`` lists of human-readable labels.
    """
    if mode not in MODES:
        raise WTFError("mode must be one of %s, got %r" % (", ".join(MODES), mode))
    newline = detect_newline(data)
    wanted = {}
    for item in managed:
        if item.key in wanted:
            raise WTFError("%s is given twice (names/keys are case-insensitive)"
                           % _label(item.kind, item.spelling))
        wanted[item.key] = item

    changes = {"added": [], "updated": [], "removed": []}
    out = []
    seen = set()
    for line in split_lines(data):
        entry = parse(line)
        if entry is None:
            out.append(line)
            continue
        item = wanted.get(entry.key)
        if item is None:
            if mode == "replace":
                changes["removed"].append(_label(entry.kind, entry.spelling))
                continue
            out.append(line)
            continue
        if entry.key in seen:
            # Duplicate of a managed line: the client keeps one; so do we.
            changes["removed"].append(_label(entry.kind, entry.spelling) + " (duplicate)")
            continue
        seen.add(entry.key)
        if item.value is None:
            changes["removed"].append(_label(entry.kind, entry.spelling))
        elif entry.value == item.value:
            out.append(line)
        else:
            # Keep the file's spelling of the name (CVars are case-insensitive).
            spelling = entry.spelling if entry.kind == "set" else item.spelling
            out.append(item.render(spelling, item.value))
            changes["updated"].append(_label(entry.kind, spelling))
    for item in managed:
        if item.key not in seen and item.value is not None:
            out.append(item.render(item.spelling, item.value))
            changes["added"].append(_label(item.kind, item.spelling))
    return join_lines(out, newline), changes


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def _items(mapping, what):
    if mapping is None:
        return []
    if not isinstance(mapping, dict):
        raise WTFError("%s must be a mapping, got %s" % (what, type(mapping).__name__))
    return list(mapping.items())


def managed_cvars(cvars):
    out = []
    for name, value in _items(cvars, "cvars"):
        spelling = cvar_name(name)
        out.append(Managed("set", spelling.lower(), spelling,
                           cvar_value(value, spelling.decode("utf-8")), render_cvar))
    return out


def managed_bindings(bindings=None, modified_clicks=None):
    out = []
    for key, action in _items(bindings, "bindings"):
        canon = binding_key(key)
        out.append(Managed("bind", canon, canon,
                           binding_action(action, canon.decode("utf-8")), render_bind))
    for action, modifier in _items(modified_clicks, "modified_clicks"):
        canon = click_action(action)
        out.append(Managed("modifiedclick", canon, canon,
                           click_modifier(modifier, canon.decode("utf-8")), render_modifiedclick))
    return out


def merge_cvars(data, cvars, mode="merge"):
    """Apply ``{name: value}`` to a ``SET name "value"`` file (Config.wtf,
    config-cache.wtf). In replace mode every unmanaged SET line is dropped."""
    return _merge(data, parse_cvar_line, managed_cvars(cvars), mode)


def merge_bindings(data, bindings=None, modified_clicks=None, mode="merge"):
    """Apply ``{KEY: ACTION}`` and ``{ACTION: MODIFIER}`` to bindings-cache.wtf.
    In replace mode every unmanaged ``bind``/``modifiedclick`` line is dropped
    (the client then uses its defaults for those keys)."""
    managed = managed_bindings(bindings, modified_clicks)
    return _merge(data, parse_binding_line, managed, mode)


def parse_cvars(data):
    """``{name: value}`` (text) of a SET file; later duplicates win."""
    out = {}
    for line in split_lines(data):
        entry = parse_cvar_line(line)
        if entry is not None:
            out[entry.spelling.decode("utf-8", "surrogateescape")] = \
                entry.value.decode("utf-8", "surrogateescape")
    return out


def parse_bindings(data):
    """``{"bindings": {KEY: ACTION}, "modified_clicks": {ACTION: MODIFIER}}``."""
    bindings = {}
    clicks = {}
    for line in split_lines(data):
        entry = parse_binding_line(line)
        if entry is None:
            continue
        if entry.kind == "bind":
            bindings[entry.ident.decode("utf-8")] = entry.value.decode("utf-8", "surrogateescape")
        else:
            clicks[entry.ident.decode("utf-8")] = entry.value.decode("utf-8")
    return {"bindings": bindings, "modified_clicks": clicks}


def redact_cvars(data, patterns):
    """Return ``data`` with the values of CVars whose name matches any regex in
    ``patterns`` replaced by ``<redacted>`` (for diff output only)."""
    if not patterns:
        return data
    regexes = [re.compile(p) for p in patterns]
    newline = detect_newline(data)
    out = []
    for line in split_lines(data):
        entry = parse_cvar_line(line)
        if entry is not None:
            name = entry.spelling.decode("utf-8", "replace")
            if any(r.search(name) for r in regexes):
                line = render_cvar(entry.spelling, b"<redacted>")
        out.append(line)
    return join_lines(out, newline)


# --------------------------------------------------------------------------
# Game state vs settings (for exports)
# --------------------------------------------------------------------------

# CVars the client uses to remember UI state rather than settings you chose.
# Matched case-insensitively against the whole name (re.fullmatch). Exports
# drop them: pinning them in inventory would fight the game every session.
STATE_CVAR_PATTERNS = (
    # Quest, achievement, recipe and world-quest tracking.
    r"tracked.*",
    r"hardTracked.*",
    # Collapsed headers (reputation, currency, quest log, ...) and the
    # number of headers the client last showed.
    r".*collapsed.*",
    r"num(Reputation|Currency).*",
    # Saved camera position (the zoom/pitch at logout, not the camera settings).
    r"cameraSaved.*",
    # Help tips, tutorials and "seen" flags. showTutorials (the Tutorials
    # checkbox in the options) is a setting and is kept.
    r"closedInfoFrames.*",
    r"(?!showTutorials$).*tutorial.*",
    r"performed.*",
    r"flaggedTutorials",
    r"seen.*",
    r"splashScreen.*",
    r"playIntroMovie",
    r"showScreenNarrationDialog",
    r"showPhotosensitivityWarning",
    r"hasSelectedExperiencePreset",
    r"gameTip",
    # Encounter journal, collections and transmog UI selections and filters.
    r"EJ.*",
    r"petJournal.*",
    r"toyBox.*",
    r"heirloom.*",
    r"wardrobe.*",
    r"mountJournal.*",
    r"perksActivities.*",
    # Minimap tracking menu and zoom level.
    r"minimapTrackedInfo.*",
    r"minimapShapeshiftTracking",
    r"minimapZoom",
    # Last-used choices: auction duration, identity defaults, the character
    # selected at login, the last add-on version seen, transmog outfits, ...
    r"playerIdentityDefaultChoices",
    r"auctionHouseDurationDropdown",
    r"last.*",
    # Client caches.
    r"CACHE-.*",
    # Login, account and realm (Config.wtf). Personal: never export these.
    r"account(Name|List)",
    r"portal",
    r"realmList",
    r"realmName",
    r"agentUID",
    r"plunderstormRealm",
    r"currentGameMode",
    # Hardware detection and client bookkeeping.
    r"engineSurvey.*",
    r"videoOptionsVersion",
    r"ClientSettings_.*",
    r"hwDetect",
)


def _compile_patterns(patterns):
    try:
        return [re.compile(p, re.IGNORECASE) for p in patterns]
    except (re.error, TypeError) as e:
        raise WTFError("invalid CVar name pattern: %s" % e)


def drop_state(cvars, patterns=None, extra=None):
    """Return ``cvars`` without the entries whose name fully matches (case
    insensitive) one of ``patterns`` (default: STATE_CVAR_PATTERNS) or
    ``extra``."""
    if not isinstance(cvars, dict):
        raise WTFError("cvars must be a mapping, got %s" % type(cvars).__name__)
    regexes = _compile_patterns(list(STATE_CVAR_PATTERNS if patterns is None else patterns)
                                + list(extra or []))
    return dict((name, value) for name, value in cvars.items()
                if not any(r.fullmatch(str(name)) for r in regexes))


def common_entries(dicts):
    """Split mappings into what they all share and what is left of each.

    Returns ``{"common": {...}, "rest": [...]}``: ``common`` holds the keys
    present with the same value in every mapping (empty for no mappings),
    ``rest`` each mapping without them, in the input order.
    """
    dicts = list(dicts or [])
    for d in dicts:
        if not isinstance(d, dict):
            raise WTFError("expected a list of mappings, got a %s in it" % type(d).__name__)
    common = {}
    if dicts:
        first = dicts[0]
        common = dict((k, v) for k, v in first.items()
                      if all(k in d and d[k] == v for d in dicts[1:]))
    rest = [dict((k, v) for k, v in d.items() if k not in common) for d in dicts]
    return {"common": common, "rest": rest}
