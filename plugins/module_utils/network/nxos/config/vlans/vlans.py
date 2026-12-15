#
# -*- coding: utf-8 -*-
# Copyright 2019 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""
The nxos_vlans class
It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to it's desired end-state is
created
"""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import re

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.cfg.base import (
    ConfigBase,
)
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
    dict_diff,
    remove_empties,
    to_list,
)

from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.facts import Facts
from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.utils.utils import (
    search_obj_in_list,
)


VLAN_CMD = "vlan %s"
VLAN_CONFIG_CMD = "vlan configuration %s"


class Vlans(ConfigBase):
    """
    The nxos_vlans class
    """

    gather_subset = ["min"]

    gather_network_resources = ["vlans"]

    def __init__(self, module):
        super(Vlans, self).__init__(module)

    def get_platform(self):
        """Wrapper method for getting platform info
        This method exists solely to allow the unit test framework to mock calls.
        """
        return self.facts.get("ansible_net_platform", "")

    def get_vlans_facts(self, data=None):
        """Get the 'facts' (the current configuration)

        :rtype: A dictionary
        :returns: The current configuration as a dictionary
        """
        self.facts, _warnings = Facts(self._module).get_facts(
            self.gather_subset,
            self.gather_network_resources,
            data=data,
        )
        vlans_facts = self.facts["ansible_network_resources"].get("vlans")
        if not vlans_facts:
            return []

        return vlans_facts

    def edit_config(self, commands):
        """Wrapper method for `_connection.edit_config()`
        This exists solely to allow the unit test framework to mock device connection calls.
        """
        return self._connection.edit_config(commands)

    def execute_module(self):
        """Execute the module

        :rtype: A dictionary
        :returns: The result from module execution
        """
        result = {"changed": False}
        commands = []
        warnings = []

        if self.state in self.ACTION_STATES:
            existing_vlans_facts = self.get_vlans_facts()
            self._platform = self.get_platform()
        else:
            existing_vlans_facts = []
            self._platform = ""

        if self.state in self.ACTION_STATES or self.state == "rendered":
            commands.extend(self.set_config(existing_vlans_facts))

        if commands and self.state in self.ACTION_STATES:
            if not self._module.check_mode:
                self.edit_config(commands)
            result["changed"] = True

        if self.state in self.ACTION_STATES:
            result["commands"] = commands

        if self.state in self.ACTION_STATES or self.state == "gathered":
            changed_vlans_facts = self.get_vlans_facts()

        elif self.state == "rendered":
            result["rendered"] = commands

        elif self.state == "parsed":
            running_config = self._module.params["running_config"]
            if not running_config:
                self._module.fail_json(
                    msg="value of running_config parameter must not be empty for state parsed",
                )
            result["parsed"] = self.get_vlans_facts(data=running_config)

        if self.state in self.ACTION_STATES:
            result["before"] = existing_vlans_facts
            if result["changed"]:
                result["after"] = changed_vlans_facts

        elif self.state == "gathered":
            result["gathered"] = changed_vlans_facts

        result["warnings"] = warnings
        return result

    def set_config(self, existing_vlans_facts):
        """Collect the configuration from the args passed to the module,
            collect the current configuration (as a dict from facts)

        :rtype: A list
        :returns: the commands necessary to migrate the current configuration
                  to the desired configuration
        """
        want = self._module.params.get("config") or []
        have = existing_vlans_facts
        resp = self.set_state(self._sanitize(want), self._sanitize(have))
        return to_list(resp)

    def set_state(self, want, have):
        """Select the appropriate function based on the state provided

        :param want: the desired configuration as a dictionary
        :param have: the current configuration as a dictionary
        :rtype: A list
        :returns: the commands necessary to migrate the current configuration
                  to the desired configuration
        """
        state = self._module.params["state"]
        if state in ("overridden", "merged", "replaced", "rendered") and not want:
            self._module.fail_json(
                msg="value of config parameter must not be empty for state {0}".format(state),
            )

        self._validate_want(want)

        # the flow monitors are lines of the `vlan configuration` block, they are handled apart
        want_flows = self._flows(want, strict=True)
        have_flows = self._flows(have, strict=False)
        want = self._without_flows(want)
        have = self._without_flows(have)

        commands = self._vlan_commands(state, want, have)
        removes, adds = self._flow_commands(state, want, want_flows, have, have_flows)
        add_commands = self._format_flow_adds(adds, have, commands)
        return removes + commands + add_commands

    def _validate_want(self, want):
        seen = set()
        for w in want:
            vlan_id = w["vlan_id"]
            if vlan_id in seen:
                self._module.fail_json(
                    msg="vlan_id {0} is listed more than once in config".format(vlan_id),
                )
            seen.add(vlan_id)
            name = w.get("name")
            if isinstance(name, str) and ("\r" in name or "\n" in name):
                self._module.fail_json(
                    msg="vlan {0}: name must not contain line breaks".format(vlan_id),
                )

    def _vlan_commands(self, state, want, have):
        commands = []
        if state == "overridden":
            commands.extend(self._state_overridden(want, have))
        elif state == "deleted":
            commands.extend(self._state_deleted(want, have))
        elif state in ("merged", "rendered"):
            for w in want:
                commands.extend(self._state_merged(w, have))
        elif state == "replaced":
            for w in want:
                commands.extend(self._state_replaced(w, have))
        return commands

    @staticmethod
    def _format_flow_adds(adds, have, commands):
        existing = set(vlan["vlan_id"] for vlan in have)
        add_commands = []
        for vlan_id, lines in adds:
            # the block of a vlan that does not exist is not read back, the vlan is created
            vlan_cmd = VLAN_CMD % vlan_id
            if vlan_id not in existing and vlan_cmd not in commands:
                add_commands.append(vlan_cmd)
            add_commands.extend([VLAN_CONFIG_CMD % vlan_id] + lines)
        return add_commands

    # flow monitors

    def _flows(self, vlans, strict):
        """{vlan id: {protocol: monitor}}, the monitors of the playbook are validated."""
        flows = {}
        for vlan in vlans:
            current = self._vlan_flows(vlan, strict)
            if current:
                flows[vlan["vlan_id"]] = current
        return flows

    def _vlan_flows(self, vlan, strict):
        current = {}
        for entry in vlan.get("flow_monitors") or []:
            protocol = entry.get("protocol") or "ipv4"
            monitor = entry.get("monitor")
            if strict:
                self._validate_flow_entry(vlan["vlan_id"], protocol, monitor, current)
            current.setdefault(protocol, monitor)
        return current

    def _validate_flow_entry(self, vlan_id, protocol, monitor, current):
        if not monitor or not monitor.strip():
            self._module.fail_json(
                msg="vlan {0}: flow_monitors[].monitor must not be empty".format(vlan_id),
            )
        if "\r" in monitor or "\n" in monitor:
            self._module.fail_json(
                msg="vlan {0}: flow_monitors[].monitor must not contain line breaks".format(
                    vlan_id,
                ),
            )
        if any(char.isspace() for char in monitor):
            self._module.fail_json(
                msg="vlan {0}: flow_monitors[].monitor must be a single token without whitespace, got '{1}'".format(
                    vlan_id,
                    monitor,
                ),
            )
        if protocol in current:
            if current[protocol] != monitor:
                self._module.fail_json(
                    msg="vlan {0}: only one {1} flow monitor can be applied, got {2} and {3}".format(
                        vlan_id,
                        protocol,
                        current[protocol],
                        monitor,
                    ),
                )
            self._module.fail_json(
                msg="vlan {0}: duplicate {1} flow monitor '{2}' in flow_monitors".format(
                    vlan_id,
                    protocol,
                    monitor,
                ),
            )

    @staticmethod
    def _without_flows(vlans):
        return [{k: v for k, v in vlan.items() if k != "flow_monitors"} for vlan in vlans]

    def _desired_flows(self, state, want, want_flows, have):
        listed = [vlan["vlan_id"] for vlan in want]
        if state == "deleted":
            have_ids = [h["vlan_id"] for h in have]
            targets = listed if want else have_ids
            missing = [vlan_id for vlan_id in listed if vlan_id not in have_ids]
            if missing:
                self._module.warn(
                    "vlans {0} do not exist on the device, nothing is deleted for them".format(
                        ", ".join(str(vlan_id) for vlan_id in missing),
                    ),
                )
            return dict((vlan_id, {}) for vlan_id in targets)
        if state in ("merged", "rendered"):
            return dict((vlan_id, None) for vlan_id in listed)
        desired = dict((vlan_id, want_flows.get(vlan_id, {})) for vlan_id in listed)
        if state == "overridden":
            for vlan in have:
                desired.setdefault(vlan["vlan_id"], {})
        return desired

    def _flow_commands(self, state, want, want_flows, have, have_flows):
        """The commands of the `vlan configuration` blocks: what is removed comes before the
        commands of the vlans (the vlan is removed after it), what is added comes after them.
        Only the flow monitor lines are touched, never the block, it holds other settings.
        """
        removes, adds = [], []
        desired = self._desired_flows(state, want, want_flows, have)
        for vlan_id, wanted in desired.items():
            current = have_flows.get(vlan_id, {})
            if wanted is None:
                # merged: what is not given is kept
                wanted = dict(current, **want_flows.get(vlan_id, {}))
            gone = [(p, m) for p, m in sorted(current.items()) if wanted.get(p) != m]
            new = [(p, m) for p, m in sorted(wanted.items()) if current.get(p) != m]
            if gone:
                removes.append(VLAN_CONFIG_CMD % vlan_id)
                removes.extend(self._flow_line(p, m, True) for p, m in gone)
            if new:
                adds.append((vlan_id, [self._flow_line(p, m, False) for p, m in new]))
        return removes, adds

    @staticmethod
    def _flow_line(protocol, monitor, remove):
        line = "{0} flow monitor {1} input".format("ipv6" if protocol == "ipv6" else "ip", monitor)
        return "no " + line if remove else line

    def remove_default_states(self, obj):
        """Removes non-empty but default states from the obj."""
        default_states = {"enabled": True, "state": "active", "mode": "ce"}
        for k in default_states.keys():
            if obj.get(k) == default_states[k]:
                obj.pop(k, None)
        return obj

    def _state_replaced(self, want, have):
        """The command generator when state is replaced.
        Scope is limited to vlan objects defined in the playbook.
        :rtype: A list
        :returns: The minimum command set required to migrate the current
                  configuration to the desired configuration.
        """
        obj_in_have = search_obj_in_list(want["vlan_id"], have, "vlan_id")
        # nve_overlay is a global command and is handled separately from the vlan attributes
        overlay_cmds = self.nve_overlay_commands(
            want["vlan_id"],
            bool(want.get("nve_overlay")),
            obj_in_have,
        )
        want = self._without_nve_overlay(want)
        obj_in_have = self._without_nve_overlay(obj_in_have)
        if obj_in_have:
            # Diff the want and have
            diff = dict_diff(want, obj_in_have)
            # Remove merge items from diff; what's left will be used to
            # remove states not specified in the playbook
            for k in dict(set(want.items()) - set(obj_in_have.items())).keys():
                diff.pop(k, None)
        else:
            diff = want

        # Remove default states from resulting diff
        diff = self.remove_default_states(diff)
        if want["vlan_id"] == 1:
            # NX-OS rejects a change of the name of the default VLAN
            diff.pop("name", None)

        # merged_cmds: 'want' cmds to update 'have' states that don't match
        # replaced_cmds: remaining 'have' cmds that need to be reset to default
        merged_cmds = self.set_commands(want, have)
        replaced_cmds = []
        if obj_in_have:
            # Remaining diff items are used to reset states to default
            replaced_cmds = self.del_attribs(diff)
        cmds = []
        if replaced_cmds or merged_cmds or (overlay_cmds and not obj_in_have):
            cmds += ["vlan %s" % str(want["vlan_id"])]
            cmds += merged_cmds + replaced_cmds
        # global command, must follow the vlan sub-commands
        cmds += overlay_cmds
        return cmds

    def _state_overridden(self, want, have):
        """The command generator when state is overridden.
        Scope includes all vlan objects on the device.
        :rtype: A list
        :returns: the minimum command set required to migrate the current
                  configuration to the desired configuration.
        """
        # overridden behavior is the same as replaced except for scope.
        cmds = []
        existing_vlans = []
        for h in have:
            existing_vlans.append(h["vlan_id"])
            obj_in_want = search_obj_in_list(h["vlan_id"], want, "vlan_id")
            if obj_in_want:
                if h != obj_in_want:
                    replaced_cmds = self._state_replaced(obj_in_want, [h])
                    if replaced_cmds:
                        cmds.extend(replaced_cmds)
            else:
                cmds.extend(self._delete_vlan_commands(h))

        # Add wanted vlans that don't exist on the device yet
        for w in want:
            if w["vlan_id"] not in existing_vlans:
                new_vlan = ["vlan %s" % w["vlan_id"]]
                cmds.extend(new_vlan + self.add_commands(w))
                cmds.extend(self.nve_overlay_commands(w["vlan_id"], w.get("nve_overlay"), None))
        return cmds

    def _state_merged(self, w, have):
        """The command generator when state is merged

        :rtype: A list
        :returns: the commands necessary to merge the provided into
                  the current configuration
        """
        obj_in_have = search_obj_in_list(w["vlan_id"], have, "vlan_id")
        overlay_cmds = self.nve_overlay_commands(w["vlan_id"], w.get("nve_overlay"), obj_in_have)
        cmds = self.set_commands(self._without_nve_overlay(w), have)
        if cmds or (overlay_cmds and not obj_in_have):
            cmds.insert(0, "vlan %s" % str(w["vlan_id"]))
        # global command, must follow the vlan sub-commands
        cmds.extend(overlay_cmds)
        return cmds

    def _state_deleted(self, want, have):
        """The command generator when state is deleted

        :rtype: A list
        :returns: the commands necessary to remove the current configuration
                  of the provided objects
        """
        commands = []
        if want:
            for w in want:
                obj_in_have = search_obj_in_list(w["vlan_id"], have, "vlan_id")
                if obj_in_have:
                    commands.extend(self._delete_vlan_commands(obj_in_have))
        else:
            if not have:
                return commands
            for h in have:
                commands.extend(self._delete_vlan_commands(h))
        return commands

    def _delete_vlan_commands(self, vlan):
        """Returns the commands to remove a vlan, including its nve_overlay marking"""
        commands = self.nve_overlay_commands(vlan["vlan_id"], False, vlan)
        commands.append("no vlan %s" % vlan["vlan_id"])
        return commands

    def _without_nve_overlay(self, vlan):
        if not vlan:
            return vlan
        return {k: v for k, v in vlan.items() if k != "nve_overlay"}

    def nve_overlay_commands(self, vlan_id, want_overlay, obj_in_have):
        """Returns the global command to set or reset nve_overlay, if a change is needed.
        A want_overlay of None means that the option was not specified.
        """
        if want_overlay is None:
            return []
        have_overlay = bool(obj_in_have and obj_in_have.get("nve_overlay"))
        if want_overlay == have_overlay:
            return []
        prefix = "" if want_overlay else "no "
        return ["%ssystem vlan nve-overlay id %s" % (prefix, vlan_id)]

    def del_attribs(self, obj):
        """Returns a list of commands to reset states to default"""
        commands = []
        if not obj:
            return commands
        default_cmds = {
            "name": "no name",
            "state": "no state",
            "enabled": "no shutdown",
            "mode": "mode ce",
            "mapped_vni": "no vn-segment",
        }
        for k in obj:
            commands.append(default_cmds[k])
        return commands

    def diff_of_dicts(self, w, obj):
        diff = set(w.items()) - set(obj.items())
        diff = dict(diff)
        if diff and w["vlan_id"] == obj["vlan_id"]:
            diff.update({"vlan_id": w["vlan_id"]})
        return diff

    def add_commands(self, d):
        commands = []
        if not d:
            return commands
        if "name" in d:
            commands.append("name " + d["name"])
        if "state" in d:
            commands.append("state " + d["state"])
        if "enabled" in d:
            if d["enabled"] is True:
                commands.append("no shutdown")
            else:
                commands.append("shutdown")
        if "mode" in d:
            commands.append("mode " + d["mode"])
        if "mapped_vni" in d:
            commands.append("vn-segment %s" % d["mapped_vni"])

        return commands

    def set_commands(self, w, have):
        commands = []
        obj_in_have = search_obj_in_list(w["vlan_id"], have, "vlan_id")
        if not obj_in_have:
            commands = self.add_commands(w)
        else:
            diff = self.diff_of_dicts(w, obj_in_have)
            commands = self.add_commands(diff)
        return commands

    def _sanitize(self, vlans):
        sanitized_vlans = []
        for vlan in vlans:
            if not re.search("N[567][7K]", self._platform):
                if "mode" in vlan:
                    del vlan["mode"]
            sanitized_vlans.append(remove_empties(vlan))
        return sanitized_vlans
