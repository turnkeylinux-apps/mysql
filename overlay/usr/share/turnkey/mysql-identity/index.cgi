#!/usr/bin/perl
use strict;
use warnings;
BEGIN { push @INC, '..'; }
use WebminCore;
our %in;
init_config();

sub e { return html_escape($_[0] // ''); }
sub manage_allowed {
    # Issuing a server certificate restarts the whole database and changes
    # its identity for every client. Require current, unrestricted MySQL
    # management access, not access to an unrelated Webmin module.
    return 0 if is_readonly_mode() || !foreign_available('mysql');
    my %acl = get_module_acl(undef, 'mysql');
    return ($acl{'dbs'} || '') eq '*' && ($acl{'stop'} || '') eq '1' &&
           ($acl{'perms'} || '') eq '1' && !($acl{'edonly'} || '') &&
           !($acl{'user'} || '') &&
           (!($acl{'buser'} || '') || $acl{'buser'} eq 'root');
}
sub command {
    my (@args) = @_;
    my $pid = open(my $output, '-|');
    return ('Could not start certificate setup.', 1) unless defined $pid;
    if (!$pid) {
        open STDERR, '>&', STDOUT or exit 1;
        exec '/usr/local/bin/turnkey-mysql-identity', @args;
        exit 1;
    }
    local $/;
    my $text = <$output> // '';
    close $output;
    return ($text, $? != 0);
}

error('The form is too large.') if ($ENV{'CONTENT_LENGTH'} || 0) > 16384;
my %query;
ReadParse(\%query, 'GET');
error('Submit this action from this page.') if exists $query{'action'};
if (($ENV{'REQUEST_METHOD'} || '') eq 'POST') {
    local $ENV{'QUERY_STRING'} = '';
    ReadParse();
}
for my $v (values %in) {
    error('Submit each field once.') if defined($v) && $v =~ /\x00/;
}
my $action = $in{'action'} || '';
if ($action) {
    error('Choose an action on this page.') unless $action =~ /\A(?:review|issue)\z/;
    error('You have permission to view these settings only.') unless manage_allowed();
    my $host = $ENV{'HTTP_HOST'} || '';
    my $origin = $ENV{'HTTP_ORIGIN'} || '';
    my $referer = $ENV{'HTTP_REFERER'} || '';
    my $scheme = lc($ENV{'HTTPS'} || '') =~ /\A(?:on|1)\z/ ? 'https' : 'http';
    my $site = "$scheme://$host";
    error('Open this page in Webmin and submit the action again.')
        if ($ENV{'REQUEST_METHOD'} || '') ne 'POST' || !$host ||
           ($origin ? lc($origin) ne lc($site) : $referer !~ m{^\Q$site\E/}i) ||
           ($ENV{'HTTP_SEC_FETCH_SITE'} || '') =~ /^(?:same-site|cross-site)$/;
}
my ($current, $status_failed) = command('status');
my ($message, $failed);
if ($action eq 'issue') {
    ($message, $failed) = command('set', $in{'identity'} // '');
    if (!$failed) {
        redirect('index.cgi?issued=1');
        exit;
    }
} elsif (($query{'issued'} || '') eq '1') {
    $message = 'Certificate issued. Configure clients to trust /etc/mysql/certificates/ca.pem.';
}
ui_print_header(undef, 'MySQL Server Identity', '', undef, 0, 1);
print '<h2>Configured server certificate</h2><div id="identity-status" style="white-space:pre-wrap;overflow-wrap:anywhere;word-break:normal">', e($current), '</div>';
print '<p role="status">', e($message), '</p>' if defined $message;
if (!manage_allowed()) {
    print '<p>You have permission to view these settings only.</p>';
} elsif ($action eq 'review') {
    print '<h2>Review certificate</h2><p>Server hostname or IP address: <strong>',
          e($in{'identity'}), '</strong></p>';
    print '<p>This replaces the current server identity and briefly restarts MySQL. ',
          'If needed, it restores the default TLS certificate settings. ',
          'Clients checking the previous hostname or IP address will need to use the new address. ',
          'Copy <code>/etc/mysql/certificates/ca.pem</code> securely to each client ',
          'and configure it to trust that CA certificate.</p>';
    print ui_form_start('index.cgi', 'post');
    print '<input type="hidden" name="action" value="issue">',
          '<input type="hidden" name="identity" value="', e($in{'identity'}), '">';
    print ui_form_end([[undef, 'Issue certificate']]);
    print '<p><a href="index.cgi">Edit address</a></p>';
} else {
    print '<p>Enter the hostname or IP address that clients use to connect to MySQL.</p>';
    print ui_form_start('index.cgi', 'post');
    print '<input type="hidden" name="action" value="review">';
    print ui_table_start();
    print ui_table_row('Hostname or IP address', ui_textbox('identity', $in{'identity'} || '', 35, 0, 253, 'required'));
    print ui_table_end();
    print ui_form_end([[undef, 'Review certificate']]);
}
ui_print_footer('/', 'Webmin');
