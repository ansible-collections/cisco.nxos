# -*- coding: utf-8 -*-
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
The nxos_pim_global config file.
It is in this file where the current configuration (as dict)
is compared to the provided configuration (as dict) and the command set
necessary to bring the current configuration to its desired end-state is
created.
"""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module import (
    ResourceModule,
)

from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.facts import (
    Facts,
)
from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.rm_templates.pim_global import (
    PimGlobalTemplate,
)


# Standard IANA multicast constants used by NX-OS defaults (not host/endpoint IPs):
# a static RP without a group-list/prefix-list/route-map covers all groups (224.0.0.0/4),
# and the default SSM range is 232.0.0.0/8.
RP_ALL_GROUPS = "224.0.0.0/4"  # NOSONAR IANA multicast all-groups default prefix
DEFAULT_SSM_RANGE = "232.0.0.0/8"  # NOSONAR IANA RFC 4607 default SSM prefix

# options that are a flag in the running-config
FLAGS = ("bfd", "log_neighbor_changes", "flush_routes")

# template / data keys referenced repeatedly across helpers
KEY_RP_ADDRESS = "rp_address"
KEY_ANYCAST_RP = "anycast_rp"
KEY_SSM_RANGE = "ssm_range"
KEY_REGISTER_RATE_LIMIT = "register_rate_limit"


class PimGlobal(ResourceModule):
    """The nxos_pim_global config class."""

    def __init__(self, module):
        super().__init__(
            empty_fact_val={},
            facts_module=Facts(module),
            module=module,
            resource="pim_global",
            tmplt=PimGlobalTemplate(),
        )

    def execute_module(self):
        """Execute the module."""

        if self.state not in ["parsed", "gathered"]:
            self.generate_commands()
            self.run_commands()
        return self.result

    def generate_commands(self):
        """
        Generate configuration commands to send based on
        want, have and desired state.
        """
        wantd = self._normalize(self.want, strict=True)
        haved = self._normalize(self.have, strict=False)

        # If state is 'merged', merge want onto have before compare.
        if self.state == "merged":
            wantd = self._merge(haved, wantd)

        # If state is 'deleted', everything is removed, or only what is listed in config.
        if self.state == "deleted":
            wantd = self._remaining(haved, wantd) if self.want else self._normalize({})

        self._compare(want=wantd, have=haved)

    def _validate_single_line(self, value, option_path):
        """Reject CR/LF in string values interpolated into device CLI commands."""
        if isinstance(value, str) and ("\n" in value or "\r" in value):
            self._module.fail_json(
                msg="Line breaks are not allowed in %s." % option_path,
            )

    def _normalize_ssm_range(self, ranges, strict=False):
        """Validate and return the SSM range list."""
        result = []
        seen = set()
        for idx, item in enumerate(ranges):
            if strict:
                self._validate_single_line(item, "config.ssm_range[%d]" % idx)
                if item in seen:
                    self._module.fail_json(
                        msg="Duplicate ssm_range entry '%s' in config.ssm_range." % item,
                    )
                seen.add(item)
            result.append(item)
        if strict and "none" in seen and len(result) > 1:
            self._module.fail_json(
                msg="'none' cannot be combined with other entries in config.ssm_range.",
            )
        return result

    def _normalize_rp_entry(self, rp, idx, strict=False):
        """Build a normalized static RP dict and its (rp_address, selector_type, matcher) key."""
        rp_address = rp.get(KEY_RP_ADDRESS) or ""
        if strict:
            self._validate_single_line(
                rp_address,
                "config.rp_addresses[%d].rp_address" % idx,
            )
            if not rp_address.strip():
                self._module.fail_json(
                    msg="config.rp_addresses[%d].rp_address must not be empty." % idx,
                )

        entry = {KEY_RP_ADDRESS: rp_address}
        selector_key = None
        for field in ("prefix_list", "route_map", "group_list"):
            val = rp.get(field)
            if val:
                if strict:
                    self._validate_single_line(
                        val,
                        "config.rp_addresses[%d].%s" % (idx, field),
                    )
                entry[field] = val
                selector_key = (field, val)
                break

        if selector_key is None:
            entry["group_list"] = RP_ALL_GROUPS
            selector_key = ("group_list", RP_ALL_GROUPS)

        if rp.get("bidir"):
            entry["bidir"] = True

        return (rp_address, selector_key[0], selector_key[1]), entry

    def _normalize_rps(self, rp_list, strict=False):
        """Convert rp_addresses list to a dict keyed by (rp_address, selector_type, matcher)."""
        rps = {}
        for idx, rp in enumerate(rp_list):
            key, entry = self._normalize_rp_entry(rp, idx, strict=strict)
            if strict and key in rps:
                self._module.fail_json(
                    msg="Duplicate rp_addresses entry for rp_address '%s' and %s '%s' in config.rp_addresses."
                    % key,
                )
            rps[key] = entry
        return rps

    def _normalize_anycast(self, anycast_list, strict=False):
        """Convert anycast_rps list to a dict keyed by (anycast_rp, member)."""
        anycast_map = {}
        seen_rps = set()
        for idx, anycast in enumerate(anycast_list):
            anycast_rp = anycast.get(KEY_ANYCAST_RP) or ""
            if strict:
                self._validate_single_line(
                    anycast_rp,
                    "config.anycast_rps[%d].anycast_rp" % idx,
                )
                if not anycast_rp.strip():
                    self._module.fail_json(
                        msg="config.anycast_rps[%d].anycast_rp must not be empty." % idx,
                    )
                if anycast_rp in seen_rps:
                    self._module.fail_json(
                        msg="Duplicate anycast_rp '%s' in config.anycast_rps." % anycast_rp,
                    )
                seen_rps.add(anycast_rp)
            self._add_anycast_members(
                anycast_map,
                anycast_rp,
                anycast.get("members") or [],
                idx,
                strict=strict,
            )
        return anycast_map

    def _add_anycast_members(self, anycast_map, anycast_rp, members, rp_idx, strict=False):
        """Validate and insert anycast RP members into anycast_map."""
        for m_idx, member in enumerate(members):
            if strict:
                self._validate_single_line(
                    member,
                    "config.anycast_rps[%d].members[%d]" % (rp_idx, m_idx),
                )
            key = (anycast_rp, member)
            if strict and key in anycast_map:
                self._module.fail_json(
                    msg="Duplicate member '%s' for anycast_rp '%s' in config.anycast_rps."
                    % (member, anycast_rp),
                )
            anycast_map[key] = {
                KEY_ANYCAST_RP: anycast_rp,
                "member": member,
            }

    def _normalize(self, config, strict=False):
        """
        Convert the facts or argspec data to the shape that is compared.

        Static RPs and anycast RP members become dictionaries with one entry per
        configuration line.
        """
        config = config or {}
        data = {
            KEY_SSM_RANGE: self._normalize_ssm_range(
                config.get(KEY_SSM_RANGE) or [],
                strict=strict,
            ),
            KEY_REGISTER_RATE_LIMIT: config.get(KEY_REGISTER_RATE_LIMIT),
            "rps": self._normalize_rps(config.get("rp_addresses") or [], strict=strict),
            "anycast": self._normalize_anycast(config.get("anycast_rps") or [], strict=strict),
        }
        for flag in FLAGS:
            data[flag] = config.get(flag)
        return data

    @staticmethod
    def _merge(have, want):
        """
        Add what is given in want to have.

        The SSM range is one list in NX-OS, so the ranges of want are added to the
        configured ranges. The keyword none stands alone.
        """
        merged = {}
        merged["rps"] = dict(have["rps"])
        merged["rps"].update(want["rps"])
        merged["anycast"] = dict(have["anycast"])
        merged["anycast"].update(want["anycast"])
        for key in (KEY_REGISTER_RATE_LIMIT,) + FLAGS:
            merged[key] = want[key] if want[key] is not None else have[key]

        if want[KEY_SSM_RANGE]:
            if "none" in want[KEY_SSM_RANGE]:
                merged[KEY_SSM_RANGE] = ["none"]
            else:
                merged[KEY_SSM_RANGE] = [r for r in have[KEY_SSM_RANGE] if r != "none"] + [
                    r for r in want[KEY_SSM_RANGE] if r not in have[KEY_SSM_RANGE]
                ]
        else:
            merged[KEY_SSM_RANGE] = have[KEY_SSM_RANGE]
        return merged

    @staticmethod
    def _remaining(have, want):
        """
        Build the configuration that is left after state deleted.

        Everything in have stays except what is listed in want, so that comparing
        against it only negates what is listed.
        """
        want_ssm = want[KEY_SSM_RANGE]
        have_ssm = have[KEY_SSM_RANGE]
        if want_ssm and any(r in have_ssm for r in want_ssm):
            remaining_ssm = []
        else:
            remaining_ssm = have_ssm
        remaining = {
            "rps": {k: v for k, v in have["rps"].items() if k not in want["rps"]},
            "anycast": {k: v for k, v in have["anycast"].items() if k not in want["anycast"]},
            KEY_SSM_RANGE: remaining_ssm,
        }
        for key in (KEY_REGISTER_RATE_LIMIT,) + FLAGS:
            remaining[key] = None if want[key] is not None else have[key]
        return remaining

    def _compare(self, want, have):
        """
        Compare want and have and add the commands.

        The commands that remove configuration come first so that a changed line
        (for example a static RP that changes to bidir) is replaced.
        """
        remove_all = self.state in ["replaced", "overridden", "deleted"]
        additions = []

        self._compare_rps(want["rps"], have["rps"], remove_all, additions)
        self._compare_anycast(want["anycast"], have["anycast"], remove_all, additions)
        self._compare_flags(want, have, remove_all, additions)
        self._compare_register_rate_limit(want, have, remove_all, additions)
        self._compare_ssm_range(want[KEY_SSM_RANGE], have[KEY_SSM_RANGE], remove_all, additions)

        for parser, data in additions:
            self.addcmd(data, parser, False)

    def _compare_rps(self, want_rps, have_rps, remove_all, additions):
        """Emit static RP removals and collect additions."""
        for key, entry in have_rps.items():
            wanted = want_rps.get(key)
            if (wanted is None and remove_all) or (wanted is not None and wanted != entry):
                self.addcmd(entry, KEY_RP_ADDRESS, True)
        for key, entry in want_rps.items():
            if entry != have_rps.get(key):
                additions.append((KEY_RP_ADDRESS, entry))

    def _compare_anycast(self, want_anycast, have_anycast, remove_all, additions):
        """Emit anycast RP member removals and collect additions."""
        for key, entry in have_anycast.items():
            if key not in want_anycast and remove_all:
                self.addcmd(entry, KEY_ANYCAST_RP, True)
        for key, entry in want_anycast.items():
            if key not in have_anycast:
                additions.append((KEY_ANYCAST_RP, entry))

    def _compare_flags(self, want, have, remove_all, additions):
        """Emit global PIM boolean flag removals and collect additions."""
        for flag in FLAGS:
            if want[flag] is True and not have[flag]:
                additions.append((flag, {flag: True}))
            elif have[flag] and (want[flag] is False or (want[flag] is None and remove_all)):
                self.addcmd({flag: True}, flag, True)

    def _compare_register_rate_limit(self, want, have, remove_all, additions):
        """Emit register-rate-limit removal or collect addition."""
        want_limit = want[KEY_REGISTER_RATE_LIMIT]
        have_limit = have[KEY_REGISTER_RATE_LIMIT]
        if want_limit is not None and want_limit != have_limit:
            additions.append((KEY_REGISTER_RATE_LIMIT, {KEY_REGISTER_RATE_LIMIT: want_limit}))
        elif want_limit is None and have_limit is not None and remove_all:
            self.addcmd(
                {KEY_REGISTER_RATE_LIMIT: have_limit},
                KEY_REGISTER_RATE_LIMIT,
                True,
            )

    def _compare_ssm_range(self, want_ssm, have_ssm, remove_all, additions):
        """
        Emit SSM range removal or collect addition.

        SSM range is one line that replaces the previous one. Removing any range
        resets the line to the default 232.0.0.0/8, which is not displayed.
        """
        if not want_ssm:
            if have_ssm and remove_all:
                self.addcmd({KEY_SSM_RANGE: have_ssm}, KEY_SSM_RANGE, True)
            return

        if set(want_ssm) == set(have_ssm):
            return

        if set(want_ssm) == {DEFAULT_SSM_RANGE}:
            if have_ssm:
                self.addcmd({KEY_SSM_RANGE: have_ssm}, KEY_SSM_RANGE, True)
        else:
            additions.append((KEY_SSM_RANGE, {KEY_SSM_RANGE: want_ssm}))
