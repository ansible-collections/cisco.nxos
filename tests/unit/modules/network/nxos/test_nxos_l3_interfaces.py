# (c) 2024, Ansible by Red Hat, inc
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function


__metaclass__ = type
from textwrap import dedent
from unittest.mock import patch

from ansible_collections.cisco.nxos.plugins.modules import nxos_l3_interfaces

from .nxos_module import TestNxosModule, set_module_args


class TestNxosL3InterfaceModule(TestNxosModule):
    """Test the nxos_l3_interfaces module."""

    module = nxos_l3_interfaces

    def setUp(self):
        """Set up for nxos_l3_interfaces module tests."""
        super(TestNxosL3InterfaceModule, self).setUp()

        self.mock_get_resource_connection_facts = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base."
            "get_resource_connection",
        )
        self.get_resource_connection_facts = self.mock_get_resource_connection_facts.start()

        self.mock_execute_show_command = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.l3_interfaces.l3_interfaces."
            "L3_interfacesFacts.get_l3_interfaces_data",
        )
        self.execute_show_command = self.mock_execute_show_command.start()

    def tearDown(self):
        super(TestNxosL3InterfaceModule, self).tearDown()
        self.mock_get_resource_connection_facts.stop()
        self.mock_execute_show_command.stop()

    def test_nxos_l3_interface_merged(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              bandwidth inherit 1000
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        mac_address="00:11:22:33:44:55",
                        dot1q=100,
                        evpn_multisite_tracking="fabric-tracking",
                        redirects=False,
                        unreachables=True,
                        proxy_arp=True,
                        port_unreachable=True,
                        ipv6_redirects=True,
                        ipv6_unreachables=True,
                        dhcp=dict(
                            ipv4=dict(
                                option82=dict(
                                    suboption=dict(
                                        circuit_id="abc",
                                    ),
                                ),
                                smart_relay=True,
                                relay=dict(
                                    information=dict(trusted=True),
                                    subnet_selection=dict(subnet_ip="10.0.0.7"),
                                    source_interface=dict(
                                        interface_type="port-channel",
                                        interface_id="455",
                                    ),
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                smart_relay=True,
                                relay=dict(
                                    source_interface=dict(
                                        interface_type="port-channel",
                                        interface_id="455",
                                    ),
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            vrf_name="xyz",
                                            interface_type="vlan",
                                            interface_id="51",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        ipv6_verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(address="dhcp"),
                            dict(
                                address="10.0.0.2",
                                ip_network_mask="10.0.0.1",
                                route_preference=70,
                                tag=97,
                                secondary=False,
                            ),
                            dict(
                                ip_network_mask="10.0.0.3/9",
                                secondary=True,
                            ),
                        ],
                        ipv6=[
                            dict(address="dhcp"),
                            dict(address="use-link-local-only"),
                            dict(address="autoconfig"),
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                            dict(
                                address="2001:db8::/64",
                                eui64=True,
                            ),
                        ],
                    ),
                ],
                state="merged",
            ),
        )

        commands = [
            "interface Ethernet1/1",
            "mac-address 00:11:22:33:44:55",
            "encapsulation dot1q 100",
            "evpn multisite fabric-tracking",
            "no ip redirects",
            "ip unreachables",
            "ip proxy-arp",
            "ip port-unreachable",
            "ip verify unicast source reachable-via any allow-default",
            "ip dhcp smart-relay",
            "ip dhcp option82 suboption circuit-id abc",
            "ip dhcp relay information trusted",
            "ip dhcp relay subnet-selection 10.0.0.7",
            "ip dhcp relay source-interface port-channel455",
            "ipv6 unreachables",
            "ipv6 dhcp smart-relay",
            "ipv6 dhcp relay source-interface port-channel455",
            "ip address dhcp",
            "ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97",
            "ip address 10.0.0.3/9 secondary",
            "ipv6 address dhcp",
            "ipv6 address use-link-local-only",
            "ipv6 address autoconfig",
            "ipv6 address 2001:db8::1/32 route-preference 70 tag 97",
            "ipv6 address 2001:db8::/64 eui64",
            "ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf xyz",
            "ipv6 verify unicast source reachable-via any allow-default",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(sorted(result["commands"]), sorted(commands))

    def test_nxos_l3_interface_merged_idemp(self):
        self.execute_show_command.return_value = dedent(
            """
            interface Ethernet1/1
             mac-address 00:11:22:33:44:55
             ip address dhcp
             ip verify unicast source reachable-via any allow-default
             ip dhcp relay address 11.0.0.1 use-vrf xyz
             ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc
             ipv6 address 2001:db8::1/32 route-preference 70 tag 97
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="vlan",
                                            interface_id="51",
                                            vrf_name="abc",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(address="dhcp"),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                        ],
                    ),
                ],
                state="merged",
            ),
        )
        self.execute_module(changed=False, commands=[])

    def test_nxos_l3_interface_deleted(self):
        self.execute_show_command.return_value = dedent(
            """
            interface Ethernet1/1
              mac-address 00:11:22:33:44:55
              ip address dhcp
              ip verify unicast source reachable-via any allow-default
              ip dhcp relay address 11.0.0.1 use-vrf xyz
              ipv6 address 2001:db8::1/32 route-preference 70 tag 97
              ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc
              no ip redirects
            """,
        )

        set_module_args(dict(state="deleted"))

        commands = [
            "interface Ethernet1/1",
            "ip redirects",
            "no mac-address 00:11:22:33:44:55",
            "no ip address dhcp",
            "no ip verify unicast source reachable-via any allow-default",
            "no ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "no ipv6 address 2001:db8::1/32 route-preference 70 tag 97",
            "no ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(sorted(result["commands"]), sorted(commands))

    def test_nxos_l3_interface_overridden(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              mac-address 00:11:22:33:44:54
              ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97
            interface Ethernet1/2
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/2",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="vlan",
                                            interface_id="51",
                                            vrf_name="abc",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(ip_network_mask="10.0.0.1", secondary=True),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                        ],
                    ),
                ],
                state="overridden",
            ),
        )
        commands = [
            "interface Ethernet1/1",
            "no mac-address 00:11:22:33:44:54",
            "no ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97",
            "interface Ethernet1/2",
            "mac-address 00:11:22:33:44:55",
            "ip address 10.0.0.1 secondary",
            "ip verify unicast source reachable-via any allow-default",
            "ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "ipv6 address 2001:db8::1/32 route-preference 70 tag 97",
            "ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc",
            "no ip redirects",
            "no ipv6 redirects",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(sorted(result["commands"]), sorted(commands))

    def test_nxos_l3_interface_replaced(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              mac-address 00:11:22:33:44:50
              ip address 11.0.0.2 11.0.0.1 route-preference 45 tag 81
            interface Ethernet1/2
              mac-address 00:11:22:33:44:54
              ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/2",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="vlan",
                                            interface_id="51",
                                            vrf_name="abc",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(ip_network_mask="10.0.0.1", secondary=True),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                        ],
                    ),
                ],
                state="replaced",
            ),
        )
        commands = [
            "interface Ethernet1/2",
            "no ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97",
            "mac-address 00:11:22:33:44:55",
            "ip address 10.0.0.1 secondary",
            "ip verify unicast source reachable-via any allow-default",
            "ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "ipv6 address 2001:db8::1/32 route-preference 70 tag 97",
            "ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc",
            "no ip redirects",
            "no ipv6 redirects",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(sorted(result["commands"]), sorted(commands))

    def test_nxos_l3_interface_replaced_idem(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              mac-address 00:11:22:33:44:55
              ip address dhcp
              ip verify unicast source reachable-via any allow-default
              ip dhcp relay address 11.0.0.1 use-vrf xyz
              ipv6 address 2001:db8::1/32 route-preference 70 tag 97
              ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc
              no ip redirects
              no ipv6 redirects
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="vlan",
                                            interface_id="51",
                                            vrf_name="abc",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(address="dhcp"),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                        ],
                    ),
                ],
                state="replaced",
            ),
        )
        self.execute_module(changed=False, commands=[])

    def test_nxos_l3_interface_rendered(self):
        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="vlan",
                                            interface_id="51",
                                            vrf_name="abc",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(address="dhcp"),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=70,
                                tag=97,
                            ),
                        ],
                    ),
                ],
                state="rendered",
            ),
        )
        commands = [
            "interface Ethernet1/1",
            "mac-address 00:11:22:33:44:55",
            "ip address dhcp",
            "ip verify unicast source reachable-via any allow-default",
            "ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "ipv6 address 2001:db8::1/32 route-preference 70 tag 97",
            "ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc",
        ]
        result = self.execute_module(changed=False)
        self.assertEqual(sorted(result["rendered"]), sorted(commands))

    def test_nxos_l3_interface_gathered(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              mac-address 00:11:22:33:44:55
              ip address dhcp
              ip verify unicast source reachable-via any allow-default
              ip dhcp relay address 11.0.0.1 use-vrf xyz
              ipv6 address 2001:db8::1/32 route-preference 70 tag 97
              ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc
            """,
        )
        set_module_args(
            dict(
                state="gathered",
            ),
        )
        result = self.execute_module(changed=False)
        gathered = [
            {
                "name": "Ethernet1/1",
                "mac_address": "00:11:22:33:44:55",
                "verify": {
                    "unicast": {
                        "source": {
                            "reachable_via": {
                                "mode": "any",
                                "allow_default": True,
                            },
                        },
                    },
                },
                "dhcp": {
                    "ipv4": {
                        "relay": {
                            "address": [
                                {
                                    "relay_ip": "11.0.0.1",
                                    "vrf_name": "xyz",
                                },
                            ],
                        },
                    },
                    "ipv6": {
                        "relay": {
                            "address": [
                                {
                                    "relay_ip": "2001:0db8::1:abcd",
                                    "vrf_name": "abc",
                                    "interface_type": "vlan",
                                    "interface_id": "51",
                                },
                            ],
                        },
                    },
                },
                "ipv4": [
                    {"address": "dhcp"},
                ],
                "ipv6": [
                    {
                        "address": "2001:db8::1/32",
                        "route_preference": 70,
                        "tag": 97,
                    },
                ],
            },
        ]
        self.assertEqual(result["gathered"], gathered)

    def test_nxos_l3_interface_overridden_same_value(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/1
              mac-address 00:11:22:33:44:54
              ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97
              ipv6 dhcp relay address 2001:0db8::1:abcd interface vlan 51 use-vrf abc
              ipv6 address 2001:db8::1/32 route-preference 24 tag 43
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        mac_address="00:11:22:33:44:55",
                        verify=dict(
                            unicast=dict(
                                source=dict(
                                    reachable_via=dict(
                                        mode="any",
                                        allow_default=True,
                                    ),
                                ),
                            ),
                        ),
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="11.0.0.1",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                            ipv6=dict(
                                relay=dict(
                                    address=[
                                        dict(
                                            relay_ip="2001:0db8::1:abcd",
                                            interface_type="ethernet",
                                            interface_id="21",
                                            vrf_name="xyz",
                                        ),
                                    ],
                                ),
                            ),
                        ),
                        ipv4=[
                            dict(ip_network_mask="10.0.0.1", secondary=True),
                        ],
                        ipv6=[
                            dict(
                                address="2001:db8::1/32",
                                route_preference=65,
                                tag=200,
                            ),
                        ],
                    ),
                ],
                state="overridden",
            ),
        )
        commands = [
            "interface Ethernet1/1",
            "no ip address 10.0.0.2 10.0.0.1 route-preference 70 tag 97",
            "no ip redirects",
            "no ipv6 redirects",
            "mac-address 00:11:22:33:44:55",
            "ip address 10.0.0.1 secondary",
            "ip verify unicast source reachable-via any allow-default",
            "ip dhcp relay address 11.0.0.1 use-vrf xyz",
            "ipv6 address 2001:db8::1/32 route-preference 65 tag 200",
            "ipv6 dhcp relay address 2001:0db8::1:abcd interface ethernet 21 use-vrf xyz",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(sorted(result["commands"]), sorted(commands))

    def test_nxos_l3_interface_dhcp_relay_source_interface_loopback(self):
        """DHCP relay source-interface must not insert a space (ACA-6753)."""
        self.execute_show_command.return_value = dedent(
            """
            interface Ethernet1/1
             ip dhcp relay source-interface loopback100
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/1",
                        dhcp=dict(
                            ipv4=dict(
                                relay=dict(
                                    source_interface=dict(
                                        interface_type="loopback",
                                        interface_id="100",
                                    ),
                                ),
                            ),
                        ),
                    ),
                ],
                state="merged",
            ),
        )

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_replaced_loopback_redirects_idem(self):
        """A loopback never shows the redirects lines, so replaced must not send them on every run."""
        self.execute_show_command.return_value = dedent(
            """\
            interface loopback1
              ip address 1.1.1.12/32
              ip address 1.1.1.10/32 secondary
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="loopback1",
                        ipv4=[
                            dict(address="1.1.1.12/32"),
                            dict(address="1.1.1.10/32", secondary=True),
                        ],
                    ),
                ],
                state="replaced",
            ),
        )

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_overridden_loopback_redirects_false_idem(self):
        """redirects false on a loopback is not stored by the device, so it must not be sent on every run."""
        self.execute_show_command.return_value = dedent(
            """\
            interface loopback1
              ip address 1.1.1.12/32
            """,
        )

        set_module_args(
            dict(
                config=[
                    dict(
                        name="loopback1",
                        ipv4=[dict(address="1.1.1.12/32")],
                        redirects=False,
                        ipv6_redirects=False,
                    ),
                ],
                state="overridden",
            ),
        )

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_replaced_routed_redirects_unchanged(self):
        """Routed ports show the redirects lines, so replaced still disables them when they are unset."""
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              no switchport
            """,
        )

        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41")],
                state="replaced",
            ),
        )

        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            ["interface Ethernet1/41", "no ip redirects", "no ipv6 redirects"],
        )

    def test_nxos_l3_interface_name_case_loopback_idempotent(self):
        """A name in another case than the device reports is the same interface."""
        self.execute_show_command.return_value = dedent(
            """
            interface loopback1
             ip address 192.0.2.1/32
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Loopback1", ipv4=[dict(address="192.0.2.1/32")])],
                state="merged",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_name_short_forms_idempotent(self):
        """Lower case and the short name forms are normalized like in the other interface modules."""
        for name in ("ethernet1/41", "Eth1/41", "eth1/41"):
            self.execute_show_command.return_value = dedent(
                """
                interface Ethernet1/41
                 ip address 192.0.2.41/30
                """,
            )
            set_module_args(
                dict(
                    config=[dict(name=name, ipv4=[dict(address="192.0.2.41/30")])],
                    state="merged",
                ),
            )
            result = self.execute_module(changed=False)
            self.assertEqual(result["commands"], [], name)

    def test_nxos_l3_interface_name_case_merged_adds_address(self):
        """The commands use the name of the device and only add what is missing."""
        self.execute_show_command.return_value = dedent(
            """
            interface loopback1
             ip address 192.0.2.1/32
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Loopback1", ipv4=[dict(address="192.0.2.2/32")])],
                state="merged",
            ),
        )
        result = self.execute_module(changed=True)
        self.assertEqual(result["commands"], ["interface loopback1", "ip address 192.0.2.2/32"])

    def test_nxos_l3_interface_loopback_name_forms_redirects_idempotent(self):
        """A loopback in any name form is the loopback of the device, so it never gets the redirects commands."""
        for name in ("Loopback1", "Lo1", "lo1"):
            for state in ("replaced", "overridden"):
                self.execute_show_command.return_value = dedent(
                    """
                    interface loopback1
                     ip address 192.0.2.1/32
                    """,
                )
                set_module_args(
                    dict(
                        config=[dict(name=name, ipv4=[dict(address="192.0.2.1/32")])],
                        state=state,
                    ),
                )
                result = self.execute_module(changed=False)
                self.assertEqual(result["commands"], [], (name, state))

    def test_nxos_l3_interface_unnumbered_merged(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              medium p2p
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="Loopback0")],
                state="merged",
            ),
        )
        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            ["interface Ethernet1/41", "ip unnumbered loopback0"],
        )

    def test_nxos_l3_interface_unnumbered_merged_idempotent(self):
        """The device shows the interface in lower case, the input case does not matter."""
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              medium p2p
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="Loopback0")],
                state="merged",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_unnumbered_merged_change(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="loopback1")],
                state="merged",
            ),
        )
        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            ["interface Ethernet1/41", "ip unnumbered loopback1"],
        )

    def test_nxos_l3_interface_unnumbered_replaced_address_to_unnumbered(self):
        """The address is removed before 'ip unnumbered' is set."""
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip address 192.0.2.41/30
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="loopback0", redirects=True)],
                state="replaced",
            ),
        )
        result = self.execute_module(changed=True)
        commands = result["commands"]
        self.assertEqual(commands[0], "interface Ethernet1/41")
        self.assertIn("no ip address 192.0.2.41/30", commands)
        self.assertEqual(commands[-1], "ip unnumbered loopback0")
        self.assertLess(
            commands.index("no ip address 192.0.2.41/30"),
            commands.index("ip unnumbered loopback0"),
        )

    def test_nxos_l3_interface_unnumbered_replaced_unnumbered_to_address(self):
        """'ip unnumbered' is removed before the address is set."""
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/41",
                        ipv4=[dict(address="192.0.2.41/30")],
                        redirects=True,
                    ),
                ],
                state="replaced",
            ),
        )
        result = self.execute_module(changed=True)
        commands = result["commands"]
        self.assertLess(
            commands.index("no ip unnumbered loopback0"),
            commands.index("ip address 192.0.2.41/30"),
        )

    def test_nxos_l3_interface_unnumbered_replaced_removed(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", redirects=True, ipv6_redirects=True)],
                state="replaced",
            ),
        )
        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            ["interface Ethernet1/41", "no ip unnumbered loopback0"],
        )

    def test_nxos_l3_interface_unnumbered_replaced_idempotent(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[
                    dict(
                        name="Ethernet1/41",
                        unnumbered="loopback0",
                        redirects=True,
                        ipv6_redirects=True,
                    ),
                ],
                state="replaced",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_l3_interface_unnumbered_deleted(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              ip unnumbered loopback0
            """,
        )
        set_module_args(dict(config=[dict(name="Ethernet1/41")], state="deleted"))
        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            ["interface Ethernet1/41", "no ip unnumbered loopback0"],
        )

    def test_nxos_l3_interface_unnumbered_overridden_other_interface(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/42
              ip unnumbered loopback0
            """,
        )
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="loopback0")],
                state="overridden",
            ),
        )
        result = self.execute_module(changed=True)
        self.assertIn("no ip unnumbered loopback0", result["commands"])
        self.assertIn("ip unnumbered loopback0", result["commands"])

    def test_nxos_l3_interface_unnumbered_rendered(self):
        set_module_args(
            dict(
                config=[dict(name="Ethernet1/41", unnumbered="loopback0")],
                state="rendered",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["rendered"],
            ["interface Ethernet1/41", "ip unnumbered loopback0"],
        )

    def test_nxos_l3_interface_unnumbered_parsed(self):
        set_module_args(
            dict(
                running_config=dedent(
                    """\
                    interface Ethernet1/41
                      medium p2p
                      ip unnumbered loopback0
                    """,
                ),
                state="parsed",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["parsed"],
            [dict(name="Ethernet1/41", unnumbered="loopback0")],
        )

    def test_nxos_l3_interface_unnumbered_gathered(self):
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              medium p2p
              ip unnumbered loopback0
            """,
        )
        set_module_args(dict(state="gathered"))
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["gathered"],
            [dict(name="Ethernet1/41", unnumbered="loopback0")],
        )

    def test_nxos_l3_interface_unnumbered_with_ipv4_is_rejected(self):
        """'unnumbered' and 'ipv4' in the same entry fail for every state that sends commands."""
        for state in ("merged", "replaced", "overridden", "rendered"):
            with self.subTest(state=state):
                self.execute_show_command.return_value = dedent(
                    """\
                    interface Ethernet1/41
                      medium p2p
                      ip address 192.0.2.41/30
                    """,
                )
                set_module_args(
                    dict(
                        config=[
                            dict(
                                name="Ethernet1/41",
                                unnumbered="loopback0",
                                ipv4=[dict(address="192.0.2.41/30")],
                            ),
                        ],
                        state=state,
                    ),
                )
                result = self.execute_module(failed=True)
                self.assertIn("mutually exclusive", result["msg"])
                self.assertIn("unnumbered", result["msg"])
                self.assertIn("ipv4", result["msg"])
                self.assertNotIn("commands", result)

    def test_nxos_l3_interface_unnumbered_and_ipv4_on_different_interfaces(self):
        """The combination is only rejected for the same interface."""
        self.execute_show_command.return_value = dedent(
            """\
            interface Ethernet1/41
              medium p2p
            interface Ethernet1/42
            """,
        )
        set_module_args(
            dict(
                config=[
                    dict(name="Ethernet1/41", unnumbered="loopback0"),
                    dict(name="Ethernet1/42", ipv4=[dict(address="192.0.2.42/30")]),
                ],
                state="merged",
            ),
        )
        self.execute_module(
            changed=True,
            commands=[
                "interface Ethernet1/41",
                "ip unnumbered loopback0",
                "interface Ethernet1/42",
                "ip address 192.0.2.42/30",
            ],
        )

    def test_nxos_l3_interface_unnumbered_parsed_trailing_whitespace(self):
        set_module_args(
            dict(
                running_config="interface Ethernet1/41\r\n  ip unnumbered loopback0  \r\n",
                state="parsed",
            ),
        )
        result = self.execute_module(changed=False)
        self.assertEqual(
            result["parsed"],
            [dict(name="Ethernet1/41", unnumbered="loopback0")],
        )

    def test_nxos_l3_interface_unnumbered_rejects_line_breaks(self):
        self.execute_show_command.return_value = ""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for bad_value in ("loopback0\nno ip routing", "loopback0\r\nshutdown", "loopback0\n"):
                with self.subTest(state=state, bad_value=bad_value):
                    set_module_args(
                        dict(
                            config=[dict(name="Ethernet1/41", unnumbered=bad_value)],
                            state=state,
                        ),
                    )
                    result = self.execute_module(failed=True)
                    self.assertIn("config[0].unnumbered", result["msg"])
                    self.assertIn("line breaks", result["msg"])

    def test_nxos_l3_interface_name_rejects_line_breaks(self):
        self.execute_show_command.return_value = ""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            for bad_name in ("Ethernet1/41\nshutdown", "Ethernet1/41\r\n", "Ethernet1/41\n"):
                with self.subTest(state=state, bad_name=bad_name):
                    set_module_args(
                        dict(
                            config=[dict(name=bad_name, unnumbered="loopback0")],
                            state=state,
                        ),
                    )
                    result = self.execute_module(failed=True)
                    self.assertIn("config[0].name", result["msg"])
                    self.assertIn("line breaks", result["msg"])

    def test_nxos_l3_interface_rejects_duplicate_interface_names(self):
        self.execute_show_command.return_value = ""
        for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
            with self.subTest(state=state):
                set_module_args(
                    dict(
                        config=[
                            dict(name="Ethernet1/41", unnumbered="loopback0"),
                            dict(name="eth1/41", unnumbered="loopback1"),
                        ],
                        state=state,
                    ),
                )
                result = self.execute_module(failed=True)
                self.assertIn("Duplicate interface", result["msg"])
                self.assertIn("Ethernet1/41", result["msg"])

    def test_nxos_l3_interface_rejects_empty_name(self):
        self.execute_show_command.return_value = ""
        for bad_name in ("", "   "):
            for state in ("merged", "replaced", "overridden", "deleted", "rendered"):
                with self.subTest(bad_name=bad_name, state=state):
                    set_module_args(
                        dict(
                            config=[dict(name=bad_name, unnumbered="loopback0")],
                            state=state,
                        ),
                    )
                    result = self.execute_module(failed=True)
                    self.assertIn("config[0].name must not be empty", result["msg"])
