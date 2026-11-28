#!/usr/bin/perl
use strict;
use warnings;
BEGIN { $ENV{'WEBMIN_CONFIG'} = '/etc/webmin'; }
use WebminCore;
# Webmin requires command-line callers to be located under its root. This
# installer is shipped outside that tree, so initialize it as a root script.
$0 = '/usr/share/webmin/install-mysql-identity-webmin.pl';
chdir '/usr/share/webmin' or die "Could not enter Webmin root: $!";
init_config();

my @principals;
if (!foreign_exists('mysql-identity')) {
    my %users;
    read_acl(undef, \%users);
    foreign_require('acl', 'acl-lib.pl');
    @principals = (
        (grep { indexof('mysql', @{$users{$_}}) >= 0 } keys %users),
        (map { $_->{'name'} }
         grep { indexof('mysql', @{$_->{'modules'}}) >= 0 } acl::list_groups()),
    );
}
foreign_require('webmin', 'webmin-lib.pl');
my $result = webmin::install_webmin_module(
    '/tmp/mysql-identity.wbm.gz', 0, 0, \@principals);
die "Could not install MySQL Server Identity: $result\n" unless ref($result) eq 'ARRAY';
for my $file ('index.cgi', 'module.info') {
    my $installed = "/usr/share/webmin/mysql-identity/$file";
    my $source = "/usr/share/turnkey/mysql-identity/$file";
    system 'cmp', '-s', $source, $installed;
    die "MySQL Server Identity was not installed correctly: $file\n" if $? != 0;
}
