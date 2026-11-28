"""Configure the identity clients use to verify the MySQL server."""

import subprocess

TITLE = 'MySQL Server Identity'
HELPER = '/usr/local/bin/turnkey-mysql-identity'


def run():
    try:
        status = subprocess.run([HELPER, 'status'], capture_output=True,
                                text=True, check=False)
        current = (status.stdout or status.stderr).strip()
    except OSError as exc:
        console.msgbox(TITLE, 'Could not read the certificate: {}'.format(exc))
        return
    while True:
        result, name = console.inputbox(
            TITLE, '{}\n\nEnter the hostname or IP address that clients use to connect to MySQL:'.format(current))
        if result != 'ok':
            return
        message = ('Issue a certificate for {}? MySQL will briefly restart. '
                   'If needed, default TLS certificate settings will be restored. '
                   'Clients checking the previous hostname or IP must use the '
                   'new address. Copy /etc/mysql/certificates/ca.pem securely '
                   'to each client and configure it to trust that CA.').format(name)
        result = console._wrapper('yesno', message, 14, 72,
                                  yes_label='Issue certificate', no_label='Cancel')
        if result != 'ok':
            return
        try:
            completed = subprocess.run([HELPER, 'set', name], capture_output=True,
                                       text=True, check=False)
            output = completed.stdout if completed.returncode == 0 else completed.stderr
            console.msgbox(TITLE, output.strip())
            if completed.returncode == 0:
                return
        except OSError as exc:
            console.msgbox(TITLE, 'Could not start certificate setup: {}'.format(exc))
            return
