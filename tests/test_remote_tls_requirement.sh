#!/bin/bash
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/conf.d"
printf '[mysqld]\n  ssl-ca = /custom/ca.pem\n!include %s/conf.d/custom.cnf\n' "$tmp" > "$tmp/50-server.cnf"
printf '[mysqld]\n  ssl-cert = /custom/server.pem\n  ssl-key = /custom/server.key\nrequire_secure_transport = ON\n' > "$tmp/conf.d/custom.cnf"
cp "$tmp/50-server.cnf" "$tmp/before-server"
cp "$tmp/conf.d/custom.cnf" "$tmp/before-custom"
export TEST_DIR="$tmp"
printf 1 > "$tmp/state"
printf YES > "$tmp/have-ssl"
cat > "$tmp/bin/mysql" <<'EOF'
#!/bin/bash
set -eu
printf '%s\n' "$*" >> "$TEST_DIR/mysql.log"
case "$*" in
    *'@@have_ssl'*) cat "$TEST_DIR/have-ssl" ;;
    *'SELECT COALESCE'*) cat "$TEST_DIR/state" ;;
    *'REQUIRE SSL'*) printf 1 > "$TEST_DIR/state" ;;
    *'REQUIRE NONE'*) printf 0 > "$TEST_DIR/state" ;;
    *) echo 'Unexpected mysql command' >&2; exit 1 ;;
esac
EOF
cat > "$tmp/bin/systemctl" <<'EOF'
#!/bin/bash
echo 'Unexpected service control' >&2
exit 1
EOF
chmod +x "$tmp/bin/mysql" "$tmp/bin/systemctl"
export PATH="$tmp/bin:$PATH"
helper="$root/overlay/usr/local/bin/turnkey-mysql-ssl"

test "$(bash "$helper" status)" = True
bash "$helper" disable
test "$(cat "$tmp/state")" = 0
test "$(bash "$helper" status || test "$?" -eq 10)" = False
test "$(grep -c 'ALTER USER' "$tmp/mysql.log")" = 1
bash "$helper" disable
test "$(grep -c 'ALTER USER' "$tmp/mysql.log")" = 1
cmp "$tmp/50-server.cnf" "$tmp/before-server"
cmp "$tmp/conf.d/custom.cnf" "$tmp/before-custom"
bash "$helper" enable
test "$(cat "$tmp/state")" = 1
test "$(grep -c 'ALTER USER' "$tmp/mysql.log")" = 2
bash "$helper" enable
test "$(grep -c 'ALTER USER' "$tmp/mysql.log")" = 2
printf 2 > "$tmp/state"
if bash "$helper" disable; then echo 'X509 constraint was removed' >&2; exit 1; fi
test "$(cat "$tmp/state")" = 2
printf 0 > "$tmp/state"
printf DISABLED > "$tmp/have-ssl"
if bash "$helper" enable; then echo 'TLS requirement enabled without TLS' >&2; exit 1; fi
test "$(cat "$tmp/state")" = 0
cmp "$tmp/50-server.cnf" "$tmp/before-server"
cmp "$tmp/conf.d/custom.cnf" "$tmp/before-custom"
echo 'remote TLS requirement checks passed'
