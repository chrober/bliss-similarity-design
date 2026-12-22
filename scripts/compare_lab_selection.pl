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
my $target_profile = Plugins::BlissMixerLab::ListenBrainzSelection::prepare(\@tracks,
    {valid => 1, artist_candidates => {b => 1}},
    {artist_strategy => 'target_share', artist_level => 75});
my $generic_target = Plugins::BlissMixerLab::GenericGuidanceSelection->can('profile')
    ? Plugins::BlissMixerLab::GenericGuidanceSelection::profile('fixture', [qw(a b c d)],
        [{channel=>'related', policy=>'target_share', weight=>0.75, target_percent=>75}],
        {valid=>1, v3_signals=>[{candidate_id=>'b', channel=>'related', scope=>'global', score=>1, confidence=>1}]})
    : undef;
my $generic_listenbrainz = Plugins::BlissMixerLab::GenericGuidanceSelection->can('profile')
    ? Plugins::BlissMixerLab::GenericGuidanceSelection::profile('fixture', [qw(a b c d)], [
        {channel=>'artist', policy=>'bounded_influence', weight=>0.8,
            signal_interpretation=>'positive_presence', confidence_handling=>'ignore', combination=>'independent'},
        {channel=>'track', policy=>'bounded_influence', weight=>0.75,
            signal_interpretation=>'positive_score', confidence_handling=>'ignore', combination=>'independent'},
    ], {valid=>1, v3_signals=>[
        {candidate_id=>'b', channel=>'artist', scope=>'global', score=>1, confidence=>1},
        {candidate_id=>'c', channel=>'track', scope=>'global', score=>0.9, confidence=>1},
    ]}) : undef;
my $local = {active => 1, by_url => {a => {combined_weight => 0.5},
    b => {combined_weight => 2}, c => {combined_weight => 0.8}, d => {combined_weight => 1.4}}};
my %cases;
for my $name (qw(disabled playcount listenbrainz listenbrainz_target lastfm combined generic_target generic_listenbrainz)) {
    next if $name eq 'generic_target' && !$generic_target;
    next if $name eq 'generic_listenbrainz' && !$generic_listenbrainz;
    my $random = sub { 0.5 };
    my $playcount = $name eq 'playcount' ? -70 : 0;
    my $artists = $name eq 'lastfm' ? {beta => 1} : undef;
    my $artist_influence = $name eq 'lastfm' ? 80 : 0;
    $cases{$name} = Plugins::BlissMixerLab::Plugin::_selectWeightedCandidates(
        \@tracks, 2, $playcount, $artists, 0, $random, undef, 0, 'fixture',
        $name eq 'combined' ? $local : undef, $artist_influence,
        $name eq 'combined' ? 1 : 0,
        ($name eq 'listenbrainz' || $name eq 'combined') ? $profile
            : $name eq 'listenbrainz_target' ? $target_profile : undef,
        $name eq 'generic_target' ? [$generic_target]
            : $name eq 'generic_listenbrainz' ? [$generic_listenbrainz] : undef);
}
print JSON::PP->new->canonical->encode(\%cases), "\n";
