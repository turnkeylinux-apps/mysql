<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01//EN" "http://www.w3.org/TR/html4/strict.dtd">

<html lang="en">
    <head>
        <meta http-equiv="Content-Type" content="text/html; charset=utf-8">
        <meta http-equiv="Content-Style-Type" content="text/css">
        <meta http-equiv="Content-Script-Type" content="text/javascript">

        <title>TurnKey MySQL</title>
        
        <link rel="stylesheet" href="css/ui.tabs.css" type="text/css" media="print, projection, screen">
        <link rel="stylesheet" href="css/base.css" type="text/css">
        <style>
            #container-1 { max-width: 100%; }
            #docs pre { white-space: pre-wrap; overflow-wrap: anywhere; }
        </style>

        <script src="js/jquery-1.2.6.js" type="text/javascript"></script>
        <script src="js/ui.core.js" type="text/javascript"></script>
        <script src="js/ui.tabs.js" type="text/javascript"></script>
        <script type="text/javascript">
            $(function() {
                $('#container-1 > ul').tabs({ fx: { opacity: 'toggle'} });
            });
        </script>
    </head>

    <body>
        <h1>TurnKey MySQL</h1>
        
        <div id="container-1">
            <ul>
                <li><a href="#cp"><span>Control Panel</span></a></li>
                <li><a href="#docs"><span>Connection Docs</span></a></li>
            </ul>

            <div id="cp">
                <div class="fragment-content">
                    <div>
                        <a href="https://<?php print
                        $_SERVER['HTTP_HOST']; ?>:12321"><img
                        src="images/webmin.png"/>Webmin</a>
                    </div>
                    <div>
                        <a href="https://<?php print
                        $_SERVER['HTTP_HOST']; ?>:12322"><img
                        src="images/adminer.png"/>Adminer</a>
                    </div>
                    <div></div>
                    <div></div>
                    <div></div>

                    <h2>Resources and references</h2>
                    <ul>
                        <li><a
                        href="https://www.turnkeylinux.org/mysql">
                        TurnKey MySQL release notes</a></li>
                        <li>Connection Docs tab (above) has connection info (or see <a
                        href="https://github.com/turnkeylinux-apps/mysql/tree/master/docs">
                        online</a>)</li>
                    </ul>

                </div>
            </div>
            <div id="docs">
                <div class="fragment-content">
                    <h2>Connection Hints</h2>

                    <p>As per all previous releases, by default TurnKey MySQL (MariaDB) appliance
                    listens on all interfaces via (default MySQL/MariaDB) port
                    <strong>3306</strong>.</p>

                    <p>However, since v16.0 there have been some changes...</p>

                    <h3>New remote user username</h3>
                    As of v16.0+ the default "root-like" user is now named
                    "<strong>remote</strong>".

                    <h3>TLS for the "remote" user</h3>

                    <p>By default, the <code>remote</code> account requires TLS for TCP
                    connections. Other accounts follow their own MariaDB grants.</p>

                    <p>In Confconsole, open <strong>Advanced &gt; System Settings &gt;
                    MySQL remote SSL</strong> to inspect or change this account requirement.
                    Server-wide TLS settings and other accounts' requirements continue to apply.</p>

                    <h3>SSL details</h3>

                    <p>First boot generates a private CA and server certificate in
                    <code>/etc/mysql/certificates</code>, which MariaDB uses by default. Copy the public
                    CA certificate, <code>ca.pem</code>, to the client over a trusted channel. If you
                    configure different certificate paths, copy the CA for that server certificate instead. Keep the private
                    keys <code>ca.key</code> and <code>cert.key</code> on the server.</p>

                    <p>To issue a hostname-verified certificate using the default CA, open
                    <strong>MySQL Server Identity</strong> under <strong>Servers</strong> in
                    Webmin or <strong>Advanced &gt; System Settings</strong> in Confconsole.
                    Issue a certificate for the DNS name or IP address clients will use. The
                    action shows its expiry; to renew it, issue another certificate for the same
                    address. Copy the public CA certificate to each client, then connect using
                    that address:</p>

                    <pre>mariadb \
    --ssl-ca=/path/to/ca.pem \
    --ssl-verify-server-cert \
    -h remote-mysql.example.com \
    -u remote -p</pre>

                    <p>After connecting, enter <code>\s</code> and check that the
                    <code>SSL</code> line shows a cipher.</p>

                <h3>Alternate configurations</h3>
                There are a number of alternate configrations possible (including using "proper" CA
                signed certs) but you are on your own with those for now. Please see the <a
                href="https://mariadb.com/kb/en/securing-connections-for-client-and-server/">
                MariaDB "Securing Connections" KB page</a> for further ideas.<p>

                <p>If you do configure this appliance to connect via SSL in alternate way and would
                like to share your config (please do!), and/or have any questions please feel free
                to post in the <a href="https://www.turnkeylinux.org/forum">TurnKey forums</a>.</p>

                <p>For the most up to date details, please check the <a
                href="https://www.turnkeylinux.org/mysql">MySQL appliance page</a> and/or the <a
                href="https://github.com/turnkeylinux-apps/mysql/tree/master/docs">docs</a>.</p>
                </div>
            </div>

        </div>
    </body>
</html>
