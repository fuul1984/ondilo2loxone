package layout;

# Gemeinsamer Rahmen aller Seiten: LoxBerry-Kopf und -Fuss, Navigation,
# Hinweiskaesten und die Formatierung von Texten, Zahlen und Zeiten.
# Das Aussehen steht in webfrontend/htmlauth/ico.css.

use strict;
use warnings;
use utf8;
use POSIX qw(strftime);
use websec;

our $CSS_FILE = "/opt/loxberry/webfrontend/htmlauth/plugins/ondilo2loxone/ico.css";

my $HAVE_LBWEB = eval { require LoxBerry::Web; require LoxBerry::System; 1 };
my $framed = 0;

# Text fuer die HTML-Ausgabe. Werte aus Dateien und Formularen liegen teils
# als UTF-8-Bytes vor und wuerden sonst doppelt kodiert ("SÃ¼d" statt "Süd").
sub text
{
    my ($t) = @_;
    $t = '' unless defined $t;
    utf8::decode($t) unless utf8::is_utf8($t);
    return websec::html_escape($t);
}

# Messwert mit Dezimalkomma
sub number
{
    my ($n) = @_;
    $n = '' unless defined $n;
    $n =~ s/^-/−/;
    $n =~ s/\./,/;
    return text($n);
}

# Zeitpunkt in Ortszeit: "heute, 14:05" oder "23.12.2026, 14:05"
sub when
{
    my ($epoch) = @_;
    return '' unless defined $epoch && $epoch =~ /^\d+$/ && $epoch > 0;
    my @t = localtime($epoch);
    my $today = strftime('%Y%m%d', @t) eq strftime('%Y%m%d', localtime()) ? 1 : 0;
    return strftime($today ? 'heute, %H:%M' : '%d.%m.%Y, %H:%M', @t);
}

# Beginn der Seite. $active: 'index', 'settings' oder ''. $head: Zusaetze fuer <head>.
sub start
{
    my ($title, $active, $head) = @_;
    my $mtime = (stat($CSS_FILE))[9] // 0;   # neuer Name nach jedem Update, sonst zeigt der Browser das alte Aussehen
    my $css = "<link rel='stylesheet' href='ico.css?v=$mtime'>" . ($head // '');
    if ($HAVE_LBWEB) {
        no warnings 'once';
        local $main::htmlhead = $css;
        $framed = eval { LoxBerry::Web::lbheader($title, "", ""); 1 } ? 1 : 0;
    }
    unless ($framed) {
        print "Content-type: text/html; charset=utf-8\n\n";
        print "<!DOCTYPE html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            . "<title>" . text($title) . "</title>$css</head><body>";
    }

    print "<div class='ico'><div class='ico-bar'><nav class='ico-nav' aria-label='Ondilo2Loxone'>";
    for (['index', 'index.cgi', 'Startseite'], ['settings', 'settings.cgi', 'Einstellungen']) {
        my ($id, $href, $label) = @$_;
        print "<a href='$href'" . ($id eq $active ? " aria-current='page'" : "") . ">$label</a>";
    }
    print "</nav><form method='post' action='sync.cgi'><button class='ico-btn' data-role='none' type='submit'>Jetzt synchronisieren</button></form></div>";
}

sub finish
{
    print "</div>";
    return if $framed && eval { LoxBerry::Web::lbfooter(); 1 };
    print "</body></html>";
}

# Hinweiskasten. $kind: 'good', 'warn', 'bad' oder ''. $html ist fertiges HTML.
sub notice
{
    my ($kind, $title, $html) = @_;
    print "<section class='ico-notice" . ($kind ? " ico-$kind" : "") . "'" . ($kind eq 'bad' ? " role='alert'" : "") . "><h2>$title</h2>" . ($html // '') . "</section>";
}

# Bezeichnung und Einheit je Messart. Unbekannte Messarten behalten ihren Namen.
my %SENSORS = (
    temperature => ['Wassertemperatur', '°C'],
    ph          => ['pH-Wert', ''],
    orp         => ['Redox (ORP)', 'mV'],
    salt        => ['Salzgehalt', 'mg/l'],
    tds         => ['TDS', 'ppm'],
    battery     => ['Batterie', '%'],
    rssi        => ['Funk (RSSI)', '%'],
);
sub sensor_label { my ($t) = @_; return $SENSORS{$t} ? $SENSORS{$t}[0] : text($t); }
sub sensor_unit  { my ($t) = @_; return $SENSORS{$t} ? $SENSORS{$t}[1] : ''; }

# Reihenfolge der Anzeige: bekannte Messarten zuerst, der Rest alphabetisch
sub sort_types
{
    my $n = 0;
    my %rank = map { $_ => $n++ } qw(temperature ph orp salt tds battery rssi);
    return sort { ($rank{$a} // 99) <=> ($rank{$b} // 99) || $a cmp $b } @_;
}

1;
