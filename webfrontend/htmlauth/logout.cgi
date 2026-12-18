#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use config;
use auth_store;
use websec;

binmode STDOUT, ':encoding(UTF-8)';

websec::init_cgi();
my $cgi = CGI->new;
websec::check_cgi_error($cgi);
websec::require_post();   # nur per POST und nur von der eigenen Seite (CSRF-Schutz)

# Token, Passwort, Fehlzaehler und lokalen Schluessel loeschen ...
my $ok = eval { auth_store::wipe(); 1 };
my $err = $ok ? '' : ($@ || 'Unbekannter Fehler');

# ... sowie Konto und Pool aus der Konfiguration (gehoeren zum alten Konto).
if ($ok) {
    my $cfg = config::read_config();
    $cfg->{ONDILO_EMAIL} = '';
    $cfg->{POOL_ID}      = '';
    $cfg->{POOL_NAME}    = '';
    eval { config::write_config($cfg); };
}

print $cgi->header(-type => 'text/html', -charset => 'utf-8');
print "<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'>";
print "<meta name='viewport' content='width=device-width, initial-scale=1'>";
print "<title>Ondilo2Loxone - Abgemeldet</title></head>";
print "<body style='font-family:Arial,Helvetica,sans-serif;margin:16px;background:#f5f5f5'>";
print "<div style='max-width:700px;margin:0 auto'>";
if ($ok) {
    print "<section style='background:#e8f5e9;border:1px solid #a5d6a7;border-radius:8px;padding:16px;margin-bottom:16px'>";
    print "<h2 style='margin-top:0'>Abgemeldet</h2>";
    print "<p>Zugangs-Token, gespeichertes Passwort und lokaler Schl&uuml;ssel wurden gel&ouml;scht. Das Plugin sendet keine Messwerte mehr, bis du dich in den Einstellungen erneut anmeldest.</p>";
    print "</section>";
} else {
    print "<section style='background:#ffebee;border:1px solid #ef9a9a;border-radius:8px;padding:16px;margin-bottom:16px'>";
    print "<h2 style='margin-top:0'>Abmelden fehlgeschlagen</h2>";
    print "<p>" . websec::html_escape($err) . "</p></section>";
}
print "<p><a href='settings.cgi'>Zu den Einstellungen</a> &middot; <a href='index.cgi'>Zur Startseite</a></p>";
print "</div></body></html>";
