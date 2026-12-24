#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use Fcntl qw(:flock O_WRONLY O_CREAT O_EXCL);
use File::Path qw(make_path);
use websec;
use layout;

binmode STDOUT, ':encoding(UTF-8)';

websec::init_cgi();
my $cgi = CGI->new;
websec::check_cgi_error($cgi);
websec::require_post();   # nur per POST und nur von der eigenen Seite (CSRF-Schutz)

my $SCHEDULER   = "/opt/loxberry/bin/plugins/ondilo2loxone/ondilo_scheduler.pl";
my $DATA_DIR    = "/opt/loxberry/data/plugins/ondilo2loxone";
my $STATUS_FILE = "$DATA_DIR/status.cfg";
my $LOCK_FILE   = "$DATA_DIR/scheduler.lock";

# Mindestabstand zwischen zwei manuellen Synchronisationen. Ondilo erlaubt nur
# ca. 30 Anfragen pro Stunde - ohne diese Sperre koennte schon ein einziger
# Dauerklick (oder eine fremde Seite) das Limit aufbrauchen.
my $COOLDOWN = 120;

my $started = 0;
my $message = '';

# Normalerweise legt postinstall.sh das Verzeichnis an; hier nur als Absicherung.
make_path($DATA_DIR, { mode => 0750 }) unless -d $DATA_DIR;

# Scheduler-Lock NICHT blockierend: laeuft gerade ein Abruf, wird nichts
# veraendert (Status-Datei gehoert dann dem Scheduler).
my $lock_fh;
if (!sysopen($lock_fh, $LOCK_FILE, O_WRONLY | O_CREAT, 0600)) {
    $message = 'Synchronisation konnte nicht gestartet werden (Lock-Datei nicht zugreifbar).';
}
elsif (!flock($lock_fh, LOCK_EX | LOCK_NB)) {
    close $lock_fh;
    $message = 'Ein Abruf laeuft gerade bereits - bitte kurz warten.';
}
else {
    my $now = time();
    my @lines;
    my $last_manual = 0;
    if (-f $STATUS_FILE && open(my $fh, '<', $STATUS_FILE)) {
        while (my $l = <$fh>) {
            $last_manual = $1 if $l =~ /^LAST_MANUAL_SYNC_EPOCH=(\d+)\s*$/;
            push @lines, $l unless $l =~ /^(?:LAST_POLL_EPOCH|LAST_MANUAL_SYNC_EPOCH)=/;
        }
        close $fh;
    }

    if ($now - $last_manual < $COOLDOWN) {
        $message = 'Die letzte manuelle Synchronisation war vor weniger als '
                 . int($COOLDOWN / 60) . ' Minuten - bitte kurz warten (Ondilo-Anfragelimit).';
    }
    else {
        # Beim naechsten Scheduler-Lauf sofort abfragen, unabhaengig vom Intervall.
        my $tmp = "$STATUS_FILE.tmp.$$";
        unlink($tmp);
        my $out;
        if (sysopen($out, $tmp, O_WRONLY | O_CREAT | O_EXCL, 0600)) {
            print {$out} @lines;
            print {$out} "LAST_POLL_EPOCH=0\n";
            print {$out} "LAST_MANUAL_SYNC_EPOCH=$now\n";
            close $out;
            if (rename($tmp, $STATUS_FILE)) {
                $started = 1;
            } else {
                unlink($tmp);
                $message = 'Statusdatei konnte nicht aktualisiert werden.';
            }
        } else {
            $message = 'Statusdatei konnte nicht geschrieben werden.';
        }
    }
    flock($lock_fh, LOCK_UN);
    close $lock_fh;
}

# Run the scheduler as a detached background process instead of waiting for
# it here: an Ondilo re-login can take several sequential HTTP requests
# (login page, form POST, redirects, token exchange), which can easily
# exceed LoxBerry's own web server request timeout - if that happens, the
# web server kills this CGI itself and returns a bare 500. Returning
# immediately avoids that; the result becomes visible on the status page a
# few seconds later. (Das Lock oben ist vor dem fork wieder freigegeben.)
if ($started) {
    my $pid = fork();
    if (defined $pid && $pid == 0) {
        close STDIN;  open(STDIN,  '<', '/dev/null');
        close STDOUT; open(STDOUT, '>', '/dev/null');
        close STDERR; open(STDERR, '>', '/dev/null');
        POSIX::setsid() if eval { require POSIX; 1 };
        exec('/usr/bin/perl', $SCHEDULER) or exit(1);
    }
    # parent: do not wait - page renders immediately.
}

layout::start("Ondilo2Loxone - Synchronisation", '', "<meta http-equiv='refresh' content='4;url=index.cgi'>");
if ($started) {
    layout::notice('', 'Synchronisation gestartet', "<p>Die Abfrage läuft im Hintergrund. In wenigen Sekunden erscheint das Ergebnis auf der Startseite.</p>");
} else {
    layout::notice('warn', 'Keine neue Synchronisation gestartet', "<p>" . layout::text($message) . "</p>");
}
print "<p class='ico-links'><a class='ico-btn' href='index.cgi'>Jetzt zur Startseite</a></p>";
layout::finish();
