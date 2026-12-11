#
# -*- coding: utf-8 -*-
# Copyright 2019 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)#!/usr/bin/python

"""
The nxos vlans fact class
It is in this file the configuration is collected from the device
for a given resource, parsed, and the facts tree is populated
based on the configuration.
"""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import ast
import re

from copy import deepcopy

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common import utils
from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.utils import (
    parse_conf_arg,
)

from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.argspec.vlans.vlans import (
    VlansArgs,
)


VLAN_ID_MAX = 4094


class VlansFacts(object):
    """The nxos vlans fact class"""

    def __init__(self, module, subspec="config", options="options"):
        self._module = module
        self.argument_spec = VlansArgs.argument_spec
        spec = deepcopy(self.argument_spec)
        if subspec:
            if options:
                facts_argument_spec = spec[subspec][options]
            else:
                facts_argument_spec = spec[subspec]
        else:
            facts_argument_spec = spec

        self.generated_spec = utils.generate_dict(facts_argument_spec)

    def get_device_data(self, connection, show_cmd):
        """Wrapper method for `connection.get()`
        This exists solely to allow the unit test framework to mock device connection calls.
        """
        return connection.get(show_cmd)

    def populate_facts(self, connection, ansible_facts, data=None):
        """Populate the facts for vlans
        :param connection: the device connection
        :param data: previously collected conf
        :rtype: dictionary
        :returns: facts
        """
        objs = []
        # **TBD**
        # N7K EOL/legacy image 6.2 does not support show vlan | json output.
        # If support is still required for this image then:
        # - Wrapp the json calls below in a try/except
        # - When excepted, use a helper method to parse the run_cfg_output,
        #   using the run_cfg_output data to generate compatible json data that
        #   can be read by normalize_table_data.
        if not data:
            # Use structured for most of the vlan parameter states.
            # This data is consistent across the supported nxos platforms.
            try:
                # Not all devices support | json-pretty but is a workaround for
                # libssh issue https://github.com/ansible/pylibssh/issues/208
                structured = self.get_device_data(connection, "show vlan | json-pretty")
            except Exception:
                # When json-pretty is not supported, we fall back to | json
                structured = self.get_device_data(connection, "show vlan | json")

            # Raw cli config is needed for mapped_vni, which is not included in structured.
            run_cfg_output = self.get_device_data(connection, "show running-config | section ^vlan")

            # nve_overlay is a global command (not under the vlan), so it is not in the
            # section output above.
            nve_overlay_output = self.get_device_data(
                connection,
                "show running-config | include nve-overlay",
            )
            flow_monitor_output = run_cfg_output
        else:
            running_config = data.split("\n\n")
            structured, run_cfg_output = running_config[0], running_config[1]
            # The 'system vlan nve-overlay id' lines cannot be mistaken for anything else,
            # so the whole input is scanned instead of relying on the position of a block.
            nve_overlay_output = data
            flow_monitor_output = data

        # Create a single dictionary from all data sources
        # The flow monitors are lines of the `vlan configuration` blocks, which are part of the
        # output of the `vlan` section, the whole input is searched when it was given.
        data = self.normalize_table_data(structured, run_cfg_output)
        nve_overlay_vlans = self.parse_nve_overlay_vlans(nve_overlay_output)
        flow_monitors = self.parse_flow_monitors(
            flow_monitor_output,
            [int(vlan["vlan_id"]) for vlan in data],
        )

        for vlan in data:
            vlan["nve_overlay"] = int(vlan["vlan_id"]) in nve_overlay_vlans
            vlan["flow_monitors"] = flow_monitors.get(int(vlan["vlan_id"]))
            obj = self.render_config(self.generated_spec, vlan)
            if obj:
                objs.append(obj)

        ansible_facts["ansible_network_resources"].pop("vlans", None)
        facts = {}
        if objs:
            facts["vlans"] = []
            params = utils.validate_config(self.argument_spec, {"config": objs})
            for cfg in params["config"]:
                facts["vlans"].append(utils.remove_empties(cfg))
        ansible_facts["ansible_network_resources"].update(facts)
        return ansible_facts

    def render_config(self, spec, vlan):
        """
        Render config as dictionary structure and delete keys
          from spec for null values
        :param spec: The facts tree, generated from the argspec
        :param vlan: structured data vlan settings (dict) and raw cfg from device
        :rtype: dictionary
        :returns: The generated config
        Sample inputs: test/units/modules/network/nxos/fixtures/nxos_vlans/show_vlan
        """
        obj = deepcopy(spec)

        obj["vlan_id"] = vlan["vlan_id"]

        # name: 'VLAN000x' (default name) or custom name
        name = vlan["vlanshowbr-vlanname"]
        if name and re.match("VLAN%04d" % int(vlan["vlan_id"]), name):
            name = None
        obj["name"] = name

        # mode: 'ce-vlan' or 'fabricpath-vlan'
        obj["mode"] = vlan["vlanshowinfo-vlanmode"].replace("-vlan", "")

        # enabled: shutdown, noshutdown
        obj["enabled"] = True if "noshutdown" in vlan["vlanshowbr-shutstate"] else False

        # state: active, suspend
        obj["state"] = vlan["vlanshowbr-vlanstate"]

        # non-structured data
        obj["mapped_vni"] = parse_conf_arg(vlan["run_cfg"], "vn-segment")

        # nve_overlay: only reported when set
        obj["nve_overlay"] = True if vlan.get("nve_overlay") else None

        # flow_monitors: only reported when there are any
        obj["flow_monitors"] = vlan.get("flow_monitors") or None

        return utils.remove_empties(obj)

    @staticmethod
    def _vlan_range(item):
        """Return (first, last) for 'id' or 'first-last' when it is within the vlan ids, otherwise None."""
        first, _sep, last = item.partition("-")
        if not (re.fullmatch(r"\d+", first, re.ASCII) and re.fullmatch(r"\d*", last, re.ASCII)):
            return None
        start, end = int(first), int(last or first)
        if not 1 <= start <= end <= VLAN_ID_MAX:
            return None
        return start, end

    def _nve_overlay_items(self, line):
        """Return (item, (first, last) or None) for each element of a 'system vlan nve-overlay id' line."""
        match = re.match(r"^\s*system vlan nve-overlay id (\S+)\s*$", line)
        if not match:
            return [(line.strip(), None)]
        return [(item, self._vlan_range(item)) for item in match.group(1).split(",")]

    def parse_nve_overlay_vlans(self, run_cfg_output):
        """Return the set of vlan ids found in 'system vlan nve-overlay id' lines.
        The device may display the vlans as a compressed list of ids and ranges.
        Sample: system vlan nve-overlay id 3801-3809,3820
        Values that cannot be read, or that are outside the vlan range 1-4094,
        are ignored with a warning, because a vlan that is wrongly read as not
        being an nve-overlay vlan would make replaced and overridden remove it.
        """
        vlans = set()
        ignored = []
        for line in str(run_cfg_output).splitlines():
            if "system vlan nve-overlay id" not in line:
                continue
            for item, vlan_range in self._nve_overlay_items(line):
                if vlan_range:
                    vlans.update(range(vlan_range[0], vlan_range[1] + 1))
                else:
                    ignored.append(item)
        if ignored:
            self._module.warn(
                "Ignored 'system vlan nve-overlay id' value(s) that could not be read: {0}. "
                "The nve_overlay setting of the vlans they cover is reported as not set.".format(
                    ", ".join(ignored),
                ),
            )
        return vlans

    def parse_flow_monitors(self, run_cfg_output, vlan_ids):
        """Return {vlan id: [{"monitor", "protocol"}]} from the `vlan configuration` blocks.
        The device groups the vlans that have the same configuration in one header, such as
        `vlan configuration 3900,3905-3907`. Lines that are not input monitors, and blocks
        of vlans that do not exist, are not reported (the latter with a warning).
        """
        monitors = self._collect_flow_monitors(run_cfg_output)
        existing = set(vlan_ids)
        orphans = sorted(set(monitors) - existing)
        if orphans:
            self._warn_orphan_flow_monitors(orphans)
        return dict((vlan_id, monitors[vlan_id]) for vlan_id in monitors if vlan_id in existing)

    def _collect_flow_monitors(self, run_cfg_output):
        monitors = {}
        current = []
        for line in (run_cfg_output or "").splitlines():
            if line and not line[0].isspace():
                match = re.match(r"^vlan configuration (?P<ids>[\d,\-]+)\s*$", line)
                current = self._vlan_ids(match.group("ids")) if match else []
                continue
            entry = self._parse_flow_monitor_line(line)
            if not (entry and current):
                continue
            self._record_flow_entry(monitors, current, entry)
        return monitors

    @staticmethod
    def _parse_flow_monitor_line(line):
        match = re.match(r"^\s+(?P<proto>ip|ipv6) flow monitor (?P<name>\S+) input\s*$", line)
        if not match:
            return None
        return {
            "monitor": match.group("name"),
            "protocol": "ipv6" if match.group("proto") == "ipv6" else "ipv4",
        }

    @staticmethod
    def _record_flow_entry(monitors, vlan_ids, entry):
        for vlan_id in vlan_ids:
            entries = monitors.setdefault(vlan_id, [])
            if entry not in entries:
                entries.append(entry)

    def _warn_orphan_flow_monitors(self, orphans):
        warned = getattr(self._module, "_nxos_vlans_orphan_flow_warned", None)
        if warned is None:
            warned = set()
            setattr(self._module, "_nxos_vlans_orphan_flow_warned", warned)
        new_orphans = [vlan_id for vlan_id in orphans if vlan_id not in warned]
        if not new_orphans:
            return
        warned.update(new_orphans)
        self._module.warn(
            "The flow monitors of the `vlan configuration` of vlans that do not exist are ignored: "
            "{0}".format(", ".join(str(vlan_id) for vlan_id in new_orphans)),
        )

    def _vlan_ids(self, text):
        """The vlan ids of a list such as 3900,3905-3907, what cannot be read is ignored."""
        ids = []
        for item in text.split(","):
            vlan_range = self._vlan_range(item)
            if vlan_range:
                ids.extend(range(vlan_range[0], vlan_range[1] + 1))
        return ids

    def normalize_table_data(self, structured, run_cfg_output):
        """Normalize structured output and raw running-config output into
        a single dict to simplify render_config usage.
        This is needed because:
        - The NXOS devices report most of the vlan settings within two
          structured data keys: 'vlanbrief' and 'mtuinfo', but the output is
          incomplete and therefore raw running-config data is also needed.
        - running-config by itself is insufficient because of major differences
          in the cli config syntax across platforms.
        - Thus a helper method combines settings from the separate top-level keys,
          and adds a 'run_cfg' key containing raw cli from the device.
        """
        # device output may be string, convert to list
        structured = ast.literal_eval(str(structured))

        vlanbrief = []
        mtuinfo = []
        if "TABLE_vlanbrief" in structured:
            # SAMPLE: {"TABLE_vlanbriefid": {"ROW_vlanbriefid": {
            #   "vlanshowbr-vlanid": "4", "vlanshowbr-vlanid-utf": "4",
            #   "vlanshowbr-vlanname": "VLAN0004", "vlanshowbr-vlanstate": "active",
            #   "vlanshowbr-shutstate": "noshutdown"}},
            vlanbrief = structured["TABLE_vlanbrief"]["ROW_vlanbrief"]

            # SAMPLE: "TABLE_mtuinfoid": {"ROW_mtuinfoid": {
            #   "vlanshowinfo-vlanid": "4", "vlanshowinfo-media-type": "enet",
            #   "vlanshowinfo-vlanmode": "ce-vlan"}}
            mtuinfo = structured["TABLE_mtuinfo"]["ROW_mtuinfo"]

        if not isinstance(vlanbrief, list):
            # vlanbrief is not a list when only one vlan is found.
            vlanbrief = [vlanbrief]
            mtuinfo = [mtuinfo]

        # split out any per-vlan cli config
        run_cfg_list = re.split(r"[\n^]vlan ", run_cfg_output)

        # Create a list of vlan dicts where each dict contains vlanbrief,
        # mtuinfo, and non-structured running-config data for one vlan.
        vlans = []
        for index, v in enumerate(vlanbrief):
            v["vlan_id"] = v.get("vlanshowbr-vlanid-utf")
            if v["vlan_id"] is None:
                self._module.fail_json(
                    msg="The output of 'show vlan' has an entry without 'vlanshowbr-vlanid-utf': {0}".format(
                        v,
                    ),
                )
            vlan = {}
            vlan.update(v)
            vlan.update(mtuinfo[index])

            vlan["run_cfg"] = ""
            for item in run_cfg_list:
                # Sample match lines
                # 202\n  name Production-Segment-100101\n  vn-segment 100101
                # 5\n  state suspend\n  shutdown\n  name test-changeme\n  vn-segment 942
                # 3801\n  vn-segment 50001
                pattern = r"^{0}\s.*vn-segment".format(v["vlan_id"])
                if re.search(pattern, item, flags=re.DOTALL):
                    vlan["run_cfg"] = item
                    break

            vlans.append(vlan)
        return vlans
