#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use config;
use auth_store;
use ondilo_api;
use miniservers;
use udp;
use logger;
use websec;
use layout;

binmode STDOUT, ':encoding(UTF-8)';

sub trim { my ($s) = @_; $s //= ''; $s =~ s/^\s+|\s+$//g; return $s; }

websec::init_cgi();
my $cgi = CGI->new;
websec::check_cgi_error($cgi);
websec::require_post();   # nur per POST und nur von der eigenen Seite (CSRF-Schutz)
my $cfg = config::read_config();
my @errors;

my $email    = trim(scalar $cgi->param('email'));
my $password = scalar($cgi->param('password')) // '';
if (length $email && !config::valid_email($email)) {
    push @errors, 'Die E-Mail-Adresse ist ungueltig.';
} else {
    $cfg->{ONDILO_EMAIL} = $email;
}
if (length($password) > 256) {
    push @errors, 'Das Passwort ist zu lang (max. 256 Zeichen).';
    $password = '';
}

my $msno = trim(scalar $cgi->param('miniserver_no'));
my $manual_host = trim(scalar $cgi->param('udp_host_manual'));

if (length $msno) {
    my @servers = eval { miniservers::get_servers() };
    my ($match) = grep { "$_->{no}" eq $msno } @servers;
    if ($match) {
        $cfg->{MINISERVER_NO}   = $match->{no};
        $cfg->{MINISERVER_NAME} = $match->{name};
        $cfg->{UDP_HOST}        = $match->{host};
    } else {
        push @errors, 'Bitte einen gueltigen Miniserver auswaehlen.';
    }
} elsif (length $manual_host) {
    if (!config::valid_target_ipv4($manual_host)) {
        push @errors, 'Die manuell eingetragene Miniserver-IP ist ungueltig (gueltige IPv4-Adresse, keine Loopback-/Multicast-Adresse).';
    } else {
        $cfg->{UDP_HOST} = $manual_host;
        $cfg->{MINISERVER_NO} = '';
        $cfg->{MINISERVER_NAME} = 'manuell';
    }
} else {
    push @errors, 'Bitte einen Miniserver auswaehlen oder eine IP eintragen.';
}

my $port = trim(scalar $cgi->param('udp_port'));
if ($port !~ /^\d+$/ || $port < 1 || $port > 65535) {
    push @errors, 'Der UDP-Port muss zwischen 1 und 65535 liegen.';
} else {
    $cfg->{UDP_PORT} = $port;
}

my $interval = trim(scalar $cgi->param('interval'));
if ($interval !~ /^\d+$/ || $interval < 2 || $interval > 1440) {
    push @errors, 'Das Abfrageintervall muss zwischen 2 und 1440 Minuten liegen (Ondilo begrenzt Anfragen auf 30/Stunde).';
} else {
    $cfg->{INTERVAL} = $interval;
}

my $stale_minutes = trim(scalar $cgi->param('stale_minutes'));
if ($stale_minutes !~ /^\d{1,6}$/) {
    push @errors, 'Der Aktualitaets-Schwellwert muss eine Zahl (Minuten, max. 999999) sein, 0 = Pruefung deaktiviert.';
} else {
    $cfg->{STALE_MINUTES} = $stale_minutes;
}

$cfg->{HEARTBEAT_ENABLED} = defined($cgi->param('hb_enabled')) ? 'true' : 'false';
my $hb_interval = trim(scalar $cgi->param('hb_interval'));
if ($hb_interval !~ /^\d{1,6}$/ || $hb_interval < 1 || $hb_interval > 86400) {
    push @errors, 'Das Heartbeat-Intervall muss zwischen 1 und 86400 Sekunden liegen.';
} else {
    $cfg->{HEARTBEAT_INTERVAL} = $hb_interval;
}
$cfg->{HEARTBEAT_MESSAGE} = udp::sanitize_message(scalar $cgi->param('hb_message'));

for my $type (config::sensor_types_from_config($cfg)) {
    $cfg->{"SENSOR_${type}_ENABLED"} = defined($cgi->param("sensor_${type}_enabled")) ? 'true' : 'false';
    my $msg = $cgi->param("sensor_${type}_message");
    if (defined $msg && length $msg) {
        $msg =~ s/[\x00-\x1F\x7F]//g;
        $msg = substr($msg, 0, 200);
        $cfg->{"SENSOR_${type}_MESSAGE"} = $msg;
    }

    my $min_raw = trim(scalar $cgi->param("sensor_${type}_min"));
    my $max_raw = trim(scalar $cgi->param("sensor_${type}_max"));
    my $is_num  = qr/^-?\d+(\.\d+)?$/;

    if (!length($min_raw) && !length($max_raw)) {
        # Both empty -> plausibility check explicitly disabled for this type.
        $cfg->{"SENSOR_${type}_MIN"} = '';
        $cfg->{"SENSOR_${type}_MAX"} = '';
    } elsif ($min_raw =~ $is_num && $max_raw =~ $is_num && $min_raw <= $max_raw) {
        $cfg->{"SENSOR_${type}_MIN"} = $min_raw;
        $cfg->{"SENSOR_${type}_MAX"} = $max_raw;
    } else {
        push @errors, "Plausibler Bereich fuer '$type' ist ungueltig (Min/Max muessen Zahlen sein, Min <= Max, oder beide leer lassen).";
    }

    # Replacement value sent instead of an implausible/missing/stale reading.
    # Empty -> fall back to the built-in default for this sensor type.
    my $inv_raw = trim(scalar $cgi->param("sensor_${type}_invalid"));
    if (!length($inv_raw)) {
        $cfg->{"SENSOR_${type}_INVALID"} = '';
    } elsif ($inv_raw =~ $is_num && length($inv_raw) <= 12) {
        $cfg->{"SENSOR_${type}_INVALID"} = $inv_raw;
    } else {
        push @errors, "Ersatzwert fuer '$type' ist ungueltig (muss eine Zahl sein, oder leer lassen fuer den Standardwert).";
    }
}

my $login_attempted = 0;
my $login_ok = 0;
my $login_error = '';
my @pools;

if (!@errors) {
    eval { config::write_config($cfg); };
    if ($@) {
        push @errors, "Speichern der Konfiguration fehlgeschlagen: $@";
    }
}

if (!@errors && length $password) {
    $login_attempted = 1;
    my $data = ondilo_api::login_with_password($email, $password);
    if ($data) {
        $login_ok = 1;
        eval {
            auth_store::store_token(
                email         => $email,
                access_token  => $data->{access_token},
                refresh_token => $data->{refresh_token},
                expires_at    => $data->{expires_at},
            );
            auth_store::store_password($password);
        };
        push @errors, "Anmeldung erfolgreich, aber Speichern fehlgeschlagen: $@" if $@;
    } else {
        $login_error = ondilo_api::last_error();
        push @errors, "Ondilo-Anmeldung fehlgeschlagen: $login_error";
    }
}

# If we now have a usable access token (freshly logged in, or already
# connected from before), try to fetch/refresh the pool list.
if (!@errors) {
    my $access_token = ondilo_api::get_valid_access_token();
    if ($access_token) {
        my ($pool_data, $perr) = ondilo_api::list_pools($access_token);
        if ($pool_data && ref($pool_data) eq 'ARRAY') {
            @pools = @$pool_data;
            @pools = grep { ref($_) eq 'HASH' && config::valid_pool_id($_->{id}) } @pools;
            if (@pools == 1) {
                $cfg->{POOL_ID}   = $pools[0]{id};
                $cfg->{POOL_NAME} = $pools[0]{name} // "Pool $pools[0]{id}";
                eval { config::write_config($cfg); };
            }
        }
    }
}

layout::start("Ondilo2Loxone - Einstellungen gespeichert", 'settings');

if (@errors) {
    layout::notice('bad', 'Nicht alles wurde übernommen', "<ul>" . join('', map { "<li>" . layout::text($_) . "</li>" } @errors) . "</ul>");
} else {
    layout::notice('good', 'Gespeichert', "<p>Die Einstellungen sind übernommen." . ($login_attempted && $login_ok ? " Die Anmeldung bei Ondilo war erfolgreich." : "") . "</p>");
}

if (@pools > 1) {
    print "<section class='ico-card'><h2>Pool oder Spa auswählen</h2><form class='ico-inline' method='post' action='select_pool.cgi'>";
    print "<label class='ico-sr' for='pool_id'>Pool oder Spa</label><select data-role='none' id='pool_id' name='pool_id'>";
    for my $p (@pools) {
        my $sel = (defined $cfg->{POOL_ID} && "$cfg->{POOL_ID}" eq "$p->{id}") ? ' selected' : '';
        print "<option value='" . layout::text($p->{id}) . "'$sel>" . layout::text($p->{name} // "Pool $p->{id}") . "</option>";
    }
    print "</select><button class='ico-btn ico-main' data-role='none' type='submit'>Auswählen</button></form></section>";
}

print "<p class='ico-links'><a class='ico-btn' href='settings.cgi'>Zurück zu den Einstellungen</a><a class='ico-btn' href='index.cgi'>Zur Startseite</a></p>";
layout::finish();
