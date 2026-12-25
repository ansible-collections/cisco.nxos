# -*- coding: utf-8 -*-
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)
"""Unit tests of the action plugin that every nxos module uses."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch

from ansible_collections.cisco.nxos.plugins.action import nxos


def _action(module, connection="ansible.netcommon.network_cli", args=None, options=None):
    """An ActionModule for a task of `module` over `connection`, with the options of the connection."""
    action = nxos.ActionModule.__new__(nxos.ActionModule)
    action._task = SimpleNamespace(action="cisco.nxos." + module, args=args or {})
    action._play_context = SimpleNamespace(connection=connection, remote_addr="192.0.2.1")
    options = dict(options or {})
    action._connection = MagicMock()
    action._connection.socket_path = "/tmp/socket"
    action._connection.get_option.side_effect = lambda name: options[name]
    return action


class TestNxosActionModule(TestCase):
    def setUp(self):
        self.parent_run = patch.object(
            nxos.ActionNetworkModule,
            "run",
            return_value={"parent": True},
        ).start()
        self.connection = patch.object(nxos, "Connection").start()
        self.display = patch.object(nxos, "display").start()
        self.addCleanup(patch.stopall)

    def _socket_options(self, options):
        """The options of the connection that the plugin reads through Connection(socket_path)."""
        conn = self.connection.return_value
        conn.get_option.side_effect = lambda name: options[name]
        return conn

    def test_a_module_over_network_cli_and_httpapi_runs(self):
        for connection in ("ansible.netcommon.network_cli", "ansible.netcommon.httpapi"):
            action = _action("nxos_vlans", connection)
            self.assertEqual(action.run(task_vars={"a": 1}), {"parent": True})
            self.parent_run.assert_called_with(task_vars={"a": 1})

    def test_the_config_module_is_noted(self):
        action = _action("nxos_config")
        action.run()
        self.assertTrue(action._config_module)
        action = _action("nxos_vlans")
        action.run()
        self.assertFalse(action._config_module)

    def test_an_unknown_connection_is_refused(self):
        action = _action("nxos_vlans", "ansible.netcommon.netconf")
        result = action.run()
        self.assertTrue(result["failed"])
        self.assertEqual(
            result["msg"],
            "Connection type ansible.netcommon.netconf is not valid for this module",
        )
        self.parent_run.assert_not_called()

    def test_httpapi_is_refused_for_file_copy_and_nxapi(self):
        for module in ("nxos_file_copy", "nxos_nxapi"):
            action = _action(module, "httpapi")
            result = action.run()
            self.assertEqual(
                result,
                {
                    "failed": True,
                    "msg": "Connection httpapi is not valid for {0} module.".format(module),
                },
            )

    def test_file_copy_needs_network_cli(self):
        action = _action("nxos_file_copy", "ansible.netcommon.httpapi")
        result = action.run()
        self.assertTrue(result["failed"])
        self.assertEqual(
            result["msg"],
            "Connection type must be fully qualified name for network_cli connection type, "
            "got ansible.netcommon.httpapi",
        )

    def test_file_copy_without_file_pull_changes_nothing(self):
        conn = self._socket_options({"persistent_command_timeout": 30})
        action = _action("nxos_file_copy", args={"file_pull": False})
        self.assertEqual(action.run(), {"parent": True})
        conn.set_option.assert_not_called()

    def test_file_copy_with_file_pull_uses_the_timeout_and_the_port_of_the_task(self):
        conn = self._socket_options({"persistent_command_timeout": 30})
        action = _action(
            "nxos_file_copy",
            args={"file_pull": True, "file_pull_timeout": 500, "connect_ssh_port": 2222},
        )
        action.run()
        self.assertEqual(
            conn.set_option.call_args_list,
            [(("persistent_command_timeout", 500),), (("port", 2222),)],
        )

    def test_file_copy_with_file_pull_raises_a_short_timeout_to_300(self):
        conn = self._socket_options({"persistent_command_timeout": 100})
        action = _action("nxos_file_copy", args={"file_pull": True})
        action.run()
        self.assertEqual(
            conn.set_option.call_args_list,
            [(("persistent_command_timeout", 300),), (("port", 22),)],
        )

    def test_file_copy_with_file_pull_keeps_a_long_timeout(self):
        conn = self._socket_options({"persistent_command_timeout": 600})
        action = _action("nxos_file_copy", args={"file_pull": True})
        action.run()
        self.assertEqual(conn.set_option.call_args_list, [(("port", 22),)])

    def test_install_os_needs_long_timeouts(self):
        options = {"persistent_command_timeout": 300, "persistent_connect_timeout": 700}
        action = _action("nxos_install_os", options=options)
        result = action.run()
        self.assertTrue(result["failed"])
        self.assertEqual(
            result["msg"],
            "PERSISTENT_COMMAND_TIMEOUT and PERSISTENT_CONNECT_TIMEOUT must be set to 600 seconds or higher "
            "when using nxos_install_os module. Current persistent_command_timeout setting:300 "
            "Current persistent_connect_timeout setting:700",
        )
        options = {"persistent_command_timeout": 600, "persistent_connect_timeout": 100}
        action = _action("nxos_install_os", options=options)
        self.assertTrue(action.run()["failed"])
        self.parent_run.assert_not_called()

    def test_install_os_with_long_timeouts_runs(self):
        options = {"persistent_command_timeout": 600, "persistent_connect_timeout": 600}
        action = _action("nxos_install_os", options=options)
        self.assertEqual(action.run(), {"parent": True})
        self.display.vvvv.assert_any_call("PERSISTENT_CONNECT_TIMEOUT is 600", "192.0.2.1")

    def test_gir_raises_a_short_timeout_to_200(self):
        conn = self._socket_options({"persistent_command_timeout": 100})
        action = _action("nxos_gir")
        self.assertEqual(action.run(), {"parent": True})
        conn.set_option.assert_called_once_with("persistent_command_timeout", 200)
        self.display.warning.assert_called_once_with(
            "timeout value extended to 200s for nxos_gir",
        )

    def test_gir_keeps_a_long_timeout(self):
        conn = self._socket_options({"persistent_command_timeout": 300})
        action = _action("nxos_gir", "ansible.netcommon.httpapi")
        action.run()
        conn.set_option.assert_not_called()
        self.display.warning.assert_not_called()
