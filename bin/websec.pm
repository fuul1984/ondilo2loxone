package websec;

# Gemeinsame Sicherheits-Helfer fuer die CGI-Skripte (ab v1.1.1):
#   - html_escape()      : maskiert auch das Apostroph (alle Formulare nutzen value='...')
#   - init_cgi()         : begrenzt die Groesse von POST-Anfragen, verbietet Uploads
#   - require_post()     : CSRF-Schutz fuer alle Aktionen, die etwas aendern
#
# Hintergrund CSRF: Der Browser sendet die gespeicherte LoxBerry-Anmeldung
# (HTTP Basic Auth) automatisch auch bei Anfragen mit, die von einer fremden
# Webseite ausgeloest werden. Deshalb darf eine aendernde Aktion nur per POST
# kommen UND muss von der eigenen Seite (gleicher Host) stammen. Der Browser
# setzt dafuer bei POST-Anfragen den "Origin"-Header; fremde Seiten koennen
# ihn nicht faelschen.

use strict;
use warnings;

sub html_escape
{
    my ($text) = @_;
    $text = '' unless defined $text;
    $text =~ s/&/&amp;/g;
    $text =~ s/</&lt;/g;
    $text =~ s/>/&gt;/g;
    $text =~ s/"/&quot;/g;
    $text =~ s/'/&#39;/g;
    return $text;
}

# Muss VOR CGI->new aufgerufen werden.
sub init_cgi
{
    require CGI;
    no warnings 'once';
    $CGI::POST_MAX        = 256 * 1024;   # 256 KB reichen fuer alle Formulare
    $CGI::DISABLE_UPLOADS = 1;
    return 1;
}

# Abbruch, falls CGI.pm die Anfrage abgelehnt hat (z. B. POST zu gross).
sub check_cgi_error
{
    my ($cgi) = @_;
    my $e = $cgi->cgi_error;
    _deny('413 Payload Too Large', 'Anfrage zu gross oder fehlerhaft.') if $e;
    return 1;
}

# "host:port" / "[::1]:80" -> "host" (kleingeschrieben)
sub _host_only
{
    my ($hostport) = @_;
    return undef unless defined $hostport && length $hostport;
    my $h = lc $hostport;
    $h =~ s/\s+//g;
    $h =~ s/:\d+\z//;
    return length($h) ? $h : undef;
}

# Host aus einer URL (Origin/Referer) extrahieren.
sub _url_host
{
    my ($url) = @_;
    return undef unless defined $url;
    return undef unless $url =~ m{\Ahttps?://([^/?#\s]+)}i;
    my $authority = $1;
    $authority =~ s/\A[^@]*@//;   # evtl. user@ entfernen
    return _host_only($authority);
}

# Gibt 1 zurueck, wenn die Anfrage von der eigenen Seite stammt.
sub same_origin
{
    my @own;
    push @own, _host_only($ENV{HTTP_HOST});
    # hinter einem Reverse-Proxy ist der urspruengliche Host oft hier:
    if (defined $ENV{HTTP_X_FORWARDED_HOST}) {
        my ($first) = split /\s*,\s*/, $ENV{HTTP_X_FORWARDED_HOST};
        push @own, _host_only($first);
    }
    @own = grep { defined } @own;
    return 0 unless @own;

    my $origin  = $ENV{HTTP_ORIGIN};
    my $referer = $ENV{HTTP_REFERER};

    my $src_host;
    if (defined $origin && length $origin && lc($origin) ne 'null') {
        $src_host = _url_host($origin);
    } elsif (defined $origin && lc($origin) eq 'null') {
        return 0;   # z. B. Anfrage aus sandboxed iframe / data:-URL
    } elsif (defined $referer && length $referer) {
        $src_host = _url_host($referer);
    }
    return 0 unless defined $src_host;

    return (grep { $_ eq $src_host } @own) ? 1 : 0;
}

sub _deny
{
    my ($status, $text) = @_;
    print "Status: $status\r\n";
    print "Content-Type: text/plain; charset=utf-8\r\n";
    print "Cache-Control: no-store\r\n\r\n";
    print "$text\n";
    exit 0;
}

# Bricht mit 405/403 ab, wenn die Anfrage nicht per POST von der eigenen
# Seite kommt. Rueckgabe 1 = in Ordnung.
sub require_post
{
    my $method = uc($ENV{REQUEST_METHOD} // '');
    _deny('405 Method Not Allowed', 'Diese Aktion ist nur per Formular (POST) moeglich.')
        unless $method eq 'POST';
    _deny('403 Forbidden',
          'Anfrage abgelehnt (Herkunft nicht pruefbar). Bitte die Seite im Plugin '
        . 'neu laden und die Aktion dort erneut ausloesen.')
        unless same_origin();
    return 1;
}

1;
