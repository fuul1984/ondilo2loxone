package logger;

use strict;
use warnings;

use POSIX qw(strftime);
use File::Path qw(make_path);
use Fcntl qw(O_WRONLY O_APPEND O_CREAT O_TRUNC);

our $LOG_DIR  = "/opt/loxberry/log/plugins/ondilo2loxone";
our $LOG_FILE = "$LOG_DIR/ondilo2loxone.log";

our $MAX_LOG_SIZE = 1024 * 1024; # 1 MB
# Nur auf der Konsole ausgeben, wenn wirklich ein Terminal haengt (manueller
# Aufruf per SSH). In CGI-Skripten ist STDOUT die HTTP-Antwort: Logzeilen
# wuerden dort VOR dem HTTP-Header landen (kaputte Seite, Fremdinhalte aus
# Fehlermeldungen im Browser). Ab v1.1.1 daher standardmaessig aus.
our $CONSOLE      = (-t STDOUT) ? 1 : 0;
our $DEBUG        = 0;

sub set_debug { my ($enabled) = @_; $DEBUG = $enabled ? 1 : 0; }

sub info    { _write("INFO",    shift); }
sub warning { _write("WARNING", shift); }
sub error   { _write("ERROR",   shift); }
sub debug   { return unless $DEBUG; _write("DEBUG", shift); }

sub _write
{
    my ($level, $text) = @_;
    $text //= "";
    $text =~ s/\r//g;
    $text =~ s/\n/ /g;

    _prepare_log_directory();
    _rotate_log_if_needed();

    my $timestamp = strftime("%Y-%m-%d %H:%M:%S", localtime());
    my $line = sprintf("%s %-7s %s\n", $timestamp, $level, $text);

    print $line if $CONSOLE;

    # Logdatei: Rechte 0640 schon beim Anlegen.
    if (sysopen(my $fh, $LOG_FILE, O_WRONLY | O_APPEND | O_CREAT, 0640)) {
        print $fh $line;
        close($fh);
    }
}

sub _prepare_log_directory
{
    return if -d $LOG_DIR;
    eval { make_path($LOG_DIR, { mode => 0750 }); };
}

sub _rotate_log_if_needed
{
    return unless -f $LOG_FILE;

    my @stat = stat($LOG_FILE);
    my $mtime = $stat[9];
    my $today   = strftime("%Y-%m-%d", localtime());
    my $log_day = defined $mtime ? strftime("%Y-%m-%d", localtime($mtime)) : $today;

    my $size_exceeded = (-s $LOG_FILE > $MAX_LOG_SIZE);
    my $day_changed   = ($log_day ne $today);

    return unless $size_exceeded || $day_changed;

    unlink($LOG_FILE);
    if (sysopen(my $fh, $LOG_FILE, O_WRONLY | O_CREAT | O_TRUNC, 0640)) {
        my $timestamp = strftime("%Y-%m-%d %H:%M:%S", localtime());
        my $reason = $size_exceeded ? "Groesse > 1 MB" : "taeglicher Rollover";
        print $fh "$timestamp INFO    Logdatei automatisch zurueckgesetzt ($reason)\n";
        close($fh);
    }
}

1;
