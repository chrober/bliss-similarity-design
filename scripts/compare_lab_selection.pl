#!/usr/bin/env perl
# Controlled selection comparison. Pass a Lab source checkout and an upstream
# CandidateSelection.pm. Uses Lab's contract-test stubs, not a running server.
use strict;
use warnings;
use FindBin;
use JSON::PP;
BEGIN { $INC{'DBI.pm'} = __FILE__; }
my ($root, $candidate_selection) = @ARGV;
die "usage: $0 LAB_ROOT CANDIDATE_SELECTION_PM\n" unless $root && $candidate_selection;
$FindBin::Bin = "$root/tests";
open my $fh, '<', "$root/tests/plugin_contract.t" or die $!;
local $/;
my $source = <$fh>;
close $fh;
$source =~ s/\buse Test::More;\s*//;
$source =~ s/(require Plugins::BlissMixerLab::Plugin;).*/$1/s or die 'bootstrap not found';
eval $source;
die $@ if $@;
{
    no warnings 'redefine';
    do $candidate_selection or die $@ || $!;
}
my @tracks = (TestTrack->new('a', 9, 'Alpha', 'One'),
              TestTrack->new('b', 1, 'Beta', 'Two'),
              TestTrack->new('c', 4, 'Gamma', 'Three'),
              TestTrack->new('d', 0, 'Delta', 'Four'));
my $profile = Plugins::BlissMixerLab::ListenBrainzSelection::prepare(\@tracks,
    {valid => 1, artist_candidates => {b => 1}, track_candidates => {c => 0.9}},
    {artist_strategy => 'bounded_influence', artist_level => 80, track_guidance => 75});
my $local = {active => 1, by_url => {a => {combined_weight => 0.5},
    b => {combined_weight => 2}, c => {combined_weight => 0.8}, d => {combined_weight => 1.4}}};
my %cases;
for my $name (qw(disabled playcount listenbrainz lastfm combined)) {
    my $random = sub { 0.5 };
    my $playcount = $name eq 'playcount' ? -70 : 0;
    my $artists = $name eq 'lastfm' ? {beta => 1} : undef;
    my $artist_influence = $name eq 'lastfm' ? 80 : 0;
    $cases{$name} = Plugins::BlissMixerLab::Plugin::_selectWeightedCandidates(
        \@tracks, 2, $playcount, $artists, 0, $random, undef, 0, 'fixture',
        $name eq 'combined' ? $local : undef, $artist_influence,
        $name eq 'combined' ? 1 : 0,
        ($name eq 'listenbrainz' || $name eq 'combined') ? $profile : undef);
}
print JSON::PP->new->canonical->encode(\%cases), "\n";
