#!/usr/bin/perl
use strict; use warnings;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use config;
use websec;

websec::init_cgi();
my $cgi = CGI->new;
websec::check_cgi_error($cgi);
websec::require_post();   # nur per POST und nur von der eigenen Seite (CSRF-Schutz)

my $action = $cgi->param('action') // '';

# Nur die beiden bekannten Aktionen; alles andere aendert nichts.
if ($action eq 'enable' || $action eq 'disable') {
    my $cfg = config::read_config();
    $cfg->{PLUGIN_ENABLED} = ($action eq 'enable') ? 'true' : 'false';
    eval { config::write_config($cfg); };
}
print $cgi->redirect('index.cgi');
