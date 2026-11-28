"""Enable/Disable SSL for MySQL remote connections"""

import subprocess
import os

SCRIPT_PATH = '/usr/local/bin/turnkey-mysql-ssl'


def set_ssl(set_status):
    subprocess.run([SCRIPT_PATH, set_status], check=True, capture_output=True, text=True)


def check_status():
    if os.path.isfile(SCRIPT_PATH) and os.access(SCRIPT_PATH, os.X_OK):
        exit_code = subprocess.run([SCRIPT_PATH, 'status']).returncode
        if exit_code == 0:
            return 'enabled'
        elif exit_code == 10:
            return 'disabled'
    else:
        return False


def run():
    if not os.path.isfile(SCRIPT_PATH) or not os.access(SCRIPT_PATH, os.X_OK):
        msg = ('The script to toggle SSL for MySQL remote connections is either missing or not executable.\n'
               'Please investigate or report this issue.')
        console.msgbox('Error', msg)
        return
    status = check_status()
    if not status:
        console.msgbox('Error', 'Could not determine the remote account TLS requirement. '
                       'Check that MariaDB and the remote account are available.')
        return
    if status:
        while status:
            action = 'disable' if status == 'enabled' else 'enable'
            label = 'Allow without TLS' if status == 'enabled' else 'Require TLS'
            if action == 'disable':
                detail = ('Allowing connections without TLS can expose credentials and data. '
                          'Server-wide settings may still require TLS.')
            else:
                detail = 'The remote account will require TLS for TCP connections.'
            msg = ('The default remote account TLS requirement is {}.\n\n{}\n\n'
                   'This action changes only the default remote account.').format(status, detail)
            r = console._wrapper('yesno', msg, 17, 65,
                                 yes_label=label, no_label='Back')
            if r != 'ok':
                return
            try:
                set_ssl(action)
            except subprocess.CalledProcessError as error:
                console.msgbox('Error', 'Could not change MariaDB TLS settings.\n\n' +
                               (error.stderr.strip() or 'Check MariaDB and the remote account.'))
                return
            status = check_status()
        console.msgbox('Error', 'Could not determine the remote account TLS requirement.')
