#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use config;
use auth_store;
use miniservers;
use ondilo_api;
use layout;

binmode STDOUT, ':encoding(UTF-8)';

my $cfg = config::read_config();
if (config::migrate_legacy_defaults($cfg)) {
    eval { config::write_config($cfg); };
}
my $auth = auth_store::load_auth();
my $connected = $auth->{access_token} || $auth->{refresh_token} ? 1 : 0;

my @servers = eval { miniservers::get_servers() };
@servers = () if $@;

# Dynamic sensor discovery: if we're connected and a pool is selected, ask
# Ondilo directly what it currently reports, instead of a fixed list. New
# types get a default config entry (auto-enabled) so nothing has to be
# added manually. Falls back to whatever is already in the config if the
# live call isn't possible (not connected yet, API hiccup, ...).
my %live_values;
my $live_error = '';
if ($connected && $cfg->{POOL_ID}) {
    my $access_token = eval { ondilo_api::get_valid_access_token() };
    if ($access_token) {
        my ($measures, $err) = ondilo_api::last_measures_all($access_token, $cfg->{POOL_ID});
        if ($measures) {
            my $changed = 0;
            for my $m (@$measures) {
                $live_values{ $m->{data_type} } = {
                    value    => $m->{value},
                    is_valid => $m->{is_valid} ? 1 : 0,
                };
                $changed = 1 if config::ensure_sensor_defaults($cfg, $m->{data_type});
            }
            eval { config::write_config($cfg); } if $changed;
        } else {
            $live_error = $err;
        }
    } else {
        $live_error = ondilo_api::last_error();
    }
}

my @sensor_types = layout::sort_types(config::sensor_types_from_config($cfg));

# Beschriftetes Eingabefeld. $attr: weitere Attribute, $hint: Text darunter (fertiges HTML)
sub field {
    my ($label, $name, $type, $value, $attr, $hint) = @_;
    return "<div class='ico-field'><label for='$name'>$label</label><input data-role='none' type='$type' id='$name' name='$name' value='" . layout::text($value) . "'" . ($attr ? " $attr" : "") . ">"
         . ($hint ? "<p class='ico-hint'>$hint</p>" : "") . "</div>";
}
sub switch {
    my ($label, $name, $on, $hidden) = @_;
    return "<label class='ico-switch'><input data-role='none' type='checkbox' name='$name'" . ($on ? " checked" : "") . "><i></i><span" . ($hidden ? " class='ico-sr'" : "") . ">$label</span></label>";
}

layout::start("Ondilo2Loxone - Einstellungen", 'settings');
print "<form method='post' action='save.cgi'>";

# ---- Konto ----
print "<section class='ico-card'><div class='ico-title'><h2>Ondilo-Konto</h2><span class='ico-pill ico-" . ($connected ? 'good' : 'off') . "'>" . ($connected ? 'Verbunden' : 'Nicht verbunden') . "</span></div>";
print "<p class='ico-hint'>Angemeldet als " . layout::text($auth->{email}) . "</p>" if $connected && $auth->{email};
print "<div class='ico-fields'>";
print field('E-Mail', 'email', 'text', $cfg->{ONDILO_EMAIL}, "autocomplete='username' inputmode='email'");
print field('Passwort', 'password', 'password', '', "autocomplete='current-password'", $connected ? 'Leer lassen, um es nicht zu ändern.' : '');
print "</div><details class='ico-more'><summary>Was passiert mit dem Passwort?</summary><p>Das Plugin meldet sich damit bei Ondilo an und erhält ein Zugangs-Token. Für eine automatische Neuanmeldung wird das Passwort auf diesem LoxBerry gespeichert, verschleiert und nur für den Plugin-Benutzer lesbar. Das ist kein starker Schutz, siehe README. Mit „Abmelden“ unten auf dieser Seite löschst du es.</p></details></section>";

# ---- Miniserver und Abruf ----
print "<section class='ico-card'><h2>Miniserver und Abruf</h2><div class='ico-fields'>";
if (@servers) {
    print "<div class='ico-field'><label for='miniserver_no'>Miniserver</label><select data-role='none' id='miniserver_no' name='miniserver_no'><option value=''>Bitte wählen</option>";
    for my $s (@servers) {
        my $sel = (defined $cfg->{MINISERVER_NO} && "$cfg->{MINISERVER_NO}" eq "$s->{no}") ? ' selected' : '';
        print "<option value='" . layout::text($s->{no}) . "'$sel>" . layout::text($s->{name}) . " (" . layout::text($s->{host}) . ")</option>";
    }
    print "</select></div>";
} else {
    print field('IP-Adresse des Miniservers', 'udp_host_manual', 'text', $cfg->{UDP_HOST}, '', 'Im LoxBerry ist kein Miniserver eingerichtet, deshalb hier von Hand.');
}
print field('UDP-Port', 'udp_port', 'number', $cfg->{UDP_PORT} // '7000', "min='1' max='65535'", 'Auf diesem Port in Loxone Config einen virtuellen UDP-Eingang anlegen (Peripherie, Netzwerk-Geräte).');
print field('Werte abrufen alle … Minuten', 'interval', 'number', $cfg->{INTERVAL} // '15', "min='2' max='1440'", 'Mindestens 2, weil Ondilo nur 30 Anfragen pro Stunde erlaubt.');
print field('Werte gelten als veraltet nach … Minuten', 'stale_minutes', 'number', $cfg->{STALE_MINUTES} // '90', "min='0'", '0 schaltet die Prüfung aus. Statt eines veralteten Werts wird der Ersatzwert gesendet.');
print "</div><details class='ico-more'><summary>Wann ist die Prüfung auf veraltete Werte sinnvoll?</summary><p>Sie hilft, wenn das ICO offline ist. Möglicherweise ändert Ondilo den Zeitstempel aber nur, wenn sich der Wert ändert. Ein lange gleicher Wert, zum Beispiel die Batterie, würde dann fälschlich als veraltet gelten. Vergleiche ein paar Tage lang die Angabe „Gemessen“ auf der Startseite: Bleibt sie bei gleichen Werten stehen, trage 0 oder eine deutlich höhere Zahl ein.</p></details></section>";

# ---- Heartbeat ----
print "<section class='ico-card'><div class='ico-title'><h2>Heartbeat</h2>" . switch('Aktiv', 'hb_enabled', ($cfg->{HEARTBEAT_ENABLED} // 'true') eq 'true') . "</div>";
print "<p class='ico-hint'>Ein regelmäßiges Lebenszeichen, damit der Miniserver einen Ausfall erkennt.</p><div class='ico-fields'>";
print field('Senden alle … Sekunden', 'hb_interval', 'number', $cfg->{HEARTBEAT_INTERVAL} // '60', "min='1'");
print field('UDP-Nachricht', 'hb_message', 'text', $cfg->{HEARTBEAT_MESSAGE}, '', 'Die 1 am Ende wird zur 0, wenn Ondilo beim letzten Abruf nicht erreichbar war.');
print "</div></section>";

# ---- Messwerte ----
print "<section class='ico-card' id='messwerte'><h2>Messwerte</h2><p class='ico-hint'>Welche Werte erscheinen, hängt vom ICO ab, zum Beispiel Salzgehalt nur bei Salzwasser.</p>";
if ($live_error) {
    print "<p class='ico-warn'>Aktuelle Werte konnten nicht abgerufen werden (" . layout::text($live_error) . "). Angezeigt werden die zuletzt bekannten Messwerte.</p>";
} elsif (!$connected || !$cfg->{POOL_ID}) {
    print "<p class='ico-warn'>Noch nicht verbunden oder kein Pool ausgewählt. Bis dahin stehen hier die üblichen Messwerte.</p>";
}
print "<div class='ico-sensors'>";
for my $type (@sensor_types) {
    my $on      = ($cfg->{"SENSOR_${type}_ENABLED"} // 'false') eq 'true';
    my $label   = layout::sensor_label($type);
    my $unit    = layout::sensor_unit($type);
    my $message = $cfg->{"SENSOR_${type}_MESSAGE"} // config::default_sensor_message($type);
    my $live    = $live_values{$type};
    my $live_text = !$live ? '' : !$live->{is_valid} ? 'zurzeit ungültig' : layout::number($live->{value}) . (length $unit ? "&nbsp;$unit" : '');

    (my $lox_example = $message) =~ s/%VALUE%/\\v/g;
    $lox_example =~ s/%TYPE%/$type/g;
    my $pool_id_str = $cfg->{POOL_ID} // '';
    $lox_example =~ s/%POOL%/$pool_id_str/g;
    my $pool_name_str = config::normalize_name($cfg->{POOL_NAME});
    $lox_example =~ s/%POOL_NAME%/$pool_name_str/g;

    print "<div class='ico-sensor'>" . switch("$label senden", "sensor_${type}_enabled", $on, 1);
    print "<details><summary><strong>$label</strong><span class='ico-live'>$live_text</span></summary>";
    print field('UDP-Nachricht', "sensor_${type}_message", 'text', $message, "maxlength='200'", "Befehlserkennung in Loxone: <code>" . layout::text($lox_example) . "</code>");
    print "<div class='ico-three'>";
    print field('Kleinster gültiger Wert', "sensor_${type}_min", 'number', $cfg->{"SENSOR_${type}_MIN"} // '', "step='any'");
    print field('Größter gültiger Wert', "sensor_${type}_max", 'number', $cfg->{"SENSOR_${type}_MAX"} // '', "step='any'");
    print field('Ersatzwert', "sensor_${type}_invalid", 'number', config::invalid_value($cfg, $type), "step='any'");
    print "</div></details></div>";
}
print "</div><details class='ico-more'><summary>Platzhalter, Bereich und Ersatzwert</summary>"
    . "<p>In der UDP-Nachricht kannst du <code>%VALUE%</code>, <code>%TYPE%</code>, <code>%POOL%</code> und <code>%POOL_NAME%</code> verwenden.</p>"
    . "<p>Liegt ein Messwert außerhalb des gültigen Bereichs, wird der Ersatzwert gesendet. Beide Grenzen leer lassen schaltet die Prüfung aus. Ein leerer Ersatzwert steht für den Standardwert.</p>"
    . "<p>Der Standard-Ersatzwert liegt knapp neben dem sinnvollen Bereich, zum Beispiel −1, damit Statistiken in Loxone lesbar bleiben. Stelle am Loxone-Eingang die Wertevalidierung auf den erwarteten Bereich, dann verwirft Loxone den Ersatzwert und behält den letzten gültigen Wert.</p></details></section>";

print "<div class='ico-save'><button class='ico-btn ico-main' data-role='none' type='submit'>Speichern &amp; verbinden</button></div></form>";

if ($connected || auth_store::has_password()) {
    print "<section class='ico-card'><h2>Abmelden</h2><p class='ico-hint'>Löscht Zugangs-Token, gespeichertes Passwort und den lokalen Schlüssel von diesem LoxBerry. Danach sendet das Plugin keine Messwerte mehr, bis du dich wieder anmeldest. Empfohlen, bevor du den LoxBerry weitergibst oder das Plugin entfernst.</p>";
    print "<form method='post' action='logout.cgi'><button class='ico-btn ico-danger' data-role='none' type='submit'>Abmelden &amp; Zugangsdaten löschen</button></form></section>";
}

layout::finish();
