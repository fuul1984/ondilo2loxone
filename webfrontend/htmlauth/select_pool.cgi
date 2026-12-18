#!/usr/bin/perl
use strict; use warnings; use utf8;

use lib "/opt/loxberry/bin/plugins/ondilo2loxone";
use CGI;
use config;
use ondilo_api;
use websec;

websec::init_cgi();
my $cgi = CGI->new;
websec::check_cgi_error($cgi);
websec::require_post();   # nur per POST und nur von der eigenen Seite (CSRF-Schutz)

my $pool_id = $cgi->param('pool_id');
$pool_id = '' unless defined $pool_id;

# Die ID wird spaeter Teil eines API-Pfads (/pools/<id>/...): nur rein
# numerische IDs akzeptieren UND nur, wenn Ondilo sie in der eigenen
# Pool-Liste dieses Kontos tatsaechlich meldet.
if (config::valid_pool_id($pool_id)) {
    my $access_token = ondilo_api::get_valid_access_token();
    if ($access_token) {
        my ($pools, $err) = ondilo_api::list_pools($access_token);
        if ($pools && ref($pools) eq 'ARRAY') {
            my ($match) = grep { ref($_) eq 'HASH' && defined $_->{id} && "$_->{id}" eq $pool_id } @$pools;
            if ($match) {
                my $name = (defined $match->{name} && length $match->{name}) ? $match->{name} : "Pool $pool_id";
                $name =~ s/[\x00-\x1F\x7F]//g;
                $name = substr($name, 0, 80);
                my $cfg = config::read_config();
                $cfg->{POOL_ID}   = $pool_id;
                $cfg->{POOL_NAME} = $name;
                eval { config::write_config($cfg); };
            }
        }
    }
}

print $cgi->redirect('index.cgi');
