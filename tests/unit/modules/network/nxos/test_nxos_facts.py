#
# This file is part of Ansible
#
# Ansible is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ansible is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ansible.  If not, see <http://www.gnu.org/licenses/>.

# Make coding more python3-ish
from __future__ import absolute_import, division, print_function


__metaclass__ = type
from unittest.mock import patch

from ansible_collections.cisco.nxos.plugins.modules import nxos_facts
from ansible_collections.cisco.nxos.tests.unit.modules.utils import set_module_args

from .nxos_module import TestNxosModule, load_fixture


class TestNxosFactsModule(TestNxosModule):
    module = nxos_facts

    def setUp(self):
        super(TestNxosFactsModule, self).setUp()
        self.mock_run_commands = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base.run_commands",
        )
        self.run_commands = self.mock_run_commands.start()

        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.facts.facts.get_resource_connection",
        )
        self.get_resource_connection = self.mock_get_resource_connection.start()

        self.mock_get_capabilities = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base.get_capabilities",
        )
        self.get_capabilities = self.mock_get_capabilities.start()
        self.get_capabilities.return_value = {
            "device_info": {
                "network_os": "nxos",
                "network_os_hostname": "nxos9k",
                "network_os_image": "bootflash:///nxos64-cs.10.3.1.F.bin",
                "network_os_model": "9WQOE7E35N3",
                "network_os_version": "10.3(1)",
            },
            "network_api": "cliconf",
        }
        self.mock_connection = patch(
            "ansible_collections.cisco.nxos.plugins.modules.nxos_facts.Connection",
        )
        self.connection = self.mock_connection.start()
        self.connection_instance = self.connection.return_value

    def load_fixtures(self, commands=None, device=""):
        def load_from_file(*args, **kwargs):
            module, commands = args
            output = list()

            for command in commands:
                if isinstance(command, dict):
                    command = command["command"]
                filename = str(command).split(" | ", 1)[0].replace(" ", "_")
                output.append(load_fixture("nxos_facts", filename))
            return output

        self.run_commands.side_effect = load_from_file

    def tearDown(self):
        super(TestNxosFactsModule, self).tearDown()
        self.mock_run_commands.stop()
        self.mock_get_capabilities.stop()

    def test_nxos_facts_interface(self):
        set_module_args(dict(gather_subset="interfaces"))
        result = self.execute_module()
        self.assertEqual(
            result["ansible_facts"]["ansible_net_all_ipv4_addresses"][0],
            "192.168.255.115",
        )
        self.assertEqual(
            result["ansible_facts"]["ansible_net_all_ipv6_addresses"][0],
            "2001:db8:8086:5554::1/31",
        )
        self.assertEqual(
            result["ansible_facts"]["ansible_net_interfaces"]["Ethernet1/1"]["macaddress"],
            "5254.0014.c104",
        )

    def test_nxos_facts_ipv6_interface_no_table_addr(self):
        """Test that IPv6 interfaces without TABLE_addr don't cause KeyError."""
        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        # Create a mock module
        module = MagicMock()

        # Create Interfaces instance
        interfaces_obj = Interfaces(module)

        # Pre-populate interfaces dict (simulating show interface output)
        interfaces_obj.facts = {
            "interfaces": {
                "Vlan100": {
                    "state": "up",
                    "macaddress": "5254.0014.c104",
                    "mtu": "1500",
                },
            },
            "all_ipv4_addresses": [],
            "all_ipv6_addresses": [],
        }

        # Mock data with IPv6 interface that has no TABLE_addr (only prefix)
        ipv6_data = {
            "TABLE_intf": {
                "ROW_intf": {
                    "intf-name": "Vlan100",
                    "prefix": "2001:db8::/64",
                    "forwarding-enabled": "enabled",
                },
            },
        }

        # This should not raise KeyError
        interfaces_obj.populate_structured_ipv6_interfaces(ipv6_data)

        # Verify that all_ipv6_addresses is still empty (no address was added)
        self.assertEqual(len(interfaces_obj.facts["all_ipv6_addresses"]), 0)

        # Verify that ipv6 key was added to the interface with prefix info
        self.assertIn("ipv6", interfaces_obj.facts["interfaces"]["Vlan100"])
        self.assertEqual(
            interfaces_obj.facts["interfaces"]["Vlan100"]["ipv6"]["subnet"],
            "2001:db8::/64",
        )

    def test_nxos_facts_ipv6_multiple_vlan_interfaces(self):
        # Test for multiple VLAN interfaces with IPv6 addresses
        import json
        import os

        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        module = MagicMock()
        interfaces_obj = Interfaces(module)

        # Setup interfaces dict with two VLAN interfaces
        interfaces_obj.facts = {
            "interfaces": {
                "Vlan101": {
                    "state": "up",
                    "macaddress": "5254.0014.c104",
                    "mtu": "1500",
                },
                "Vlan102": {
                    "state": "up",
                    "macaddress": "5254.0014.c105",
                    "mtu": "1500",
                },
            },
            "all_ipv4_addresses": [],
            "all_ipv6_addresses": [],
        }

        # Load fixture with two VLAN interfaces
        fixture_path = os.path.join(
            os.path.dirname(__file__),
            "fixtures",
            "nxos_facts",
            "show_ipv6_interface_vrf_all_two_vlans",
        )
        with open(fixture_path) as f:
            ipv6_data = json.load(f)

        # This should collect both IPv6 addresses
        interfaces_obj.populate_structured_ipv6_interfaces(ipv6_data)

        # Verify that both IPv6 addresses are collected
        self.assertEqual(len(interfaces_obj.facts["all_ipv6_addresses"]), 2)
        self.assertIn("2001:db8:101::1/64", interfaces_obj.facts["all_ipv6_addresses"])
        self.assertIn("2001:db8:102::1/64", interfaces_obj.facts["all_ipv6_addresses"])

    def test_nxos_facts_ipv6_row_addr_as_list_no_attribute_error(self):
        """ROW_addr can be a list (multiple addresses on one interface). Must not raise AttributeError."""
        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        module = MagicMock()
        interfaces_obj = Interfaces(module)
        interfaces_obj.facts = {
            "interfaces": {
                "Vlan100": {"state": "up", "macaddress": "5254.0014.c104", "mtu": "9216"},
            },
            "all_ipv4_addresses": [],
            "all_ipv6_addresses": [],
        }

        # NXOS returns ROW_addr as list when interface has multiple IPv6 addresses
        ipv6_data = {
            "TABLE_intf": {
                "ROW_intf": {
                    "intf-name": "Vlan100",
                    "TABLE_addr": {
                        "ROW_addr": [
                            {"addr": "2001:db8::1/64"},
                            {"addr": "2001:db8::2/64"},
                        ],
                    },
                },
            },
        }
        interfaces_obj.populate_structured_ipv6_interfaces(ipv6_data)
        self.assertEqual(len(interfaces_obj.facts["all_ipv6_addresses"]), 2)
        self.assertIn("2001:db8::1/64", interfaces_obj.facts["all_ipv6_addresses"])
        self.assertIn("2001:db8::2/64", interfaces_obj.facts["all_ipv6_addresses"])

    def test_nxos_facts_ipv6_interface_missing_from_interfaces(self):
        """An L3 VNI is listed in show ipv6 interface but not in show interface."""
        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        module = MagicMock()
        interfaces_obj = Interfaces(module)
        interfaces_obj.facts = {
            "interfaces": {
                "Vlan100": {"state": "up", "macaddress": "5254.0014.c104", "mtu": "9216"},
            },
            "all_ipv4_addresses": [],
            "all_ipv6_addresses": [],
        }

        ipv6_data = {
            "TABLE_intf": {
                "ROW_intf": [
                    {"intf-name": "vni30000", "addr": "2001:db8:30::1/64"},
                    {"intf-name": "Vlan100", "addr": "2001:db8:100::1/64"},
                ],
            },
        }
        interfaces_obj.populate_structured_ipv6_interfaces(ipv6_data)
        self.assertNotIn("vni30000", interfaces_obj.facts["interfaces"])
        self.assertIn("ipv6", interfaces_obj.facts["interfaces"]["Vlan100"])
        self.assertEqual(interfaces_obj.facts["all_ipv6_addresses"], ["2001:db8:100::1/64"])

    def test_parse_interfaces_admin_preamble_before_interface(self):
        """Regression for 8-slot chassis show interface text with admin line first.

        Reporter devices (e.g. N9K-C9508) can emit chassis-level admin output
        before the first interface header. Lab devices may use the opposite order,
        so this test uses mock fixture text rather than live device capture.
        """
        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        interfaces_obj = Interfaces(MagicMock())
        data = load_fixture("nxos_facts", "show_interface_text_admin_preamble")
        parsed = interfaces_obj.parse_interfaces(data)

        self.assertIn("Ethernet1/1", parsed)
        self.assertTrue(parsed["Ethernet1/1"].startswith("Ethernet1/1 is up"))
        self.assertIn("admin state is up, admin port state is up", parsed["Ethernet1/1"])
        self.assertNotIn("some indented chassis line", parsed["Ethernet1/1"])

    def test_parse_interfaces_interface_before_admin(self):
        """Regression for lab device ordering: interface header before admin line."""
        from unittest.mock import MagicMock

        from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.legacy.base import (
            Interfaces,
        )

        interfaces_obj = Interfaces(MagicMock())
        data = load_fixture("nxos_facts", "show_interface_text_interface_first")
        parsed = interfaces_obj.parse_interfaces(data)

        self.assertIn("Ethernet1/1", parsed)
        self.assertIn("admin state is up", parsed["Ethernet1/1"])
        self.assertIn("Hardware is Ethernet", parsed["Ethernet1/1"])
