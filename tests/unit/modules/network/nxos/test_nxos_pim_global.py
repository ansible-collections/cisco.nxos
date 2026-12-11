# -*- coding: utf-8 -*-
# Copyright 2025 Red Hat
# GNU General Public License v3.0+
# (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""
Unit tests for the nxos_pim_global Ansible module.

This module tests the behavior of nxos_pim_global including:
- Merged, replaced, overridden and deleted state
- Idempotency of each state
- Rendered, gathered and parsed state
- The special cases of the NX-OS configuration: the SSM range that is one line with a hidden default,
  the group list that is stored for a static RP without one, and the bidir keyword.
"""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.cisco.nxos.plugins.modules import nxos_pim_global

from .nxos_module import TestNxosModule, set_module_args


RUNNING = dedent(
    """\
    ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16
    ip pim rp-address 192.0.2.2 group-list 239.254.0.0/16 bidir
    ip pim rp-address 192.0.2.3 prefix-list PL_RP3
    ip pim rp-address 192.0.2.4 route-map RM_RP4
    ip pim ssm range 232.0.0.0/8 239.255.250.0/24
    ip pim log-neighbor-changes
    ip pim register-rate-limit 100
    ip pim flush-routes
    ip pim bfd
    ip pim anycast-rp 192.0.2.10 192.0.2.11
    ip pim anycast-rp 192.0.2.10 192.0.2.12
    """,
)

RUNNING_CONFIG = {
    "bfd": True,
    "log_neighbor_changes": True,
    "flush_routes": True,
    "register_rate_limit": 100,
    "ssm_range": ["232.0.0.0/8", "239.255.250.0/24"],
    "rp_addresses": [
        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16"},
        {"rp_address": "192.0.2.2", "group_list": "239.254.0.0/16", "bidir": True},
        {"rp_address": "192.0.2.3", "prefix_list": "PL_RP3"},
        {"rp_address": "192.0.2.4", "route_map": "RM_RP4"},
    ],
    "anycast_rps": [{"anycast_rp": "192.0.2.10", "members": ["192.0.2.11", "192.0.2.12"]}],
}


class TestNxosPimGlobalModule(TestNxosModule):
    """Unit tests for the nxos_pim_global."""

    module = nxos_pim_global

    def setUp(self):
        """Set up test fixtures before each test method."""

        super().setUp()

        self.mock_get_resource_connection_facts = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base."
            "resource_module_base.get_resource_connection",
        )
        self.get_resource_connection_facts = self.mock_get_resource_connection_facts.start()

        self.mock_get_config = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.pim_global."
            "pim_global.PimGlobalFacts.get_pim_global_data",
        )
        self.get_config = self.mock_get_config.start()

    def tearDown(self):
        """Clean up after each test method."""

        super().tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_get_config.stop()

    def _run(self, args, have="", changed=True):
        """Run the module with the given arguments against the given running configuration."""

        self.get_config.return_value = have
        set_module_args(args)
        return self.execute_module(changed=changed)

    # merged

    def test_nxos_pim_global_merged_empty(self):
        """Test state merged on a device without global PIM configuration."""

        result = self._run(
            {
                "config": RUNNING_CONFIG,
                "state": "merged",
            },
        )
        self.assertEqual(
            result["commands"],
            [
                "ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16",
                "ip pim rp-address 192.0.2.2 group-list 239.254.0.0/16 bidir",
                "ip pim rp-address 192.0.2.3 prefix-list PL_RP3",
                "ip pim rp-address 192.0.2.4 route-map RM_RP4",
                "ip pim anycast-rp 192.0.2.10 192.0.2.11",
                "ip pim anycast-rp 192.0.2.10 192.0.2.12",
                "ip pim bfd",
                "ip pim log-neighbor-changes",
                "ip pim flush-routes",
                "ip pim register-rate-limit 100",
                "ip pim ssm range 232.0.0.0/8 239.255.250.0/24",
            ],
        )

    def test_nxos_pim_global_merged_idempotent(self):
        """Test idempotency of state merged."""

        self._run({"config": RUNNING_CONFIG, "state": "merged"}, have=RUNNING, changed=False)

    def test_nxos_pim_global_merged_keeps_existing(self):
        """Test that state merged adds to the existing configuration and removes nothing."""

        result = self._run(
            {
                "config": {
                    "rp_addresses": [{"rp_address": "192.0.2.1", "group_list": "239.253.0.0/16"}],
                    "anycast_rps": [{"anycast_rp": "192.0.2.10", "members": ["192.0.2.13"]}],
                },
                "state": "merged",
            },
            have=RUNNING,
        )
        self.assertEqual(
            result["commands"],
            [
                "ip pim rp-address 192.0.2.1 group-list 239.253.0.0/16",
                "ip pim anycast-rp 192.0.2.10 192.0.2.13",
            ],
        )

    def test_nxos_pim_global_merged_rp_without_group_list(self):
        """Test that a static RP without a group list is the RP of all groups."""

        have = "ip pim rp-address 192.0.2.5 group-list 224.0.0.0/4\n"
        config = {"rp_addresses": [{"rp_address": "192.0.2.5"}]}
        self._run({"config": config, "state": "merged"}, have=have, changed=False)
        result = self._run({"config": config, "state": "merged"})
        self.assertEqual(result["commands"], ["ip pim rp-address 192.0.2.5 group-list 224.0.0.0/4"])

    def test_nxos_pim_global_merged_bidir_change(self):
        """Test that a changed bidir keyword replaces the line."""

        have = "ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16\n"
        result = self._run(
            {
                "config": {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16", "bidir": True},
                    ],
                },
                "state": "merged",
            },
            have=have,
        )
        self.assertEqual(
            result["commands"],
            [
                "no ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16",
                "ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16 bidir",
            ],
        )

    def test_nxos_pim_global_merged_ssm_range_replaces_default(self):
        """Test that a range replaces the hidden default as NX-OS does."""

        result = self._run({"config": {"ssm_range": ["239.255.250.0/24"]}, "state": "merged"})
        self.assertEqual(result["commands"], ["ip pim ssm range 239.255.250.0/24"])

    def test_nxos_pim_global_merged_ssm_range_extends(self):
        """Test that state merged extends the configured SSM range."""

        have = "ip pim ssm range 239.255.250.0/24\n"
        result = self._run(
            {"config": {"ssm_range": ["239.255.251.0/24", "239.255.250.0/24"]}, "state": "merged"},
            have=have,
        )
        self.assertEqual(
            result["commands"],
            ["ip pim ssm range 239.255.250.0/24 239.255.251.0/24"],
        )

    def test_nxos_pim_global_merged_ssm_range_order_is_not_a_change(self):
        """Test that the order of the SSM ranges is not a change."""

        have = "ip pim ssm range 239.255.250.0/24 232.0.0.0/8\n"
        self._run(
            {"config": {"ssm_range": ["232.0.0.0/8", "239.255.250.0/24"]}, "state": "merged"},
            have=have,
            changed=False,
        )

    def test_nxos_pim_global_merged_ssm_range_none(self):
        """Test the keyword none, which replaces all ranges."""

        have = "ip pim ssm range 239.255.250.0/24\n"
        result = self._run({"config": {"ssm_range": ["none"]}, "state": "merged"}, have=have)
        self.assertEqual(result["commands"], ["ip pim ssm range none"])
        self._run(
            {"config": {"ssm_range": ["none"]}, "state": "merged"},
            have="ip pim ssm range none\n",
            changed=False,
        )

    def test_nxos_pim_global_merged_ssm_range_from_none(self):
        """Test that a range replaces the keyword none."""

        result = self._run(
            {"config": {"ssm_range": ["239.255.250.0/24"]}, "state": "merged"},
            have="ip pim ssm range none\n",
        )
        self.assertEqual(result["commands"], ["ip pim ssm range 239.255.250.0/24"])

    def test_nxos_pim_global_merged_flag_false(self):
        """Test that a flag that is false is removed in every state and not sent when absent."""

        result = self._run(
            {"config": {"log_neighbor_changes": False, "bfd": False}, "state": "merged"},
            have="ip pim log-neighbor-changes\n",
        )
        self.assertEqual(result["commands"], ["no ip pim log-neighbor-changes"])
        self._run(
            {"config": {"log_neighbor_changes": False}, "state": "merged"},
            have="",
            changed=False,
        )

    def test_nxos_pim_global_merged_register_rate_limit(self):
        """Test a change of the register rate limit."""

        result = self._run(
            {"config": {"register_rate_limit": 200}, "state": "merged"},
            have="ip pim register-rate-limit 100\n",
        )
        self.assertEqual(result["commands"], ["ip pim register-rate-limit 200"])

    # replaced and overridden

    def test_nxos_pim_global_replaced(self):
        """Test state replaced removes what is not given."""

        result = self._run(
            {
                "config": {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16"},
                        {"rp_address": "192.0.2.5", "group_list": "239.253.0.0/16"},
                    ],
                    "anycast_rps": [{"anycast_rp": "192.0.2.10", "members": ["192.0.2.11"]}],
                    "register_rate_limit": 100,
                },
                "state": "replaced",
            },
            have=RUNNING,
        )
        self.assertEqual(
            result["commands"],
            [
                "no ip pim rp-address 192.0.2.2 group-list 239.254.0.0/16 bidir",
                "no ip pim rp-address 192.0.2.3 prefix-list PL_RP3",
                "no ip pim rp-address 192.0.2.4 route-map RM_RP4",
                "no ip pim anycast-rp 192.0.2.10 192.0.2.12",
                "no ip pim bfd",
                "no ip pim log-neighbor-changes",
                "no ip pim flush-routes",
                "no ip pim ssm range 232.0.0.0/8",
                "ip pim rp-address 192.0.2.5 group-list 239.253.0.0/16",
            ],
        )

    def test_nxos_pim_global_replaced_idempotent(self):
        """Test idempotency of state replaced."""

        self._run({"config": RUNNING_CONFIG, "state": "replaced"}, have=RUNNING, changed=False)

    def test_nxos_pim_global_overridden(self):
        """Test state overridden, which behaves as replaced for the global configuration."""

        result = self._run(
            {
                "config": {"ssm_range": ["232.0.0.0/8", "239.255.250.0/24"]},
                "state": "overridden",
            },
            have=RUNNING,
        )
        self.assertEqual(
            result["commands"],
            [
                "no ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16",
                "no ip pim rp-address 192.0.2.2 group-list 239.254.0.0/16 bidir",
                "no ip pim rp-address 192.0.2.3 prefix-list PL_RP3",
                "no ip pim rp-address 192.0.2.4 route-map RM_RP4",
                "no ip pim anycast-rp 192.0.2.10 192.0.2.11",
                "no ip pim anycast-rp 192.0.2.10 192.0.2.12",
                "no ip pim bfd",
                "no ip pim log-neighbor-changes",
                "no ip pim flush-routes",
                "no ip pim register-rate-limit",
            ],
        )

    def test_nxos_pim_global_replaced_ssm_range_to_default(self):
        """Test that the default range resets the line."""

        result = self._run(
            {"config": {"ssm_range": ["232.0.0.0/8"]}, "state": "replaced"},
            have="ip pim ssm range 239.255.250.0/24\n",
        )
        self.assertEqual(result["commands"], ["no ip pim ssm range 239.255.250.0/24"])
        self._run(
            {"config": {"ssm_range": ["232.0.0.0/8"]}, "state": "replaced"},
            have="",
            changed=False,
        )

    def test_nxos_pim_global_replaced_ssm_range_from_none(self):
        """Test that the keyword none is removed to get the default."""

        result = self._run(
            {"config": {"bfd": True, "ssm_range": ["232.0.0.0/8"]}, "state": "replaced"},
            have="ip pim ssm range none\nip pim bfd\n",
        )
        self.assertEqual(result["commands"], ["no ip pim ssm range none"])

    def test_nxos_pim_global_replaced_ssm_range_not_given(self):
        """Test that a SSM range that is not given is removed."""

        result = self._run(
            {"config": {"bfd": True}, "state": "replaced"},
            have="ip pim bfd\nip pim ssm range 239.255.250.0/24\n",
        )
        self.assertEqual(result["commands"], ["no ip pim ssm range 239.255.250.0/24"])

    # deleted

    def test_nxos_pim_global_deleted_all(self):
        """Test state deleted without config."""

        result = self._run({"state": "deleted"}, have=RUNNING)
        self.assertEqual(
            sorted(result["commands"]),
            sorted(
                [
                    "no ip pim rp-address 192.0.2.1 group-list 239.255.0.0/16",
                    "no ip pim rp-address 192.0.2.2 group-list 239.254.0.0/16 bidir",
                    "no ip pim rp-address 192.0.2.3 prefix-list PL_RP3",
                    "no ip pim rp-address 192.0.2.4 route-map RM_RP4",
                    "no ip pim anycast-rp 192.0.2.10 192.0.2.11",
                    "no ip pim anycast-rp 192.0.2.10 192.0.2.12",
                    "no ip pim bfd",
                    "no ip pim log-neighbor-changes",
                    "no ip pim flush-routes",
                    "no ip pim register-rate-limit",
                    "no ip pim ssm range 232.0.0.0/8",
                ],
            ),
        )

    def test_nxos_pim_global_deleted_idempotent(self):
        """Test idempotency of state deleted."""

        self._run({"state": "deleted"}, have="", changed=False)

    def test_nxos_pim_global_deleted_listed(self):
        """Test that state deleted removes only what is listed."""

        result = self._run(
            {
                "config": {
                    "rp_addresses": [{"rp_address": "192.0.2.3", "prefix_list": "PL_RP3"}],
                    "anycast_rps": [{"anycast_rp": "192.0.2.10", "members": ["192.0.2.12"]}],
                    "bfd": True,
                    "register_rate_limit": 100,
                    "ssm_range": ["239.255.250.0/24"],
                },
                "state": "deleted",
            },
            have=RUNNING,
        )
        self.assertEqual(
            result["commands"],
            [
                "no ip pim rp-address 192.0.2.3 prefix-list PL_RP3",
                "no ip pim anycast-rp 192.0.2.10 192.0.2.12",
                "no ip pim bfd",
                "no ip pim register-rate-limit",
                "no ip pim ssm range 232.0.0.0/8",
            ],
        )

    def test_nxos_pim_global_deleted_listed_not_present(self):
        """Test that state deleted does nothing for configuration that is not on the device."""

        self._run(
            {
                "config": {
                    "rp_addresses": [{"rp_address": "192.0.2.99", "group_list": "239.1.0.0/16"}],
                },
                "state": "deleted",
            },
            have=RUNNING,
            changed=False,
        )

    # rendered, gathered and parsed

    def test_nxos_pim_global_rendered(self):
        """Test state rendered."""

        set_module_args(
            {
                "config": {
                    "bfd": True,
                    "rp_addresses": [{"rp_address": "192.0.2.1"}],
                    "ssm_range": ["none"],
                },
                "state": "rendered",
            },
        )
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["rendered"],
            [
                "ip pim rp-address 192.0.2.1 group-list 224.0.0.0/4",
                "ip pim bfd",
                "ip pim ssm range none",
            ],
        )

    def test_nxos_pim_global_gathered(self):
        """Test state gathered."""

        self.get_config.return_value = RUNNING
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["gathered"], RUNNING_CONFIG)

    def test_nxos_pim_global_gathered_empty(self):
        """Test state gathered without PIM configuration."""

        self.get_config.return_value = ""
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["gathered"], {})

    def test_nxos_pim_global_parsed(self):
        """Test state parsed."""

        set_module_args({"running_config": RUNNING, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["parsed"], RUNNING_CONFIG)

    def test_nxos_pim_global_parsed_ssm_none_and_whitespace(self):
        """Test parsing of the keyword none, of an RP for all groups and of trailing whitespace."""

        running = (
            "ip pim ssm range none  \n"
            "ip pim rp-address 192.0.2.5 group-list 224.0.0.0/4   \n"
            "ip pim anycast-rp 192.0.2.10 192.0.2.11\t\n"
            "ip pim sparse-mode\n"
        )
        set_module_args({"running_config": running, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["parsed"],
            {
                "ssm_range": ["none"],
                "rp_addresses": [{"rp_address": "192.0.2.5", "group_list": "224.0.0.0/4"}],
                "anycast_rps": [{"anycast_rp": "192.0.2.10", "members": ["192.0.2.11"]}],
            },
        )

    def test_nxos_pim_global_parsed_crlf_line_endings(self):
        """Test that the lines of a device that ends them with CRLF are parsed and gathered."""

        running = RUNNING.replace("\n", "\r\n")
        set_module_args({"running_config": running, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["parsed"], RUNNING_CONFIG)
        # the same text is idempotent as the existing configuration
        self._run({"config": RUNNING_CONFIG, "state": "merged"}, have=running, changed=False)

    def test_nxos_pim_global_parsed_ignores_rp_with_other_keywords(self):
        """Test that a static RP line with a keyword other than the supported ones is not parsed."""

        running = (
            "ip pim rp-address 192.0.2.5 group-list 239.250.0.0/16\n"
            "ip pim rp-address 192.0.2.6 group-list 239.251.0.0/16 other-keyword\n"
        )
        set_module_args({"running_config": running, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["parsed"],
            {"rp_addresses": [{"rp_address": "192.0.2.5", "group_list": "239.250.0.0/16"}]},
        )

    def test_nxos_pim_global_replaced_keeps_rp_with_other_keywords(self):
        """Test that replaced neither sees nor removes a static RP line with another keyword."""

        have = (
            "ip pim rp-address 192.0.2.5 group-list 239.250.0.0/16\n"
            "ip pim rp-address 192.0.2.6 group-list 239.251.0.0/16 other-keyword\n"
        )
        self._run(
            {
                "config": {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.5", "group_list": "239.250.0.0/16"},
                    ],
                },
                "state": "replaced",
            },
            have=have,
            changed=False,
        )

    def test_nxos_pim_global_deleted_keeps_rp_with_other_keywords(self):
        """Test that deleted removes the supported static RP but not one with another keyword."""

        have = (
            "ip pim rp-address 192.0.2.5 group-list 239.250.0.0/16\n"
            "ip pim rp-address 192.0.2.6 group-list 239.251.0.0/16 other-keyword\n"
        )
        result = self._run({"state": "deleted"}, have=have)
        self.assertEqual(
            result["commands"],
            ["no ip pim rp-address 192.0.2.5 group-list 239.250.0.0/16"],
        )

    # validation

    def test_nxos_pim_global_rp_group_sources_are_exclusive(self):
        """Test that the group list, prefix list and route map are mutually exclusive."""

        set_module_args(
            {
                "config": {
                    "rp_addresses": [
                        {
                            "rp_address": "192.0.2.1",
                            "group_list": "239.1.0.0/16",
                            "prefix_list": "PL",
                        },
                    ],
                },
                "state": "merged",
            },
        )
        result = self.execute_module(failed=True)
        self.assertIn("mutually exclusive", result["msg"])

    def test_nxos_pim_global_empty_config_is_rejected(self):
        """Test that an empty config is rejected for the states that need one, and nothing is sent."""

        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                set_module_args({"config": {}, "state": state})
                result = self.execute_module(failed=True)
                self.assertEqual(
                    result["msg"],
                    "value of config parameter must not be empty for state %s" % state,
                )
                self.assertNotIn("commands", result)

    def test_nxos_pim_global_parsed_empty_running_config_is_rejected(self):
        """Test that state parsed without text to parse is rejected."""

        set_module_args({"running_config": "", "state": "parsed"})
        result = self.execute_module(failed=True)
        self.assertEqual(
            result["msg"],
            "value of running_config parameter must not be empty for state parsed",
        )

    def test_nxos_pim_global_deleted_empty_config_removes_everything(self):
        """Test that state deleted with an empty config is the same as without a config."""

        without_config = self._run({"state": "deleted"}, have=RUNNING)
        with_empty_config = self._run({"config": {}, "state": "deleted"}, have=RUNNING)
        self.assertTrue(with_empty_config["changed"])
        self.assertEqual(with_empty_config["commands"], without_config["commands"])

    def test_nxos_pim_global_deleted_empty_config_idempotent(self):
        """Test that state deleted with an empty config on a device without PIM configuration changes nothing."""

        result = self._run({"config": {}, "state": "deleted"}, have="", changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_pim_global_parsed_without_pim_lines(self):
        """Test that text without global PIM lines is parsed to an empty configuration."""

        set_module_args({"running_config": "foo\nbar baz\n", "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["parsed"], {})
        self.assertNotIn("commands", result)

    def test_nxos_pim_global_config_is_required(self):
        """Test that the states that change or render configuration need a config."""

        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                set_module_args({"state": state})
                result = self.execute_module(failed=True)
                self.assertEqual(
                    result["msg"],
                    "state is %s but all of the following are missing: config" % state,
                )

    def test_nxos_pim_global_parsed_needs_running_config(self):
        """Test that state parsed without running_config is rejected."""

        set_module_args({"state": "parsed"})
        result = self.execute_module(failed=True)
        self.assertEqual(
            result["msg"],
            "state is parsed but all of the following are missing: running_config",
        )

    def test_nxos_pim_global_config_and_running_config_are_exclusive(self):
        """Test that config and running_config cannot be given together."""

        set_module_args({"config": {"bfd": True}, "running_config": RUNNING, "state": "parsed"})
        result = self.execute_module(failed=True)
        self.assertEqual(result["msg"], "parameters are mutually exclusive: config|running_config")

    def test_nxos_pim_global_invalid_state(self):
        """Test that a state that does not exist is rejected."""

        set_module_args({"config": {"bfd": True}, "state": "present"})
        result = self.execute_module(failed=True)
        self.assertIn("value of state must be one of: merged, replaced, overridden", result["msg"])

    def test_nxos_pim_global_rp_address_is_required(self):
        """Test that a static RP needs its address."""

        set_module_args(
            {"config": {"rp_addresses": [{"group_list": "239.1.0.0/16"}]}, "state": "merged"},
        )
        result = self.execute_module(failed=True)
        self.assertEqual(
            result["msg"],
            "missing required arguments: rp_address found in config -> rp_addresses",
        )

    def test_nxos_pim_global_anycast_rp_is_required(self):
        """Test that an anycast RP set needs its address."""

        set_module_args(
            {"config": {"anycast_rps": [{"members": ["192.0.2.11"]}]}, "state": "merged"},
        )
        result = self.execute_module(failed=True)
        self.assertEqual(
            result["msg"],
            "missing required arguments: anycast_rp found in config -> anycast_rps",
        )

    def test_nxos_pim_global_register_rate_limit_must_be_a_number(self):
        """Test that a register rate limit that is not a number is rejected."""

        set_module_args({"config": {"register_rate_limit": "fast"}, "state": "merged"})
        result = self.execute_module(failed=True)
        self.assertIn("register_rate_limit", result["msg"])
        self.assertIn("unable to convert to int", result["msg"])

    def test_nxos_pim_global_unknown_option_is_rejected(self):
        """Test that an option that does not exist is rejected."""

        set_module_args({"config": {"nonsense": True}, "state": "merged"})
        result = self.execute_module(failed=True)
        self.assertIn("Unsupported parameters", result["msg"])
        self.assertIn("config.nonsense", result["msg"])

    def test_nxos_pim_global_rejects_line_breaks(self):
        """Test that CR/LF characters in CLI-interpolated string values are rejected across states."""

        cases = [
            (
                "ssm_range_lf",
                {"ssm_range": ["239.255.250.0/24\nusername rogue"]},
                "config.ssm_range[0]",
            ),
            (
                "ssm_range_cr",
                {"ssm_range": ["239.255.250.0/24\r"]},
                "config.ssm_range[0]",
            ),
            (
                "rp_address_lf",
                {"rp_addresses": [{"rp_address": "192.0.2.1\n"}]},
                "config.rp_addresses[0].rp_address",
            ),
            (
                "rp_group_list_lf",
                {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16\n"},
                    ],
                },
                "config.rp_addresses[0].group_list",
            ),
            (
                "rp_prefix_list_cr",
                {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "prefix_list": "PL_RP3\r\nip pim bfd"},
                    ],
                },
                "config.rp_addresses[0].prefix_list",
            ),
            (
                "rp_route_map_lf",
                {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "route_map": "RM_RP4\nip pim bfd"},
                    ],
                },
                "config.rp_addresses[0].route_map",
            ),
            (
                "anycast_rp_lf",
                {
                    "anycast_rps": [
                        {"anycast_rp": "192.0.2.10\n", "members": ["192.0.2.11"]},
                    ],
                },
                "config.anycast_rps[0].anycast_rp",
            ),
            (
                "anycast_member_cr",
                {
                    "anycast_rps": [
                        {"anycast_rp": "192.0.2.10", "members": ["192.0.2.11\r"]},
                    ],
                },
                "config.anycast_rps[0].members[0]",
            ),
        ]

        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for name, config, expected_path in cases:
                with self.subTest(state=state, case=name):
                    self.get_config.return_value = RUNNING
                    set_module_args({"config": config, "state": state})
                    result = self.execute_module(failed=True)
                    self.assertIn("Line breaks are not allowed", result["msg"])
                    self.assertIn(expected_path, result["msg"])
                    self.assertNotIn("commands", result)
                    self.assertNotIn("rendered", result)

    def test_nxos_pim_global_rejects_duplicate_ssm_range(self):
        """Test that duplicate entries in ssm_range are rejected across states."""

        config = {"ssm_range": ["239.255.250.0/24", "239.255.250.0/24"]}
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                self.get_config.return_value = RUNNING
                set_module_args({"config": config, "state": state})
                result = self.execute_module(failed=True)
                self.assertIn("Duplicate ssm_range", result["msg"])
                self.assertIn("239.255.250.0/24", result["msg"])

    def test_nxos_pim_global_rejects_duplicate_rp_addresses(self):
        """Test that duplicate static RP entries (including implicit 224.0.0.0/4) are rejected."""

        cases = [
            (
                "explicit_duplicate",
                {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16"},
                        {"rp_address": "192.0.2.1", "group_list": "239.255.0.0/16", "bidir": True},
                    ],
                },
            ),
            (
                "implicit_all_groups_duplicate",
                {
                    "rp_addresses": [
                        {"rp_address": "192.0.2.1"},
                        {"rp_address": "192.0.2.1", "group_list": "224.0.0.0/4"},
                    ],
                },
            ),
        ]

        for name, config in cases:
            for state in ("merged", "replaced", "rendered"):
                with self.subTest(case=name, state=state):
                    self.get_config.return_value = ""
                    set_module_args({"config": config, "state": state})
                    result = self.execute_module(failed=True)
                    self.assertIn("Duplicate rp_addresses", result["msg"])
                    self.assertIn("192.0.2.1", result["msg"])

    def test_nxos_pim_global_rejects_duplicate_anycast_rps(self):
        """Test that duplicate anycast_rp entries and duplicate members are rejected."""

        cases = [
            (
                "duplicate_anycast_rp",
                {
                    "anycast_rps": [
                        {"anycast_rp": "192.0.2.10", "members": ["192.0.2.11"]},
                        {"anycast_rp": "192.0.2.10", "members": ["192.0.2.12"]},
                    ],
                },
                "Duplicate anycast_rp",
            ),
            (
                "duplicate_member",
                {
                    "anycast_rps": [
                        {"anycast_rp": "192.0.2.10", "members": ["192.0.2.11", "192.0.2.11"]},
                    ],
                },
                "Duplicate member",
            ),
        ]

        for name, config, expected in cases:
            for state in ("merged", "replaced", "rendered"):
                with self.subTest(case=name, state=state):
                    self.get_config.return_value = ""
                    set_module_args({"config": config, "state": state})
                    result = self.execute_module(failed=True)
                    self.assertIn(expected, result["msg"])
                    self.assertIn("192.0.2.10", result["msg"])

    def test_nxos_pim_global_deleted_ssm_range_not_configured_is_noop(self):
        """Test that state deleted with ssm_range skips reset when none of the listed ranges is in have."""

        have = "ip pim ssm range 232.0.0.0/8 239.255.250.0/24\n"
        self._run(
            {"config": {"ssm_range": ["239.1.1.0/24"]}, "state": "deleted"},
            have=have,
            changed=False,
        )
        self._run(
            {"config": {"ssm_range": ["none"]}, "state": "deleted"},
            have=have,
            changed=False,
        )

    def test_nxos_pim_global_deleted_ssm_range_none_when_configured(self):
        """Test that state deleted with ssm_range: [none] resets the line when none is configured."""

        result = self._run(
            {"config": {"ssm_range": ["none"]}, "state": "deleted"},
            have="ip pim ssm range none\n",
        )
        self.assertEqual(result["commands"], ["no ip pim ssm range none"])

    def test_nxos_pim_global_rejects_ssm_range_none_with_other_ranges(self):
        """Test that combining 'none' with another SSM range is rejected across all config states."""

        config = {"ssm_range": ["none", "239.1.1.0/24"]}
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                self.get_config.return_value = RUNNING
                set_module_args({"config": config, "state": state})
                result = self.execute_module(failed=True)
                self.assertIn("none", result["msg"])
                self.assertIn("config.ssm_range", result["msg"])
                self.assertNotIn("commands", result)
                self.assertNotIn("rendered", result)

    def test_nxos_pim_global_parsed_rp_same_name_different_selectors(self):
        """Test that prefix-list and route-map with the same name for one RP parse as separate entries."""

        running = (
            "ip pim rp-address 192.0.2.1 prefix-list SHARED\n"
            "ip pim rp-address 192.0.2.1 route-map SHARED\n"
        )
        set_module_args({"running_config": running, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["parsed"],
            {
                "rp_addresses": [
                    {"rp_address": "192.0.2.1", "prefix_list": "SHARED"},
                    {"rp_address": "192.0.2.1", "route_map": "SHARED"},
                ],
            },
        )

    def test_nxos_pim_global_rejects_empty_rp_and_anycast_addresses(self):
        """Test that empty/whitespace rp_address and anycast_rp fail cleanly instead of KeyError."""

        cases = [
            ({"rp_addresses": [{"rp_address": ""}]}, "config.rp_addresses[0].rp_address"),
            ({"rp_addresses": [{"rp_address": "   "}]}, "config.rp_addresses[0].rp_address"),
            (
                {"anycast_rps": [{"anycast_rp": "", "members": ["192.0.2.1"]}]},
                "config.anycast_rps[0].anycast_rp",
            ),
            (
                {"anycast_rps": [{"anycast_rp": "   ", "members": ["192.0.2.1"]}]},
                "config.anycast_rps[0].anycast_rp",
            ),
        ]
        for cfg, expected_path in cases:
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(cfg=cfg, state=state):
                    self.get_config.return_value = ""
                    set_module_args({"config": cfg, "state": state})
                    result = self.execute_module(failed=True)
                    self.assertIn(expected_path, result["msg"])
                    self.assertIn("must not be empty", result["msg"])

    def test_nxos_pim_global_parsed_sorts_addresses_numerically(self):
        """Test that RP addresses, anycast RPs, and members sort numerically by IP."""

        running = (
            "ip pim rp-address 192.0.2.10 group-list 239.1.0.0/16\n"
            "ip pim rp-address 192.0.2.2 group-list 239.1.0.0/16\n"
            "ip pim anycast-rp 192.0.2.20 192.0.2.10\n"
            "ip pim anycast-rp 192.0.2.20 192.0.2.2\n"
            "ip pim anycast-rp 192.0.2.3 192.0.2.1\n"
        )
        set_module_args({"running_config": running, "state": "parsed"})
        result = self.execute_module(changed=False)
        self.assertEqual(
            [r["rp_address"] for r in result["parsed"]["rp_addresses"]],
            ["192.0.2.2", "192.0.2.10"],
        )
        self.assertEqual(
            result["parsed"]["anycast_rps"],
            [
                {"anycast_rp": "192.0.2.3", "members": ["192.0.2.1"]},
                {"anycast_rp": "192.0.2.20", "members": ["192.0.2.2", "192.0.2.10"]},
            ],
        )

    def test_nxos_pim_global_facts_none_data_does_not_fail(self):
        """Test that None returned by get_pim_global_data does not raise AttributeError."""

        self.get_config.return_value = None
        set_module_args({"state": "gathered"})
        result = self.execute_module(changed=False)
        self.assertEqual(result["gathered"], {})
