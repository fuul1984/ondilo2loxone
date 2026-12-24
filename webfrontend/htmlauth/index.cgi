#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use config;
use version;
use layout;
use JSON qw(decode_json);

binmode STDOUT, ':encoding(UTF-8)';

sub read_status {
    my $file = "/opt/loxberry/data/plugins/ondilo2loxone/status.cfg";
    my %kv;
    return \%kv unless -f $file;
    open(my $fh, '<', $file) or return \%kv;
    while (my $line = <$fh>) {
        chomp $line;
        $kv{$1} = $2 if $line =~ /^([^=]+)=(.*)$/;
    }
    close $fh;
    return \%kv;
}

sub read_debug {
    my $file = "/opt/loxberry/data/plugins/ondilo2loxone/last_run.json";
    return undef unless -f $file;
    open(my $fh, '<', $file) or return undef;
    local $/;
    my $raw = <$fh>;
    close $fh;
    my $data;
    eval { $data = decode_json($raw // ''); };
    return (ref($data) eq 'HASH') ? $data : undef;
}

my $plugin_version = version::plugin_version();
my $cfg    = config::read_config();
my $status = read_status();
my $debug  = read_debug();

my $enabled   = ($cfg->{PLUGIN_ENABLED} // 'true') eq 'true';
my $connected = $status->{ONDILO_CONNECTED} ? 1 : 0;
my $state     = $status->{STATUS} // 'UNKNOWN';

my %received = map { $_->{type} => $_ } grep { ref($_) eq 'HASH' && config::valid_type($_->{type}) } @{ ($debug && $debug->{received}) || [] };
my @sent     = grep { ref($_) eq 'HASH' } @{ ($debug && $debug->{sent}) || [] };
my %sent     = map { ($_->{label} // '') => $_ } @sent;

# Was mit einem Messwert im letzten Lauf passiert ist: (Farbe, Text)
sub sensor_state {
    my ($r) = @_;
    my $type = $r->{type};
    my $s = $sent{"Sensor $type"};
    if (!$s) {
        return ('bad', 'Von Ondilo als ungültig gemeldet' . (length($r->{exclusion} // '') ? ' (' . layout::text($r->{exclusion}) . ')' : '') . ', nicht gesendet') unless $r->{is_valid};
        return ('off', 'Wird nicht gesendet');
    }
    return ('bad', 'Senden fehlgeschlagen') unless $s->{ok};
    # Entscheidung des letzten Laufs, nicht aus den aktuellen Einstellungen
    # nachgerechnet: Min/Max können sich seither geändert haben. In Dateien
    # älterer Versionen fehlt "replaced", bekannt ist dort nur "stale".
    my $why = $s->{replaced} // ($r->{stale} ? 'stale' : '');
    return ('warn', 'Veraltet, Ersatzwert gesendet') if $why eq 'stale';
    return ('warn', 'Kein Wert, Ersatzwert gesendet') if $why eq 'missing';
    return ('warn', 'Außerhalb des Bereichs, Ersatzwert gesendet') if $why eq 'range';
    return ('good', 'Gesendet');
}

sub measured_at {
    my ($r) = @_;
    return layout::when(config::parse_value_time($r->{value_time}));
}

# Lage des Werts im eingestellten Bereich (Min/Max aus den Einstellungen)
sub range_bar {
    my ($r) = @_;
    my ($min, $max, $v) = ($cfg->{"SENSOR_$r->{type}_MIN"}, $cfg->{"SENSOR_$r->{type}_MAX"}, $r->{value});
    for ($min, $max, $v) { return '' unless defined $_ && /^-?\d+(?:\.\d+)?$/; }
    return '' unless $max > $min;
    my $pos = ($v - $min) / ($max - $min) * 100;
    my $out = $pos < 0 || $pos > 100;
    $pos = $pos < 0 ? 0 : $pos > 100 ? 100 : $pos;
    return "<div class='ico-range" . ($out ? " ico-out" : "") . "'><i style='left:" . sprintf('%.1f', $pos) . "%'></i></div>"
         . "<div class='ico-ends'><span>" . layout::number($min) . "</span><span>" . layout::number($max) . "</span></div>";
}

layout::start("Ondilo2Loxone", 'index');

# ---- Becken: Wassertemperatur und Zustand ----
my $temp    = $received{temperature};
my $problem = $state eq 'ERROR' || !$enabled;
my ($pill, $pill_text) = !$enabled        ? ('off', 'Plugin deaktiviert')
                       : $state eq 'ERROR' ? ('bad', 'Störung')
                       : $state eq 'OK'    ? ('good', 'Verbunden')
                       :                     ('off', 'Noch keine Synchronisation');
my $pool_name = length($cfg->{POOL_NAME} // '') ? layout::text($cfg->{POOL_NAME}) : 'Ondilo ICO';

print "<section class='ico-pool" . ($problem || !$temp ? " ico-still" : "") . "'>";
print "<div class='ico-air'><h1>$pool_name</h1><span class='ico-pill ico-$pill'>$pill_text</span></div>";
print <<'SVG';
<div class='ico-water' aria-hidden='true'></div>
<svg class='ico-buoy' viewBox='0 0 160 230' aria-hidden='true'>
  <path class='ico-probe' d='M52 84h56v74q0 22-14 30v22q0 8-14 8t-14-8v-22q-14-8-14-30z'/>
  <path class='ico-probe-line' d='M52 112h56M66 188h28M74 200v14M86 200v14'/>
  <path class='ico-float' d='M8 76q0 26 72 26t72-26q0-14-28-18-6-40-44-40T36 58Q8 62 8 76z'/>
  <path class='ico-shade' d='M8 76q0 26 72 26t72-26q-10 14-72 14T8 76z'/>
  <path class='ico-seam' d='M36 58q44 10 88 0'/>
  <circle class='ico-light' cx='80' cy='40' r='6'/>
</svg>
SVG
print "<div class='ico-deep'>";
if ($temp) {
    my ($kind, $text) = sensor_state($temp);
    my $at = measured_at($temp);
    print "<p class='ico-name'>Wassertemperatur</p><p class='ico-temp'>" . (defined $temp->{value} ? layout::number($temp->{value}) : '–') . "<small>&nbsp;°C</small></p>";
    print "<p>" . join('<br>', grep { length } ($at ? "Gemessen $at" : ''), ($kind eq 'good' ? '' : $text)) . "</p>";
} elsif (!length($cfg->{ONDILO_EMAIL} // '')) {
    print "<p class='ico-lead'>Mit dem Ondilo-Konto verbinden</p><p>Danach erscheinen hier die Messwerte deines ICO.</p><p><a class='ico-btn ico-light-btn' href='settings.cgi'>Einstellungen öffnen</a></p>";
} else {
    print "<p class='ico-lead'>Keine aktuellen Messwerte</p><p>Beim letzten Abruf kamen keine Werte von Ondilo.</p>";
}
print "</div></section>";

layout::notice('bad', 'Störung beim letzten Lauf', "<p>" . layout::text($status->{MESSAGE} // 'Unbekannter Fehler') . "</p>")
    if $state eq 'ERROR' && $enabled;

# ---- Uebrige Messwerte ----
my @tiles = grep { $_ ne 'temperature' } layout::sort_types(keys %received);
if (@tiles) {
    print "<section class='ico-tiles' aria-label='Messwerte'>";
    for my $type (@tiles) {
        my $r = $received{$type};
        my ($kind, $text) = sensor_state($r);
        my $at = measured_at($r);
        my $unit = layout::sensor_unit($type);
        print "<div class='ico-tile" . ($kind eq 'off' ? " ico-idle" : "") . "'><h2>" . layout::sensor_label($type) . "</h2>";
        print "<p class='ico-value'>" . (defined $r->{value} ? layout::number($r->{value}) : '–') . (length $unit ? "<small>&nbsp;$unit</small>" : "") . "</p>";
        print range_bar($r);
        print "<p class='ico-state ico-$kind'>$text</p>" . ($at ? "<p class='ico-hint'>Gemessen $at</p>" : "") . "</div>";
    }
    print "</section><p class='ico-hint ico-under'>Der Balken zeigt, wo der Wert im eingestellten Bereich liegt. Bereiche und Auswahl änderst du in den <a href='settings.cgi#messwerte'>Einstellungen</a>.</p>";
}

# ---- Verbindung ----
sub row { my ($k, $v) = @_; return "<div><dt>$k</dt><dd>$v</dd></div>"; }
my $ms = length($cfg->{UDP_HOST} // '')
    ? layout::text(length($cfg->{MINISERVER_NAME} // '') ? $cfg->{MINISERVER_NAME} : 'Miniserver') . " <span class='ico-hint'>" . layout::text("$cfg->{UDP_HOST}:" . ($cfg->{UDP_PORT} // '')) . "</span>"
    : "nicht ausgewählt";
print "<section class='ico-card'><h2>Verbindung</h2><dl class='ico-facts'>";
print row('Ondilo-Konto', length($cfg->{ONDILO_EMAIL} // '') ? layout::text($cfg->{ONDILO_EMAIL}) . ($connected ? '' : " <span class='ico-hint'>zuletzt nicht erreichbar</span>") : 'nicht verbunden');
print row('Miniserver', $ms);
print row('Abruf', 'alle ' . layout::text($cfg->{INTERVAL} // '15') . ' Minuten');
print row('Letzter Lauf', layout::when($status->{LAST_RUN_EPOCH}) || layout::text($status->{LAST_RUN} // 'noch keiner'));
print row('Letzte erfolgreiche Übertragung', layout::when($status->{LAST_SUCCESS_EPOCH}) || layout::text($status->{LAST_SUCCESS} // 'noch keine'));
print row('Meldung', layout::text($status->{MESSAGE})) if length($status->{MESSAGE} // '') && !($state eq 'ERROR' && $enabled);
print row('Version', layout::text($plugin_version));
print "</dl>";
print "<form method='post' action='toggle.cgi'><input type='hidden' name='action' value='" . ($enabled ? 'disable' : 'enable') . "'>"
    . "<button class='ico-btn" . ($enabled ? "" : " ico-main") . "' data-role='none' type='submit'>" . ($enabled ? 'Plugin deaktivieren' : 'Plugin aktivieren') . "</button></form></section>";

# ---- Gesendete Telegramme ----
if ($debug) {
    my $failed = grep { !$_->{ok} } @sent;
    my $sum = @sent ? scalar(@sent) . (@sent == 1 ? ' Telegramm' : ' Telegramme') . ($failed ? ", $failed fehlgeschlagen" : '') : 'keine Telegramme';
    print "<details class='ico-card'" . ($failed ? " open" : "") . "><summary><h2>An den Miniserver gesendet</h2><span class='ico-hint'>$sum</span></summary>";
    my $run = join(', ', grep { length } layout::when($debug->{run_epoch}) || layout::text($debug->{run_time}), defined $debug->{duration} ? "Dauer " . layout::text($debug->{duration}) . " s" : '');
    print "<p class='ico-hint'>Letzter Abruf: $run</p>" if length $run;
    if (@sent) {
        print "<div class='ico-scroll'><table><thead><tr><th>Wert</th><th>UDP-Nachricht</th><th>Ziel</th><th>Ergebnis</th></tr></thead><tbody>";
        for my $s (@sent) {
            my $label = $s->{label} // '';
            $label = $label =~ /^Sensor (\w+)$/ ? layout::sensor_label($1) : layout::text($label);
            print "<tr><td>$label</td><td><code>" . layout::text($s->{message}) . "</code></td><td>" . layout::text($s->{target}) . "</td><td class='ico-" . ($s->{ok} ? 'good' : 'bad') . "'>" . layout::text($s->{result}) . "</td></tr>";
        }
        print "</tbody></table></div>";
    } else {
        print "<p>In diesem Lauf wurde nichts gesendet." . (length($debug->{note} // '') ? " Grund: " . layout::text($debug->{note}) : "") . "</p>";
    }
    print "</details>";
}

layout::finish();
