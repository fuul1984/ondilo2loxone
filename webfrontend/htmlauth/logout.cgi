#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use config;
use auth_store;
use websec;
use layout;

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

layout::start("Ondilo2Loxone - Abmelden", '');
if ($ok) {
    layout::notice('good', 'Abgemeldet', "<p>Zugangs-Token, gespeichertes Passwort und lokaler Schlüssel sind gelöscht. Das Plugin sendet keine Messwerte mehr, bis du dich in den Einstellungen wieder anmeldest.</p>");
} else {
    layout::notice('bad', 'Abmelden fehlgeschlagen', "<p>" . layout::text($err) . "</p>");
}
print "<p class='ico-links'><a class='ico-btn' href='settings.cgi'>Zu den Einstellungen</a><a class='ico-btn' href='index.cgi'>Zur Startseite</a></p>";
layout::finish();
