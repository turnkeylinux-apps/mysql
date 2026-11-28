Connect to MySQL/MariaDB remotely
=================================

As per all previous releases, by default TurnKey MySQL (MariaDB) appliance
listens on all interfaces via (default MySQL/MariaDB) port **3306**.

However, since v16.0 there have been some changes...

New remote user username
------------------------

As of v16.0+ the default "root-like" user is now named "remote".

TLS for the "remote" user
-------------------------

By default, the ``remote`` account requires TLS for TCP connections. Other accounts
follow their own MariaDB grants.
To inspect this setting in Confconsole, open **Advanced > System Settings >
MySQL remote SSL**.
This changes the account requirement. MariaDB's server-wide TLS settings and
other accounts' requirements continue to apply.

SSL details
-----------

First boot generates a private CA and a server certificate under
``/etc/mysql/certificates``, which MariaDB uses by default. Copy the public CA
certificate, ``ca.pem``, to the client over a trusted channel. If you configure
different certificate paths, copy the CA for that server certificate instead.
Keep ``ca.key`` and ``cert.key`` on the server:
they are private keys. By default, the ``remote`` account requires encrypted TLS;
it does not require the server's private key on the client.

To issue a hostname-verified certificate using the default CA, open **MySQL
Server Identity** under **Servers** in Webmin or **Advanced > System Settings**
in Confconsole. Issue a certificate for the DNS name or IP address clients will
use. The action shows its expiry; to renew it, issue another certificate for the
same address. Copy the public CA certificate to each client, then connect using
that address::

   mariadb --ssl-ca=/path/to/ca.pem --ssl-verify-server-cert \
       -h remote-mysql.example.com -u remote -p

Make the CA certificate readable to the client user. Use the actual server
name from the certificate in place of ``remote-mysql.example.com``.

For example, a successful connection opens the MariaDB monitor::

   root@core ~# mariadb --ssl-ca=/path/to/ca.pem \
       --ssl-verify-server-cert -h remote-mysql.example.com -u remote -p
   Enter password:
   Welcome to the MariaDB monitor.  Commands end with ; or \g.
   Your MariaDB connection id is 41
   Server version: 10.3.22-MariaDB-0+deb10u1 Debian 10

   Copyright (c) 2000, 2018, Oracle, MariaDB Corporation Ab and others.

   Type 'help;' or '\h' for help. Type '\c' to clear the current input statement.

   MariaDB [(none)]>

Then to demonstrate that the connection is encrypted, you can use the '\s'
command. I.e.::

   MariaDB [(none)]> \s
   --------------
   mysql  Ver 15.1 Distrib 10.3.22-MariaDB, for debian-linux-gnu (x86_64) using readline 5.2

   Connection id:		41
   Current database:
   Current user:		remote@remote-mysql.example.com
   SSL:			Cipher in use is DHE-RSA-AES256-SHA
   Current pager:		less -X -R -F
   Using outfile:		''
   Using delimiter:	;
   Server:			MariaDB
   Server version:		10.3.22-MariaDB-0+deb10u1 Debian 10
   Protocol version:	10
   Connection:		192.168.1.74 via TCP/IP
   Server characterset:	utf8mb4
   Db     characterset:	utf8mb4
   Client characterset:	utf8mb4
   Conn.  characterset:	utf8mb4
   TCP port:		3306
   Uptime:			34 min 12 sec

   Threads: 7  Questions: 77  Slow queries: 0  Opens: 32  Flush tables: 1  Open tables: 26  Queries per second avg: 0.037
   --------------

Note the ciper noted against "SSL:"! :)

Alternate configurations
------------------------

There are a number of alternate configurations possible (including using
"proper" CA signed certs) but you are on your own with those for now.
Please see the `MariaDB "Securing Connections" KB page`_ for further ideas.

If you do configure this appliance to connect via SSL in alternate way and
would like to share your config (please do!), and/or have any questions
please feel free to post in the `TurnKey forums`_.

For the most up to date details, please check the `MySQL appliance page`_
and/or the `docs`_.

.. _MariaDB "Securing Connections" KB page: https://mariadb.com/kb/en/securing-connections-for-client-and-server/
.. _TurnKey forums: https://www.turnkeylinux.org/forum
.. _MySQL appliance page: https://www.turnkeylinux.org/mysql
.. _docs: https://github.com/turnkeylinux-apps/mysql/tree/master/docs
