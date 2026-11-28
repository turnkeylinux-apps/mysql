#!/usr/bin/python3
"""Exercise the account TLS control's decisions and explanations."""

import importlib.util
from pathlib import Path
import unittest
from unittest import mock


PLUGIN = (Path(__file__).resolve().parents[1] /
          'overlay/usr/lib/confconsole/plugins.d/System_Settings/MySQL_Remote_SSL.py')
spec = importlib.util.spec_from_file_location('remote_tls', PLUGIN)
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)


class Console:
    def __init__(self):
        self.dialogs = []

    def _wrapper(self, *args, **kwargs):
        self.dialogs.append((args, kwargs))
        return 'ok' if len(self.dialogs) == 1 else 'cancel'

    def msgbox(self, *args):
        raise AssertionError('Unexpected error dialog: {}'.format(args))


class RemoteTLSUI(unittest.TestCase):
    def test_actions_and_scope(self):
        for start, end, action, label in (
                ('enabled', 'disabled', 'disable', 'Allow without TLS'),
                ('disabled', 'enabled', 'enable', 'Require TLS')):
            with self.subTest(start=start):
                console = Console()
                with mock.patch.object(plugin, 'console', console, create=True), \
                     mock.patch.object(plugin.os.path, 'isfile', return_value=True), \
                     mock.patch.object(plugin.os, 'access', return_value=True), \
                     mock.patch.object(plugin, 'check_status', side_effect=[start, end]), \
                     mock.patch.object(plugin, 'set_ssl') as set_ssl:
                    plugin.run()
                set_ssl.assert_called_once_with(action)
                message = console.dialogs[0][0][1]
                self.assertEqual(console.dialogs[0][1]['yes_label'], label)
                self.assertIn('only the default remote account', message)
                if action == 'disable':
                    self.assertIn('expose credentials and data', message)
                    self.assertIn('Server-wide settings may still require TLS', message)
                else:
                    self.assertIn('will require TLS', message)


if __name__ == '__main__':
    unittest.main()
