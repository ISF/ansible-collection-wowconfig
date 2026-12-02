# Copyright: (c) 2026, Ivan Sichmann Freitas
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Action plugin for wowconfig.client.wtf_file.

All parsing and merging happens on the controller (plugin_utils/wtf.py), so
the same tested code serves Windows, macOS and Linux targets. The target only
runs stock modules: stat/slurp to read and copy to write (the ansible.windows
equivalents on PowerShell hosts). It takes no backups: backing up WTF is left
to the user. Bytes
travel as files/base64, never as module-argument strings, so the raw control
bytes in config-cache.wtf survive unchanged.
"""

import base64
import hashlib
import ntpath
import os
import posixpath
import shutil
import tempfile

from ansible import constants as C
from ansible.errors import AnsibleActionFail
from ansible.module_utils.common.text.converters import to_bytes, to_native, to_text
from ansible.plugins.action import ActionBase

from ansible_collections.wowconfig.client.plugins.plugin_utils import wtf

ARGUMENT_SPEC = dict(
    path=dict(type="str", required=True),
    format=dict(type="str", required=True, choices=["cvars", "bindings"]),
    mode=dict(type="str", default="merge", choices=list(wtf.MODES)),
    cvars=dict(type="dict", default={}),
    bindings=dict(type="dict", default={}),
    modified_clicks=dict(type="dict", default={}),
    seed_path=dict(type="str"),
    create=dict(type="bool", default=True),
    diff_redact=dict(type="list", elements="str", default=["(?i)account"]),
)

_MODULES = {
    "powershell": dict(stat="ansible.windows.win_stat", slurp="ansible.windows.slurp",
                       copy="ansible.windows.win_copy"),
    "sh": dict(stat="ansible.legacy.stat", slurp="ansible.legacy.slurp",
               copy="ansible.legacy.copy"),
}


def _sha1(data):
    return hashlib.sha1(data).hexdigest()


class ActionModule(ActionBase):

    TRANSFERS_FILES = True

    def run(self, tmp=None, task_vars=None):
        result = super(ActionModule, self).run(tmp, task_vars)
        del tmp
        task_vars = task_vars or {}

        dummy, args = self.validate_argument_spec(argument_spec=ARGUMENT_SPEC)

        self._windows = getattr(self._connection._shell, "SHELL_FAMILY", "sh") == "powershell"
        self._mods = _MODULES["powershell" if self._windows else "sh"]
        self._pathmod = ntpath if self._windows else posixpath

        try:
            result.update(self._apply(args, task_vars))
        finally:
            self._remove_tmp_path(self._connection._shell.tmpdir)
        return result

    # -- helpers ------------------------------------------------------------

    def _norm(self, path):
        if path is None:
            return None
        return path.replace("/", "\\") if self._windows else path

    def _module(self, name, module_args, task_vars):
        res = self._execute_module(module_name=self._mods[name], module_args=module_args,
                                   task_vars=task_vars)
        if res.get("failed"):
            raise AnsibleActionFail("%s failed: %s" % (self._mods[name], res.get("msg", res)))
        return res

    def _stat(self, path, task_vars):
        args = dict(path=path, get_checksum=True, checksum_algorithm="sha1")
        if not self._windows:
            args["follow"] = True
        return self._module("stat", args, task_vars)["stat"]

    def _slurp(self, path, task_vars):
        res = self._module("slurp", dict(src=path), task_vars)
        return base64.b64decode(res["content"])

    def _write(self, dest, data, task_vars):
        local_tmp = tempfile.mkdtemp(dir=C.DEFAULT_LOCAL_TMP)
        try:
            src = os.path.join(local_tmp, "wtf_file.content")
            with open(to_bytes(src), "wb") as f:
                f.write(data)
            new_task = self._task.copy()
            new_task.args.clear()
            new_task.args.update(dict(src=src, dest=dest, force=True))
            copy = self._shared_loader_obj.action_loader.get(
                self._mods["copy"], task=new_task, connection=self._connection,
                play_context=self._play_context, loader=self._loader,
                templar=self._templar, shared_loader_obj=self._shared_loader_obj)
            res = copy.run(task_vars=task_vars)
        finally:
            shutil.rmtree(to_bytes(local_tmp), ignore_errors=True)
        if res.get("failed"):
            raise AnsibleActionFail("writing %s failed: %s" % (dest, res.get("msg", res)))
        return res

    def _diff_text(self, data, fmt, redact):
        if fmt == "cvars":
            data = wtf.redact_cvars(data, redact)
        return to_text(data, errors="surrogate_or_replace")

    # -- main ---------------------------------------------------------------

    def _apply(self, args, task_vars):
        path = self._norm(args["path"])
        fmt = args["format"]
        parent = self._pathmod.dirname(path)

        st = self._stat(path, task_vars)
        existed = bool(st.get("exists"))
        if not existed and not args["create"]:
            msg = "%s does not exist and create=false: nothing to update" % path
            return dict(changed=False, skipped=True, skip_reason=msg, msg=msg, path=path,
                        created=False, changes={"added": [], "updated": [], "removed": []})
        if not existed:
            pst = self._stat(parent, task_vars)
            if not pst.get("exists") or not pst.get("isdir"):
                raise AnsibleActionFail(
                    "directory %s does not exist. For a character folder: the character "
                    "must have logged in once on this client; check realm/name "
                    "(folder names under WTF/Account/<account>/)." % parent)
        before = self._slurp(path, task_vars) if existed else b""

        base = before
        seeded_from = None
        if not existed and args.get("seed_path"):
            seed = self._norm(args["seed_path"])
            if self._stat(seed, task_vars).get("exists"):
                base = self._slurp(seed, task_vars)
                seeded_from = seed

        try:
            if fmt == "cvars":
                if args["bindings"] or args["modified_clicks"]:
                    raise wtf.WTFError("format=cvars takes cvars, not bindings/modified_clicks")
                wanted = [v for v in args["cvars"].values() if v is not None]
                after, changes = wtf.merge_cvars(base, args["cvars"], args["mode"])
            else:
                if args["cvars"]:
                    raise wtf.WTFError("format=bindings takes bindings/modified_clicks, not cvars")
                wanted = [v for v in list(args["bindings"].values()) +
                          list(args["modified_clicks"].values()) if v is not None]
                after, changes = wtf.merge_bindings(base, args["bindings"],
                                                    args["modified_clicks"], args["mode"])
        except wtf.WTFError as e:
            raise AnsibleActionFail(to_native(e))

        if existed:
            changed = after != before
        else:
            # Never create a file that would manage nothing.
            changed = bool(wanted) or (args["mode"] == "replace" and bool(after))
        if not changed:
            changes = {"added": [], "updated": [], "removed": []}

        result = dict(changed=changed, path=path, created=changed and not existed,
                      changes=changes)
        if seeded_from and changed:
            result["seeded_from"] = seeded_from

        if self._task.diff and changed:
            result["diff"] = dict(
                before_header=path if existed else "%s (absent)" % path,
                after_header=path,
                before=self._diff_text(before, fmt, args["diff_redact"]),
                after=self._diff_text(after, fmt, args["diff_redact"]),
            )

        if not changed or self._task.check_mode:
            return result

        # The file must not have changed since we read it (e.g. the client
        # started meanwhile and rewrote it on exit).
        now = self._stat(path, task_vars)
        if bool(now.get("exists")) != existed or (existed and now.get("checksum") != _sha1(before)):
            raise AnsibleActionFail("%s changed while this task ran; is the game running? "
                                    "Nothing was written." % path)

        self._write(path, after, task_vars)
        return result
