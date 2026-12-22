# (c) 2026 Red Hat Inc.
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
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ansible. If not, see <https://www.gnu.org/licenses/>.

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, call, patch

from ansible_collections.cisco.nxos.plugins.module_utils.network.nxos import nxos


class TestNxosConnectionCache(TestCase):
    def setUp(self):
        nxos._DEVICE_CONNECTIONS.clear()

    def tearDown(self):
        nxos._DEVICE_CONNECTIONS.clear()

    @patch.object(nxos, "Cli")
    @patch.object(nxos, "Connection")
    def test_get_connection_caches_connections_by_socket_path(
        self,
        connection_mock,
        cli_mock,
    ):
        module_a = SimpleNamespace(_socket_path="/tmp/socket-a")
        module_b = SimpleNamespace(_socket_path="/tmp/socket-b")
        proxy_a = MagicMock()
        proxy_b = MagicMock()
        proxy_a.get_capabilities.return_value = '{"network_api": "cliconf"}'
        proxy_b.get_capabilities.return_value = '{"network_api": "cliconf"}'
        connection_mock.side_effect = [proxy_a, proxy_b]
        connection_a = MagicMock()
        connection_b = MagicMock()
        cli_mock.side_effect = [connection_a, connection_b]

        result_a = nxos.get_connection(module_a)
        result_b = nxos.get_connection(module_b)

        self.assertIs(result_a, connection_a)
        self.assertIs(result_b, connection_b)
        self.assertEqual(
            nxos._DEVICE_CONNECTIONS,
            {
                "/tmp/socket-a": connection_a,
                "/tmp/socket-b": connection_b,
            },
        )
        self.assertEqual(
            connection_mock.call_args_list,
            [call("/tmp/socket-a"), call("/tmp/socket-b")],
        )
        self.assertEqual(cli_mock.call_args_list, [call(module_a), call(module_b)])

    @patch.object(nxos, "Cli")
    @patch.object(nxos, "Connection")
    def test_get_connection_reuses_connection_for_same_socket(
        self,
        connection_mock,
        cli_mock,
    ):
        first_module = SimpleNamespace(_socket_path="/tmp/socket-a")
        second_module = SimpleNamespace(_socket_path="/tmp/socket-a")
        connection_mock.return_value.get_capabilities.return_value = '{"network_api": "cliconf"}'
        cached_connection = MagicMock()
        cli_mock.return_value = cached_connection

        first_result = nxos.get_connection(first_module)
        second_result = nxos.get_connection(second_module)

        self.assertIs(first_result, cached_connection)
        self.assertIs(second_result, cached_connection)
        self.assertEqual(nxos._DEVICE_CONNECTIONS, {"/tmp/socket-a": cached_connection})
        connection_mock.assert_called_once_with("/tmp/socket-a")
        cli_mock.assert_called_once_with(first_module)

    @patch.object(nxos, "HttpApi")
    @patch.object(nxos, "Connection")
    def test_get_connection_caches_nxapi_connections_by_socket_path(
        self,
        connection_mock,
        httpapi_mock,
    ):
        module_a = SimpleNamespace(_socket_path="/tmp/nxapi-socket-a")
        module_b = SimpleNamespace(_socket_path="/tmp/nxapi-socket-b")
        proxy_a = MagicMock()
        proxy_b = MagicMock()
        proxy_a.get_capabilities.return_value = '{"network_api": "nxapi"}'
        proxy_b.get_capabilities.return_value = '{"network_api": "nxapi"}'
        connection_mock.side_effect = [proxy_a, proxy_b]
        connection_a = MagicMock()
        connection_b = MagicMock()
        httpapi_mock.side_effect = [connection_a, connection_b]

        result_a = nxos.get_connection(module_a)
        result_b = nxos.get_connection(module_b)

        self.assertIs(result_a, connection_a)
        self.assertIs(result_b, connection_b)
        self.assertEqual(
            nxos._DEVICE_CONNECTIONS,
            {
                "/tmp/nxapi-socket-a": connection_a,
                "/tmp/nxapi-socket-b": connection_b,
            },
        )
        self.assertEqual(
            connection_mock.call_args_list,
            [call("/tmp/nxapi-socket-a"), call("/tmp/nxapi-socket-b")],
        )
        self.assertEqual(
            httpapi_mock.call_args_list,
            [call(module_a), call(module_b)],
        )
