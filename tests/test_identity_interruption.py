#!/usr/bin/python3
"""Check that interruption cannot select a mismatched certificate pair."""

import importlib.machinery
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import types
import unittest
from unittest import mock


HELPER = Path(__file__).resolve().parents[1] / 'overlay/usr/local/bin/turnkey-mysql-identity'
loader = importlib.machinery.SourceFileLoader('mysql_identity', str(HELPER))
spec = importlib.util.spec_from_loader(loader.name, loader)
identity = importlib.util.module_from_spec(spec)
loader.exec_module(identity)


class CertificateStatus(unittest.TestCase):
    def test_no_san_still_shows_expiry_and_renewal(self):
        with tempfile.TemporaryDirectory() as directory:
            certs = Path(directory)
            subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes',
                            '-keyout', str(certs / 'cert.key'), '-out', str(certs / 'cert.pem'),
                            '-days', '365000', '-subj', '/CN=MySQL server'],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with mock.patch.object(identity, 'CERTS', certs):
                status = identity.certificate_status()
            self.assertIn('no hostname or IP address', status)
            self.assertIn('Expires:', status)
            self.assertIn('To renew, issue a certificate for the same address.', status)

    def test_status_follows_active_configuration(self):
        with mock.patch.object(identity, 'CERTS', Path('/etc/mysql/certificates')):
            cases = (
                (b'YES\t\t\t\n', 'automatically generated certificate'),
                (b'DISABLED\t\t\t\n', 'TLS is unavailable'),
            )
            for output, message in cases:
                with self.subTest(output=output), mock.patch.object(identity, 'run', return_value=output):
                    self.assertIn(message, identity.current_certificate_status())
            with mock.patch.object(identity, 'run', return_value=b'YES\t/custom/ca\t/custom/cert\t/custom/key\n'), \
                 mock.patch.object(identity, 'certificate_status', return_value='custom certificate') as status:
                self.assertEqual(identity.current_certificate_status(), 'custom certificate')
                status.assert_called_once_with('/custom/cert', managed=False)
            with mock.patch.object(identity, 'run', return_value=(
                    b'YES\t/etc/mysql/certificates/ca.pem\t/etc/mysql/certificates/cert.pem\t'
                    b'/etc/mysql/certificates/cert.key\n')), \
                 mock.patch.object(identity, 'certificate_status', return_value='managed certificate') as status:
                self.assertEqual(identity.current_certificate_status(), 'managed certificate')
                status.assert_called_once_with('/etc/mysql/certificates/cert.pem', managed=True)


@unittest.skipUnless(os.geteuid() == 0, 'generation ownership requires root')
class IdentityInterruption(unittest.TestCase):
    def test_interrupted_ownership_transfer_keeps_server_files_readable(self):
        mysql = types.SimpleNamespace(pw_uid=65534, pw_gid=65534)
        for interruption in range(1, 11):
            with self.subTest(interruption=interruption), tempfile.TemporaryDirectory() as directory:
                os.chmod(directory, 0o755)
                identity.CERTS = Path(directory) / 'certificates'
                identity.CERTS.mkdir(mode=0o755)
                identity.STORE = identity.CERTS / '.turnkey-server-identity'
                os.chown(identity.CERTS, mysql.pw_uid, mysql.pw_gid)
                for name in ('ca.pem', 'ca.key', 'cert.pem', 'cert.key'):
                    path = identity.CERTS / name
                    path.write_bytes(name.encode())
                    os.chown(path, mysql.pw_uid, mysql.pw_gid)
                    os.chmod(path, 0o400)
                pid = os.fork()
                if pid == 0:
                    chmod, chown = os.fchmod, os.fchown
                    calls = [0]

                    def after(func, *args):
                        func(*args)
                        calls[0] += 1
                        if calls[0] == interruption:
                            os._exit(99)

                    os.fchmod = lambda *args: after(chmod, *args)
                    os.fchown = lambda *args: after(chown, *args)
                    identity.protect_certificates(mysql)
                    os._exit(0)
                _, status = os.waitpid(pid, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 99)
                reader = os.fork()
                if reader == 0:
                    os.setgroups([])
                    os.setgid(mysql.pw_gid)
                    os.setuid(mysql.pw_uid)
                    try:
                        for name in ('ca.pem', 'cert.pem', 'cert.key'):
                            (identity.CERTS / name).read_bytes()
                        os._exit(0)
                    except BaseException:
                        os._exit(1)
                _, status = os.waitpid(reader, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 0)
                identity.protect_certificates(mysql)

    def test_certificate_directory_is_not_writable_by_mysql(self):
        mysql = types.SimpleNamespace(pw_uid=65534, pw_gid=65534)
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o755)
            identity.CERTS = Path(directory) / 'certificates'
            identity.CERTS.mkdir(mode=0o755)
            identity.STORE = identity.CERTS / '.turnkey-server-identity'
            os.chown(identity.CERTS, mysql.pw_uid, mysql.pw_gid)
            for name in ('ca.pem', 'ca.key', 'cert.pem', 'cert.key'):
                path = identity.CERTS / name
                path.write_bytes(name.encode())
                os.chown(path, mysql.pw_uid, mysql.pw_gid)
            identity.protect_certificates(mysql)
            pid = os.fork()
            if pid == 0:
                os.setgroups([])
                os.setgid(mysql.pw_gid)
                os.setuid(mysql.pw_uid)
                try:
                    self.assertEqual((identity.CERTS / 'cert.pem').read_bytes(), b'cert.pem')
                    with self.assertRaises(PermissionError):
                        (identity.CERTS / 'cert.pem').rename(identity.CERTS / 'other')
                    with self.assertRaises(PermissionError):
                        (identity.CERTS / 'ca.key').read_bytes()
                    os._exit(0)
                except BaseException:
                    os._exit(1)
            _, status = os.waitpid(pid, 0)
            self.assertEqual(os.waitstatus_to_exitcode(status), 0)

    def test_nonstandard_active_paths_are_rejected(self):
        identity.CERTS = Path('/etc/mysql/certificates')
        output = (b'/etc/mysql/certificates/ca.pem\t'
                  b'/etc/mysql/custom/cert.pem\t/etc/mysql/custom/cert.key\t3306\n')
        with mock.patch.object(identity, 'run', return_value=output):
            with self.assertRaisesRegex(RuntimeError, 'not using the standard'):
                identity.check_active_paths()

    def test_custom_port_is_checked_before_use(self):
        identity.CERTS = Path('/etc/mysql/certificates')
        output = (b'/etc/mysql/certificates/ca.pem\t'
                  b'/etc/mysql/certificates/cert.pem\t'
                  b'/etc/mysql/certificates/cert.key\t13306\n')
        with mock.patch.object(identity, 'run', return_value=output):
            with mock.patch.object(identity.socket, 'create_connection') as connect:
                self.assertEqual(identity.check_active_paths(), (13306, None))
                connect.assert_called_once_with(('127.0.0.1', 13306), timeout=3)
            with mock.patch.object(identity.socket, 'create_connection',
                                   side_effect=OSError('refused')):
                with self.assertRaisesRegex(RuntimeError, 'local TCP connections'):
                    identity.check_active_paths()

    def test_legacy_defaults_recover_without_overriding_other_tls_options(self):
        with tempfile.TemporaryDirectory() as directory:
            conf = Path(directory) / '50-server.cnf'
            original = (b'[mysqld]\n#ssl-ca = /etc/mysql/certificates/ca.pem\n'
                        b'#ssl-cert = /etc/mysql/certificates/cert.pem\n'
                        b'#ssl-key = /etc/mysql/certificates/cert.key\n')
            conf.write_bytes(original)
            os.chmod(conf, 0o644)
            with mock.patch.object(identity, 'CERTS', Path('/etc/mysql/certificates')), \
                 mock.patch.object(identity, 'SERVER_CONF', conf), \
                 mock.patch.object(identity, 'run', return_value=b'mariadbd options:\n--port=3306\n'):
                old, new = identity.legacy_tls_config()
                self.assertEqual(old, original)
                self.assertIn(b'\nssl-ca = /etc/mysql/certificates/ca.pem\n', new)
                identity.replace_server_config(old, new)
                self.assertEqual(conf.read_bytes(), new)
                identity.replace_server_config(new, old)
                self.assertEqual(conf.read_bytes(), original)
                with self.assertRaisesRegex(RuntimeError, 'configuration changed'):
                    identity.replace_server_config(new, old)
            for option in (b'--ssl-cert=/custom/cert.pem', b'--skip-ssl', b'--loose-ssl_ca=/custom/ca.pem'):
                with self.subTest(option=option), \
                     mock.patch.object(identity, 'CERTS', Path('/etc/mysql/certificates')), \
                     mock.patch.object(identity, 'SERVER_CONF', conf), \
                     mock.patch.object(identity, 'run', return_value=b'mariadbd options:\n' + option + b'\n'):
                    self.assertIsNone(identity.legacy_tls_config())
                    self.assertEqual(conf.read_bytes(), original)

    def test_custom_symlink_rejected_before_changing_directory_owner(self):
        mysql = types.SimpleNamespace(pw_uid=65534, pw_gid=65534)
        with tempfile.TemporaryDirectory() as directory:
            identity.CERTS = Path(directory) / 'certificates'
            identity.CERTS.mkdir()
            identity.STORE = identity.CERTS / '.turnkey-server-identity'
            os.chown(identity.CERTS, mysql.pw_uid, mysql.pw_gid)
            for name in ('ca.pem', 'ca.key', 'cert.key', 'custom.pem'):
                path = identity.CERTS / name
                path.write_bytes(name.encode())
                os.chown(path, mysql.pw_uid, mysql.pw_gid)
            (identity.CERTS / 'cert.pem').symlink_to('custom.pem')
            with self.assertRaisesRegex(RuntimeError, 'custom symbolic links'):
                identity.protect_certificates(mysql)
            self.assertEqual(identity.CERTS.stat().st_uid, mysql.pw_uid)
            self.assertEqual(os.readlink(identity.CERTS / 'cert.pem'), 'custom.pem')

    def test_each_link_change_leaves_matching_pair_and_can_retry(self):
        mysql = types.SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid())
        for interruption in range(1, 5):
            with self.subTest(interruption=interruption), tempfile.TemporaryDirectory() as directory:
                identity.CERTS = Path(directory)
                identity.STORE = identity.CERTS / '.turnkey-server-identity'
                cert = identity.CERTS / 'cert.pem'
                key = identity.CERTS / 'cert.key'
                cert.write_bytes(b'old-cert')
                key.write_bytes(b'old-key')
                pid = os.fork()
                if pid == 0:
                    original = identity.replace_link
                    calls = [0]

                    def interrupt(path, target):
                        original(path, target)
                        calls[0] += 1
                        if calls[0] == interruption:
                            os._exit(99)

                    identity.replace_link = interrupt
                    current, _ = identity.managed_pair(cert, key, mysql)
                    name = 'generation-' + 'a' * 24
                    pair = identity.STORE / name
                    pair.mkdir()
                    (pair / 'cert.pem').write_bytes(b'new-cert')
                    (pair / 'cert.key').write_bytes(b'new-key')
                    identity.replace_link(current, name)
                    os._exit(0)
                _, status = os.waitpid(pid, 0)
                self.assertEqual(os.waitstatus_to_exitcode(status), 99)
                observed = (cert.read_bytes(), key.read_bytes())
                self.assertIn(observed, ((b'old-cert', b'old-key'),
                                         (b'new-cert', b'new-key')))
                identity.managed_pair(cert, key, mysql)
                self.assertEqual((cert.read_bytes(), key.read_bytes()), observed)

    def test_custom_symbolic_links_are_left_untouched(self):
        mysql = types.SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid())
        with tempfile.TemporaryDirectory() as directory:
            identity.CERTS = Path(directory)
            identity.STORE = identity.CERTS / '.turnkey-server-identity'
            cert = identity.CERTS / 'cert.pem'
            key = identity.CERTS / 'cert.key'
            (identity.CERTS / 'custom.pem').write_bytes(b'custom-cert')
            cert.symlink_to('custom.pem')
            key.write_bytes(b'custom-key')
            with self.assertRaisesRegex(RuntimeError, 'custom symbolic links'):
                identity.managed_pair(cert, key, mysql)
            self.assertEqual(os.readlink(cert), 'custom.pem')
            self.assertEqual(key.read_bytes(), b'custom-key')


if __name__ == '__main__':
    unittest.main()
