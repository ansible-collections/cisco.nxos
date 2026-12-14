# -*- coding: utf-8 -*-
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
The nxos_features config file.
It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to its desired end-state is
created.
"""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import re

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module import (
    ResourceModule,
)

from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.facts import (
    Facts,
)
from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.rm_templates.features import (
    FeaturesTemplate,
)


class Features(ResourceModule):
    """The nxos_features config class."""

    def __init__(self, module):
        super().__init__(
            empty_fact_val=[],
            facts_module=Facts(module),
            module=module,
            resource="features",
            tmplt=FeaturesTemplate(),
        )

    def execute_module(self):
        """Execute the module."""

        if self.state not in ["parsed", "gathered"]:
            self.generate_commands()
            self._apply_commands()
        return self.result

    def _apply_commands(self):
        """Send commands to the device and report any partial changes if an error occurs."""
        try:
            self.run_commands()
        except Exception as exc:  # pylint: disable=broad-except
            self._fail_with_device_state(exc)

    def _fail_with_device_state(self, exc):
        """Re-gather feature facts after a failure and report what actually changed."""
        err = self._format_error(exc)
        try:
            after = self.get_facts(self._empty_fact_val)
        except Exception:  # pylint: disable=broad-except
            self._module.fail_json(
                msg="Failed to apply feature configuration: {0}. "
                "Unable to re-gather device state; earlier commands may have been applied.".format(
                    err,
                ),
                changed=False,
                commands=self.commands,
                before=self.before,
            )
            return

        applied = self._applied_commands(after)
        changed = bool(applied) or after != self.before
        msg = "Failed to apply feature configuration: {0}".format(err)
        if applied:
            msg = "{0}. Partial changes were applied on the device: {1}".format(
                msg,
                ", ".join(applied),
            )
        self._module.fail_json(
            msg=msg,
            changed=changed,
            commands=applied,
            before=self.before,
            after=after,
        )

    def _applied_commands(self, after):
        """Return the subset of planned commands whose effect is now present on the device."""
        before_map = self._normalize(self.before, strict=False)
        after_map = self._normalize(after, strict=False)
        applied = []
        for cmd in self.commands:
            if cmd.startswith("no feature "):
                name = cmd.replace("no feature ", "", 1)
                if before_map.get(name) is True and after_map.get(name) is not True:
                    applied.append(cmd)
            elif cmd.startswith("feature "):
                name = cmd.replace("feature ", "", 1)
                if before_map.get(name) is not True and after_map.get(name) is True:
                    applied.append(cmd)
        return applied

    @staticmethod
    def _format_error(exc):
        """Strip terminal escapes from a device error."""
        text = str(exc)
        if text[:2] in ("b'", 'b"') and text[-1] == text[1]:
            text = text[2:-1]
        return " ".join(text.replace("\\r", "").replace("\\n", " ").split())

    def get_plain_features(self):
        """
        Get the feature lines of the plain running configuration.

        The plain running configuration only shows the features that were changed from their
        default, a feature that is enabled by default, for example ssh, is not in it. The facts
        use the all view, so they cannot tell the two apart.
        """

        return self._connection.get("show running-config | include '^feature'")

    def _explicit_features(self):
        """The names of the features that have a feature line in the plain running configuration."""

        names = set()
        for line in (self.get_plain_features() or "").splitlines():
            match = re.match(r"^feature\s+(\S+(?:\s+\S+)*)\s*$", line)
            if match:
                names.add(match.group(1))
        return names

    def generate_commands(self):
        """
        Generate configuration commands to send based on
        want, have and desired state.

        The features are compared by name. The commands that enable a feature are sent in the
        order of the configuration, the commands that disable a feature after them and in the
        reverse order of the configuration, so that a feature that depends on another one is
        disabled first.

        The states overridden and deleted without config return the features to their default.
        They only disable the features that have a feature line in the plain running
        configuration, the features that are enabled by default are left alone. A feature that is
        listed is always set as given.
        """
        wantd = self._normalize(self.want, strict=True)
        haved = self._normalize(self.have, strict=False)

        if self.state in ("merged", "replaced", "overridden"):
            enable, disable = self._diff_want_have(wantd, haved)
        elif self.state == "deleted":
            enable, disable = [], self._deleted_disables(wantd, haved)
        elif self.state == "rendered":
            enable, disable = self._rendered_lists(wantd)
        else:
            enable, disable = [], []

        for name in enable:
            self.addcmd({"name": name}, "feature", False)
        for name in disable:
            self.addcmd({"name": name}, "feature", True)

    def _diff_want_have(self, wantd, haved):
        """Compute enable and disable lists for merged, replaced, and overridden."""
        enable = []
        disable = []
        for name, enabled in wantd.items():
            if enabled and haved.get(name) is not True:
                enable.append(name)
            elif not enabled and haved.get(name) is True:
                disable.append(name)
        disable.reverse()
        if self.state == "overridden":
            disable.extend(self._unlisted_explicit_enabled(wantd, haved))
        return enable, disable

    def _deleted_disables(self, wantd, haved):
        """Compute the disable list for state deleted."""
        if self.want:
            return [name for name in reversed(list(wantd)) if haved.get(name) is True]
        return self._unlisted_explicit_enabled({}, haved)

    def _unlisted_explicit_enabled(self, wantd, haved):
        """Return enabled features present in the plain running config and not in wantd."""
        explicit = self._explicit_features()
        return [
            name
            for name, enabled in haved.items()
            if enabled and name not in wantd and name in explicit
        ]

    @staticmethod
    def _rendered_lists(wantd):
        """Compute enable and disable lists for state rendered."""
        enable = []
        disable = []
        for name, enabled in wantd.items():
            if enabled:
                enable.append(name)
            else:
                disable.append(name)
        disable.reverse()
        return enable, disable

    def _validate_name(self, raw_name):
        """Validate a user-supplied feature name and return the stripped value."""
        if "\r" in raw_name or "\n" in raw_name:
            self._module.fail_json(
                msg="config[].name must not contain line breaks.",
            )
        name = raw_name.strip()
        if not name:
            self._module.fail_json(
                msg="config[].name must not be empty.",
            )
        return name

    def _normalize(self, config, strict=False):
        """
        Convert facts or argspec data to a dictionary of feature name to enabled state.

        When strict is True (user-supplied want), line breaks, empty names, and duplicate
        feature names are rejected.
        """
        data = {}
        for entry in config or []:
            raw_name = entry.get("name") or ""
            name = self._validate_name(raw_name) if strict else raw_name.strip()
            enabled = bool(entry.get("enabled"))
            if strict and name in data:
                self._module.fail_json(
                    msg="Duplicate feature name '{0}' in config.".format(name),
                )
            data[name] = enabled
        return data
