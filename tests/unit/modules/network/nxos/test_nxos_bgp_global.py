# (c) 2021 Red Hat Inc.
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

from textwrap import dedent
from unittest.mock import patch

from ansible_collections.cisco.nxos.plugins.modules import nxos_bgp_global

from .nxos_module import TestNxosModule, set_module_args


ignore_provider_arg = True


class TestNxosBgpGlobalModule(TestNxosModule):
    module = nxos_bgp_global

    def setUp(self):
        super(TestNxosBgpGlobalModule, self).setUp()

        self.mock_get_resource_connection = patch(
            "ansible_collections.ansible.netcommon.plugins.module_utils.network.common.rm_base.resource_module_base.get_resource_connection",
        )
        self.get_resource_connection = self.mock_get_resource_connection.start()

        self.mock_get_config = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.facts.bgp_global.bgp_global.Bgp_globalFacts.get_config",
        )
        self.get_config = self.mock_get_config.start()

        self.mock_cfg_get_config = patch(
            "ansible_collections.cisco.nxos.plugins.module_utils.network.nxos.config.bgp_global.bgp_global.Bgp_global._get_config",
        )
        self.cfg_get_config = self.mock_cfg_get_config.start()

    def tearDown(self):
        super(TestNxosBgpGlobalModule, self).tearDown()
        self.get_resource_connection.stop()
        self.get_config.stop()
        self.cfg_get_config.stop()

    def test_nxos_bgp_global_merged_basic(self):
        set_module_args(
            dict(config=dict(as_number="65563"), state="merged"),
            ignore_provider_arg,
        )
        result = self.execute_module(changed=True)
        self.assertEqual(result["commands"], ["router bgp 65563"])

    def test_nxos_bgp_global_merged(self):
        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.2",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=160),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            remote_as="65537",
                            password=dict(encryption=7, key="12090404011C03162E"),
                        ),
                        dict(
                            neighbor_address="2001:4000:4000:fff1::/64",
                            remote_as_route_map="rmap1",
                            description="TEST_NBR",
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=161),
                                    remote_as="65538",
                                    timers=dict(keepalive=5, holdtime=15),
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                                dict(
                                    neighbor_address="2001:4000:5000:fff1::/64",
                                    remote_as_route_map="rmap2",
                                    description="TEST_NBR_2",
                                ),
                            ],
                        ),
                        dict(
                            vrf="site-2",
                            local_as="300",
                            log_neighbor_changes=True,
                            neighbor_down=dict(fib_accelerate=True),
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65536",
            "log-neighbor-changes",
            "maxas-limit 20",
            "router-id 198.51.100.2",
            "neighbor 198.51.100.20",
            "remote-as 65537",
            "affinity-group 160",
            "description NBR-1",
            "low-memory exempt",
            "neighbor 198.51.100.21",
            "remote-as 65537",
            "password 7 12090404011C03162E",
            "neighbor 2001:4000:4000:fff1::/64 remote-as route-map rmap1",
            "description TEST_NBR",
            "vrf site-1",
            "local-as 200",
            "log-neighbor-changes",
            "neighbor 192.0.2.10",
            "affinity-group 161",
            "remote-as 65538",
            "description site-1-nbr-1",
            "password 3 13D4D3549493D2877B1DC116EE27A6BE",
            "timers 5 15",
            "neighbor 2001:4000:5000:fff1::/64 remote-as route-map rmap2",
            "description TEST_NBR_2",
            "vrf site-2",
            "local-as 300",
            "log-neighbor-changes",
            "neighbor-down fib-accelerate",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_bfd(self):
        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            bfd=dict(
                                set=True,
                                multihop=dict(
                                    interval=dict(
                                        tx_interval=300,
                                        min_rx_interval=258,
                                        multiplier=12,
                                    ),
                                ),
                            ),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            bfd=dict(
                                multihop=dict(
                                    set=True,
                                    interval=dict(
                                        tx_interval=301,
                                        min_rx_interval=260,
                                        multiplier=15,
                                    ),
                                ),
                            ),
                        ),
                        dict(
                            neighbor_address="198.51.100.22",
                            bfd=dict(singlehop=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.23",
                            bfd=dict(multihop=dict(set=True)),
                        ),
                        dict(
                            neighbor_address="198.51.100.24",
                            bfd=dict(set=True),
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65536",
            "neighbor 198.51.100.20",
            "bfd",
            "bfd multihop interval 300 min_rx 258 multiplier 12",
            "neighbor 198.51.100.21",
            "bfd multihop",
            "bfd multihop interval 301 min_rx 260 multiplier 15",
            "neighbor 198.51.100.22",
            "bfd singlehop",
            "neighbor 198.51.100.23",
            "bfd multihop",
            "neighbor 198.51.100.24",
            "bfd",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_bfd_1(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              neighbor 198.51.100.20
                bfd
                bfd multihop interval 300 min_rx 258 multiplier 12
              neighbor 198.51.100.21
                bfd multihop
                bfd multihop interval 301 min_rx 260 multiplier 15
              neighbor 198.51.100.22
                bfd singlehop
              neighbor 198.51.100.23
                bfd multihop
              neighbor 198.51.100.24
                bfd
              template peer tmplt_1
                bfd singlehop
                bfd multihop interval 300 min_rx 258 multiplier 12
                bmp-activate-server 12
                capability suppress 4-byte-as
                description test-neighbor-template
                disable-connected-check
                dont-capability-negotiate
                dscp cs1
                dynamic-capability
                ebgp-multihop 5
                graceful-shutdown activate route-map rmap1
                inherit peer-session peer_sess_1
                local-as 65535
                log-neighbor-changes disable
                low-memory exempt
                password 7 095C4F1A0A1218000F
                path-attribute discard 10 in
                path-attribute treat-as-withdraw range 10 15 in
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            bfd=dict(
                                set=True,
                                multihop=dict(
                                    interval=dict(
                                        tx_interval=300,
                                        min_rx_interval=258,
                                        multiplier=12,
                                    ),
                                ),
                            ),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            bfd=dict(
                                multihop=dict(
                                    set=True,
                                    interval=dict(
                                        tx_interval=301,
                                        min_rx_interval=260,
                                        multiplier=15,
                                    ),
                                ),
                            ),
                        ),
                        dict(
                            neighbor_address="198.51.100.22",
                            bfd=dict(singlehop=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.23",
                            bfd=dict(multihop=dict(set=True)),
                        ),
                        dict(
                            neighbor_address="198.51.100.24",
                            bfd=dict(set=True),
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_bfd_negation(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              neighbor 198.51.100.20
                bfd
                remote-as 65537
              neighbor 198.51.100.21
                bfd singlehop
                remote-as 65537
              neighbor 198.51.100.22
                bfd multihop
                remote-as 65537
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            bfd=dict(set=False),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            bfd=dict(singlehop=False),
                        ),
                        dict(
                            neighbor_address="198.51.100.22",
                            bfd=dict(multihop=dict(set=False)),
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65536",
            "neighbor 198.51.100.20",
            "no bfd",
            "neighbor 198.51.100.21",
            "no bfd singlehop",
            "neighbor 198.51.100.22",
            "no bfd multihop",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_merged_idempotent(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 160
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              neighbor 2001:4000:4000:fff1::/64 remote-as route-map rmap1
                description TEST_NBR
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 161
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.2",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=160),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            remote_as="65537",
                            password=dict(encryption=7, key="12090404011C03162E"),
                        ),
                        dict(
                            neighbor_address="2001:4000:4000:fff1::/64",
                            remote_as_route_map="rmap1",
                            description="TEST_NBR",
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=161),
                                    remote_as="65538",
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                            ],
                        ),
                        dict(
                            vrf="site-2",
                            local_as="300",
                            log_neighbor_changes=True,
                            neighbor_down=dict(fib_accelerate=True),
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )
        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_replaced(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                shutdown
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.212",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=161),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=190),
                                    remote_as="65538",
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65536",
            "router-id 198.51.100.212",
            "neighbor 198.51.100.20",
            "no shutdown",
            "no neighbor 198.51.100.21",
            "vrf site-1",
            "neighbor 192.0.2.10",
            "affinity-group 190",
            "no vrf site-2",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_overridden(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                shutdown
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.212",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=161),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=190),
                                    remote_as="65538",
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
                state="overridden",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65536",
            "router-id 198.51.100.212",
            "neighbor 198.51.100.20",
            "no shutdown",
            "no neighbor 198.51.100.21",
            "vrf site-1",
            "neighbor 192.0.2.10",
            "affinity-group 190",
            "no vrf site-2",
        ]
        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_replaced_idempotent(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.212
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 190
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.212",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=161),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=190),
                                    remote_as="65538",
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )
        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_replaced_failed_1(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                address-family ipv4 unicast
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.212",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=161),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                            neighbors=[
                                dict(
                                    neighbor_address="192.0.2.10",
                                    neighbor_affinity_group=dict(group_id=190),
                                    remote_as="65538",
                                    description="site-1-nbr-1",
                                    password=dict(
                                        encryption=3,
                                        key="13D4D3549493D2877B1DC116EE27A6BE",
                                    ),
                                ),
                            ],
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )
        result = self.execute_module(failed=True)

    def test_nxos_bgp_global_replaced_failed_2(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                address-family ipv4 unicast
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.2",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=160),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            remote_as="65537",
                            password=dict(encryption=7, key="12090404011C03162E"),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-2",
                            local_as="300",
                            log_neighbor_changes=True,
                            neighbor_down=dict(fib_accelerate=True),
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )
        result = self.execute_module(failed=True)

    def test_nxos_bgp_global_replaced_failed_3(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  address-family ipv4 unicast
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65536",
                    router_id="198.51.100.2",
                    log_neighbor_changes=True,
                    maxas_limit=20,
                    neighbors=[
                        dict(
                            neighbor_address="198.51.100.20",
                            neighbor_affinity_group=dict(group_id=160),
                            remote_as="65537",
                            description="NBR-1",
                            low_memory=dict(exempt=True),
                        ),
                        dict(
                            neighbor_address="198.51.100.21",
                            remote_as="65537",
                            password=dict(encryption=7, key="12090404011C03162E"),
                        ),
                    ],
                    vrfs=[
                        dict(
                            vrf="site-1",
                            local_as="200",
                            log_neighbor_changes=True,
                        ),
                        dict(
                            vrf="site-2",
                            local_as="300",
                            log_neighbor_changes=True,
                            neighbor_down=dict(fib_accelerate=True),
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )
        result = self.execute_module(failed=True)

    def test_nxos_bgp_global_deleted(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(dict(state="deleted"), ignore_provider_arg)
        commands = [
            "router bgp 65536",
            "no log-neighbor-changes",
            "no maxas-limit 20",
            "no router-id 198.51.100.2",
            "no neighbor 198.51.100.20",
            "no neighbor 198.51.100.21",
            "no vrf site-1",
            "no vrf site-2",
        ]

        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_deleted_idempotent_1(self):
        run_cfg = dedent(
            """\
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(dict(state="deleted"), ignore_provider_arg)

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_deleted_idempotent_2(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(config=dict(as_number="65539"), state="deleted"),
            ignore_provider_arg,
        )

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_deleted_failed(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                address-family ipv4 unicast
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(dict(state="deleted"), ignore_provider_arg)
        result = self.execute_module(failed=True)

    def test_nxos_bgp_global_purged(self):
        run_cfg = dedent(
            """\
            router bgp 65536
              log-neighbor-changes
              maxas-limit 20
              router-id 198.51.100.2
              neighbor 198.51.100.20
                remote-as 65537
                affinity-group 161
                description NBR-1
                low-memory exempt
              neighbor 198.51.100.21
                remote-as 65537
                password 7 12090404011C03162E
              vrf site-1
                local-as 200
                log-neighbor-changes
                neighbor 192.0.2.10
                  affinity-group 170
                  remote-as 65538
                  description site-1-nbr-1
                  password 3 13D4D3549493D2877B1DC116EE27A6BE
              vrf site-2
                local-as 300
                log-neighbor-changes
                neighbor-down fib-accelerate
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(dict(state="purged"), ignore_provider_arg)
        commands = ["no router bgp 65536"]

        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_purged_idempotent(self):
        run_cfg = dedent(
            """\
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(dict(state="purged"), ignore_provider_arg)

        result = self.execute_module(changed=False)
        self.assertEqual(result["commands"], [])

    def test_nxos_bgp_global_purged_1(self):
        run_cfg = dedent(
            """\
            router bgp 65001
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65001",
                    neighbors=[
                        dict(
                            neighbor_address="10.239.0.13",
                            peer_type="fabric-external",
                            remote_as="65002",
                        ),
                    ],
                ),
                state="merged",
            ),
            ignore_provider_arg,
        )
        commands = [
            "router bgp 65001",
            "neighbor 10.239.0.13",
            "remote-as 65002",
            "peer-type fabric-external",
        ]

        result = self.execute_module(changed=True)
        self.assertEqual(set(result["commands"]), set(commands))

    def test_nxos_bgp_global_neighbor_3K(self):
        run_cfg = dedent(
            """\
            router bgp 65535
              neighbor 192.168.20.2 remote-as 56789
                local-as 65022 no-prepend replace-as dual-as
                address-family ipv4 unicast
                  soft-reconfiguration inbound always
              template peer tmplt_1
                local-as 651002
                address-family ipv4 unicast
                  network 10.0.6.1/26
              vrf bgp_vrf
                local-as 651002
                address-family ipv4 unicast
                  network 10.0.6.1/24
                neighbor 10.239.0.13
                  remote-as 65000
                  local-as 65024 no-prepend replace-as
                  address-family ipv4 unicast
            """,
        )
        self.get_config.return_value = ""
        self.cfg_get_config.return_value = ""

        set_module_args(
            dict(
                running_config=run_cfg,
                state="parsed",
            ),
            ignore_provider_arg,
        )

        parsed = {
            "as_number": "65535",
            "vrfs": [
                {
                    "vrf": "bgp_vrf",
                    "local_as": "651002",
                    "neighbors": [
                        {
                            "neighbor_address": "10.239.0.13",
                            "remote_as": "65000",
                            "local_as_config": {
                                "as_number": "65024",
                                "no_prepend": True,
                                "replace_as": True,
                            },
                        },
                    ],
                },
            ],
            "neighbors": [{"neighbor_address": "192.168.20.2", "remote_as": "56789"}],
        }

        result = self.execute_module(changed=False)
        self.assertEqual(result["parsed"], parsed)

    def test_nxos_bgp_global_rendered(self):
        set_module_args(
            dict(
                config={
                    "as_number": "123",
                    "neighbors": [
                        {
                            "local_as_config": {
                                "as_number": "65022",
                                "dual_as": True,
                                "no_prepend": True,
                                "replace_as": True,
                            },
                            "neighbor_address": "10.0.0.1",
                        },
                        {
                            "local_as_config": {
                                "as_number": "65022",
                                "dual_as": True,
                                "no_prepend": True,
                                "replace_as": True,
                            },
                            "local_as": "65001",
                            "neighbor_address": "10.0.0.2",
                        },
                        {
                            "local_as_config": {
                                "dual_as": True,
                                "no_prepend": True,
                                "replace_as": True,
                            },
                            "local_as": "65002",
                            "neighbor_address": "10.0.0.3",
                        },
                    ],
                    "router_id": "1.1.1.1",
                    "vrfs": [
                        {
                            "local_as": "651002",
                            "neighbors": [
                                {
                                    "local_as_config": {
                                        "as_number": "65024",
                                        "no_prepend": True,
                                        "replace_as": True,
                                    },
                                    "neighbor_address": "10.0.0.1",
                                    "remote_as": "65000",
                                },
                            ],
                            "vrf": "bgp_vrf",
                        },
                    ],
                },
                state="rendered",
            ),
        )
        rendered = [
            "router bgp 123",
            "router-id 1.1.1.1",
            "neighbor 10.0.0.1",
            "local-as 65022 no-prepend replace-as dual-as",
            "neighbor 10.0.0.2",
            "local-as 65022 no-prepend replace-as dual-as",
            "neighbor 10.0.0.3",
            "local-as 65002 no-prepend replace-as dual-as",
            "vrf bgp_vrf",
            "local-as 651002",
            "neighbor 10.0.0.1",
            "remote-as 65000",
            "local-as 65024 no-prepend replace-as",
        ]
        result = self.execute_module(changed=False)
        self.assertEqual(sorted(result["rendered"]), sorted(rendered))


    def test_nxos_bgp_global_parsed_ignores_bmp_server_block(self):
        run_cfg = dedent(
            """\
            router bgp 65000
              bmp-server 1
                description bmp-server
                address 192.0.2.10 port 5000
                initial-refresh delay 100
                initial-delay 120
                stats-reporting-period 50
                vrf management
                shutdown
              bmp-server 2
                vrf monitoring
              router-id 192.0.2.1
              neighbor 192.0.2.2
                remote-as 65001
                bmp-activate-server 1
              vrf prod
                router-id 198.51.100.1
            """,
        )
        self.get_config.return_value = ""
        self.cfg_get_config.return_value = ""

        set_module_args(
            dict(
                running_config=run_cfg,
                state="parsed",
            ),
            ignore_provider_arg,
        )

        parsed = {
            "as_number": "65000",
            "router_id": "192.0.2.1",
            "neighbors": [
                {
                    "neighbor_address": "192.0.2.2",
                    "remote_as": "65001",
                    "bmp_activate_server": 1,
                },
            ],
            "vrfs": [
                {
                    "vrf": "prod",
                    "router_id": "198.51.100.1",
                },
            ],
        }

        result = self.execute_module(changed=False)
        self.assertEqual(result["parsed"], parsed)

    def test_nxos_bgp_global_replaced_with_bmp_server_vrf(self):
        run_cfg = dedent(
            """\
            router bgp 65000
              bmp-server 1
                description bmp-server
                address 192.0.2.10 port 5000
                initial-refresh delay 100
                initial-delay 120
                stats-reporting-period 50
                vrf management
              address-family ipv4 unicast
              neighbor 192.0.2.2
                remote-as 65001
                address-family ipv4 unicast
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(
                    as_number="65000",
                    enforce_first_as=True,
                    neighbors=[
                        dict(
                            neighbor_address="192.0.2.2",
                            remote_as="65001",
                        ),
                    ],
                ),
                state="replaced",
            ),
            ignore_provider_arg,
        )

        result = self.execute_module(changed=True)
        self.assertEqual(
            result["commands"],
            [
                "router bgp 65000",
                "enforce-first-as",
            ],
        )

    def test_nxos_bgp_global_deleted_preserves_global_neighbor_af_after_bmp_server(self):
        run_cfg = dedent(
            """\
            router bgp 65000
              bmp-server 1
                vrf management
              neighbor 192.0.2.2
                remote-as 65001
                address-family ipv4 unicast
            """,
        )
        self.get_config.return_value = run_cfg
        self.cfg_get_config.return_value = run_cfg

        set_module_args(
            dict(
                config=dict(as_number="65000"),
                state="deleted",
            ),
            ignore_provider_arg,
        )

        result = self.execute_module(failed=True)
        self.assertIn(
            "Neighbor 192.0.2.2 has address-family configurations.",
            result["msg"],
        )
