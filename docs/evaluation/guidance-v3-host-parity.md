# Guidance v3: host parity verification

This is a work-in-progress record for the existing Lab and Better Call Bliss
hosts and their Last.fm, ListenBrainz and Library Signals providers. Passing
individual checks here does not establish full end-to-end release parity.

## Released-format regression checks

On 2026-12-20, Lab's `feature/guidance-spi-v3` commit `af8baac` added exact
selection-log and combined-provider summary fixtures captured by executing the
released `main` implementation (`fa650bd`, Lab 0.11.10). The four existing
selection-formatting helpers were also checked to be source-identical between
that baseline and the feature branch. The Lab
[validation workflow](https://github.com/chrober/lms-blissmixer-lab/actions/runs/50595570027)
passed, including its Perl regression suite.

Better Call Bliss commit `afeba1e` added a full preview-result log fixture
captured by executing released `main` (`652f857`, Better Call Bliss 0.22.22). Its
[CI run](https://github.com/chrober/lms-better-call-bliss/actions/runs/50595803199)
passed. The log fixture covers a result with Last.fm artist and play-count
contributions; it is not an exhaustive comparison of all result types.

Commit `448c356` fixes a separate presentation regression: if a provider's
explanation or channel label lacks a translation, retain the readable existing
rationale or label rather than replacing it with an internal identifier.
Localized provider-owned explanations remain supported.

At ListenBrainz Lyrion provider commit `dea54f2`, the 14 Perl contract tests,
two JavaScript settings tests and six Python packaging tests also passed
locally. Its release workflow contains these tests but does not run on ordinary
feature-branch pushes. Library Signals' provider
[test workflow](https://github.com/chrober/lms-guidance-library-signals/actions/runs/50459260942)
passed at `fc8b938`. These tests do not replace a real native-provider lookup.
The current native host commits also passed their respective suites:
[optimizer `0a13d9c`](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/50345905991)
and [mixer `057b1ee`](https://github.com/chrober/bliss-mixer/actions/runs/50345728366).

## Existing Pi evidence

Read-only inspection on 2026-12-20 found:

- Preview `preview-1797681553-webs5tmba` completed on 2026-12-19, with all
  three providers returning and having signals accepted. Its eight additions
  included Last.fm, ListenBrainz artist and Library Signals contributions.
- A Lab DSTM request on 2026-12-20 used the Christmas virtual library and
  reported Library Signals and ListenBrainz artist guidance. Its log used the
  established source-labelled selection format.
- Several earlier Lab requests logged failed ListenBrainz similar-track
  lookups while continuing to mix. The warning-level messages do not establish
  their cause; they do not prove track-guidance parity.

On 2026-12-20 the Better Call Bliss reporting fix was deployed and Lyrion was
restarted with user approval. The deployed module's hash matched `448c356`;
all ten `guidance_reporting.t` assertions passed against that installed module.
The Lab `Plugin.pm` matched feature commit `af8baac`.

A read-only destination preview (`preview-1797752482-0002`) used the Christmas
inventory, two intermediate tracks and repeat windows of artist 5, album 10
and track 100. Both intermediate Bliss row IDs were present in its frozen
inventory. It prepared SPIv3 Library Signals and ListenBrainz; Last.fm was
disabled for this job. A second preview completed after restart using the
effective non-Christmas virtual library.

With separate user approval, the actual queue-end Bliss me there action
(`preview-1797752766-0002`) completed and appended one intermediate and the
destination to Wohnzimmer. All 73 pre-existing queue entries stayed in order,
and the player stayed stopped. Its intermediate was in the frozen Christmas
inventory and did not occur in the captured track history. Its nearest prior
same-album track was 11 positions away, outside the album window of 10; the
recent five-track artist window also had no matching artist. Both enabled
providers prepared successfully; the selected intermediate carried Library
Signals contributions. These are representative examples, not exhaustive
proof for every repeat-window edge case.

The Pi's SPIv3 mixer endpoint was also tested with a copied, fresh ListenBrainz
cache and two actual local recordings: Blues Traveler's *Christmas* and
Jonny Lang's *Santa Claus Is Back in Town*. The provider returned an edge
track-similarity signal of 0.5 and the native selection trace recorded a 0.375
contribution at 75% influence. Passing that response through the installed Lab
adapter and selector produced the expected 2.371374 multiplier. This isolated
check did not select or play the tracks and did not modify the live cache.
In a separately approved live Wohnzimmer DSTM test on 2026-12-20 at 09:13,
the candidate library was Christmas and Lab selected two tracks from a pool
of 20. The pool contained three ListenBrainz artist matches but no track
matches, so the test did not verify selection of a track-supported candidate.
Playback was started with the reported player volume at zero and was stopped
after the test; a later inspection found a different queue and volume, whose
origin was not established.
Both host settings pages returned HTTP 200 and contained all three provider
sections; interactive save/reset behavior was not retested in the browser.
Shared host commit `5d2bdfe` adds executable tests of the actual shared
control script's enable/disable, edit and inherited-reset event handlers with
a minimal DOM. All ten shared-host Perl test files and the new Node test
passed locally. Host parity tests verify that both hosts ship the reviewed
shared script. These checks do not replace browser-level save/reload testing.

Some warning-level ListenBrainz track-lookup failures correspond to tracks
without recording MBIDs in the Lyrion database. The released provider also
requires these MBIDs before making a track request. Separately, structured
diagnostics for the first route preview recorded 13 lookup failures because
the provider's preparation deadline was exceeded; successful signals from the
same provider were still accepted. The released optimizer also prepares
providers with both source tracks and history tracks, and the ListenBrainz
acquisition and HTTP code is unchanged relative to its released main branch.
This points to an existing workload/deadline limitation, but is not a timed
v2-versus-v3 comparison on real network traffic. A subsequent isolated Pi
test compared the official released ListenBrainz SPIv2 binary (`v0.1.0`,
SHA-256 `4cd00b01b6e4a9ada2ffbd9636ff8e13ae22aa21d7f94e909874162633a5eb29`)
with the installed SPIv3 binary. Both received the same 12 artist anchors,
two concurrent requests and an 800 ms deadline against a local test server
delaying each response by 300 ms. Each completed in 813 ms, attempted 12
lookups and reported eight deadline failures. Each used a separate empty
temporary graph; no production provider data was changed. This controlled
result supports treating the observed deadline limitation separately from the
SPIv3 migration; it is not a real-world performance benchmark.

## Still to verify

- Compare representative selection and score behavior, provider settings,
  disabled providers and hard constraints with released hosts; log fixtures
  alone do not prove equivalent decisions.
- Consider improving ListenBrainz preparation deadlines separately; the
  controlled comparison above reproduced the same limitation under SPIv2 and
  SPIv3, but did not compare real-network throughput.
- Exercise a live Lab DSTM selection where a ListenBrainz track-matched
  candidate is chosen. The isolated real-data adapter check above proves the
  signal and multiplier but does not prove that particular queue outcome.
- Repeat interactive browser save/reset checks and additional settings,
  disabled-provider and route cases as appropriate for the release gate.

## Additional parity review, 2026-12-20

- Against released Lab `fa650bd`, the feature branch at `7786317` retains
  byte-identical `_getMixData`, `_candidateSelectionSummaryDetails` and
  `_selectionLogLines` function bodies after line-ending normalization. The
  library policy, candidate-library snapshot and repeat-identity snapshot
  modules are also unchanged. This is a source comparison, not a proof of
  identical end-to-end decisions or unchanged behavior in their dependencies.
- Lab's [CI run](https://github.com/chrober/lms-blissmixer-lab/actions/runs/50659713624)
  passed at `7786317`. Its regression tests include disabled generic guidance
  remaining neutral and performing no job-context preparation, and an
  unsupported or failed ListenBrainz signal remaining neutral.
- The optimizer's [CI run](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/50345905991)
  passed at `0a13d9c`. Its test output explicitly confirms the frozen
  Bliss-only and guidance-policy fixture, disabled-host neutrality, and an
  anchored-path case where guidance breaks an acoustic tie without admitting
  candidates outside the supplied pool. These are controlled feature-branch
  tests, not a same-input execution comparison against the released optimizer.
- The released optimizer `5ecde05` also passed its [CI run](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/46116957159).
  The released and v3 commits have identical test bodies for disabled-host
  neutrality and the anchored-path candidate-admission example; both CI logs
  report those tests passing. Their frozen guidance fixture is identical and
  both CI logs report the frozen-fixture test passing. This compares those
  controlled cases across versions, not full playlist results or live
  provider behavior.
- The user confirmed the settings pages work. A live Lab DSTM run after a
  player-library switch retried without seed-genre filtering and selected
  Christmas-library tracks. An earlier failure before the restart remains
  unexplained; the transition tracker is in-memory and is reset at restart.
- Recent Kitchen mixes exercised ListenBrainz artist guidance but reported
  zero track matches. The isolated real-data score and multiplier above remain
  the available track-guidance evidence; a live selected track match is rare
  and has not been observed.

## Direct native optimizer comparison

On 2026-12-20 the released Windows optimizer `v0.2.10` (SHA-256
`5f11f777a86be8ccf4f5031fa9f2ac9935e00ba4dab58c39a63ccb76c7781291`)
and the Windows SPIv3 artifact from [workflow 50459121777](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/50459121777)
at `0a13d9c` (SHA-256
`183fbe8fd2f668c9e0596f5c8e4e52d57658faa43255d854e8042b416ea2010b`)
were run locally against the same versioned synthetic optimizer fixtures.
Both artifact hashes matched their supplied SHA-256 files.

[`compare_optimizer_guidance_parity.py`](../../scripts/compare_optimizer_guidance_parity.py)
repeats these checks with caller-supplied binaries and optimizer checkout:

- With guidance disabled, route scoring, automatic preview, feasible and
  infeasible exact-count previews, and a multi-track preserve-order case yielded
  identical JSON output across versions.
- With guidance enabled, an independent deterministic fixture provider sent
  equivalent positive and negative signals through SPIv2 to the released
  optimizer and SPIv3 to the feature optimizer. Automatic and exact-count
  previews accepted 42 signals in three batches each; output matched apart from
  the request hash and the v3-only reader-lifecycle field. Both outputs had the
  same final sequence, unique-membership and original-subsequence proofs,
  scoring, decisions and selected positive guidance contribution. The check
  independently resolves every returned track against the read-only synthetic
  database and verifies the requested track, artist and album repeat windows.

These are synthetic native optimizer comparisons, not full host-plugin or
real-provider parity tests, and they do not prove every repeat-window edge
case. The earlier real Pi checks remain separate evidence.

## Direct Lab selection comparison

On 2026-12-21, an isolated Pi test loaded Lab's released `fa650bd` and SPIv3
`7786317` source separately, using each revision's contract-test LMS stubs and
the same installed Bliss Mixer `CandidateSelection.pm` (SHA-256
`3e0299d91e035cd444819944240a17a6c856b3a3a59f121525264446a688b8ca`).
[`compare_lab_selection.pl`](../../scripts/compare_lab_selection.pl) supplied
the same four synthetic, already-admitted candidates and a fixed random value.

Both versions selected identical URLs in all five cases: disabled guidance
`a,b`; play count `b,d`; ListenBrainz artist and track `b,c`; Last.fm artist
`b,a`; and combined synthetic library-signal and ListenBrainz weights `b,c`.
The comparison used actual Lab selection functions and upstream weighted
sampling; it did not run provider acquisition, the native mixer, a live queue,
or a full virtual-library/repeat-filter scenario. No running player, library
database or installed plugin was modified by this test.

## Lab generic policy handoff

Lab's SPIv3 branch `6ba525f` carries its frozen selected channels from
provider preparation through to the native host, rather than reconstructing
them from provider settings. An explicitly empty selection stays empty;
existing paths without an explicit selection keep their previous behavior.

On 2026-12-21, an isolated Lab contract test on the Pi used the running native
mixer and a synthetic third-party process. With the resolved setting at 90%
and the selected policy at 25%, the provider reported receiving 25%. Restoring
the previous handoff made that test fail with 90%; the fixed handoff passed
all 293 contract checks. The test did not modify installed plugins or player
queues. Lab CI also passed for the implementation commit. The extra
native-provider regression is in Lab commit `a0e6a2c`.

That test verifies policy transport, not generic target-share selection or full
provider-neutral migration. Lab still uses its existing dedicated paths for
the three current providers.

A separate exploratory target-share observation test exposed another boundary:
the then-tested native mixer advertised only `bounded_influence` during v3
negotiation. A provider offering `target_share` was therefore not negotiated
as active; a deliberately simple fixture that nevertheless returned a signal
was rejected as an invalid score response.

Subsequent feature-branch changes implement observation-only negotiation:
native mixer `71fa3d0` and `21cb3bb` permit target-share policy only for an
explicit observation request with zero weights; Lab `85af83e` requests that
mode and retains the provider's raw signal without adding selection weights or
expanding the pool. Native tests include a real synthetic subprocess reading a
generation-checked snapshot and reporting a reaped reader. Lab's 298-test
contract suite passed in an isolated Pi copy with the real-mixer fixture
skipped, and its CI passed.

A subsequent isolated Pi test used Lab `602580d`, a synthetic provider, and
the ARM64 mixer built from `21cb3bb` in [workflow 50820810692](https://github.com/chrober/bliss-mixer/actions/runs/50820810692).
The binary's SHA-256 was
`98a815e0b2692434772eb909e47a324bb95369ec52030c4eeace8fe21c2f83d9`.
All 300 contract checks passed, including a real target-share observation
whose result appeared in debug output without entering selection. The same
case failed against the older installed mixer. The test used a separate port
and synthetic database; the installed mixer and player queues were untouched.
The tested observation changes were not deployed or released.

Lab `a764343` extracts the existing ListenBrainz ranked-pool target-share
calibration into a provider-neutral helper, with tests for the calculated
weight, neutral cases and the 100% limit. ListenBrainz now uses the helper;
its focused tests and the isolated Pi contract suite passed.

Lab `0e84d4e` and `cda0569` and native mixer `3f185c0` subsequently add
active generic target-share selection for one target at a time. Conflicting
active targets are disabled with a warning while bounded guidance and passive
observations remain usable. Native scoring reports target-share evidence
without treating it as a bounded contribution; Lab applies the pool-dependent
calibration. Joint multi-target semantics remain future work.

On 2026-12-21, an isolated Pi test used the ARM64 binary from [workflow
50831710111](https://github.com/chrober/bliss-mixer/actions/runs/50831710111)
at `3f185c0`, SHA-256
`4fe5f8dbe172e211b3aa3876dd39a6e94836944c180d70dc6feeb6df539565bf`, Lab
`cda0569` and a synthetic provider. All 312 contract checks passed, including
active and passive target-share cases; the active case failed with the earlier
native mixer. A separate controlled test using the real upstream candidate
selector chose the same tracks for generic and existing ListenBrainz target
profiles. These tests did not modify installed plugins or player queues. The
changes are not deployed or released; existing providers still have dedicated
Lab paths.

## ListenBrainz migration preparation

Lab `4864081` and `19a5050` add host-side scoring options needed to reproduce
the existing ListenBrainz behavior: treating a positive artist score as a
match, retaining the positive track score, and combining their weights
independently. The legacy adapter ignores the confidence field; matching that
behavior requires an explicit option, while the generic default still applies
confidence. These options are internal to Lab's scoring context and do not
change the native wire policy. Unknown values for these options neutralize
the affected channel rather than being guessed.

Focused tests compare the old and generic calculated weight, and an isolated
Pi test using the real upstream selector produced the same `b,c` selection
for both paths. Lab's contract suite and CI passed. This is a synthetic
comparison, not a live mix or complete log-format comparison. Lab `c0d406b`
resolves optional scoring interpretation fields from a generic provider
control separately from the native wire policy; the isolated Pi contract
suite passed.

On 2026-12-22, ListenBrainz provider `bdeea10` declared the artist and track
scoring semantics; shared host `09983c0` validates those declarations, and Lab
`45ebcaf` bundles the same discovery validation. Provider-kit `457028a`
documents the experimental fields and limits host-support claims. Lab
`5e85639` retains scoring details and the target-share multiplier in generic
contribution traces without changing log output. Focused provider, shared-host,
generic-selection and runner tests passed locally; the cross-repository test
accepted the actual three provider descriptors in both host discovery paths.
Lab `484deb9` and `19a26d5` also retain and compare the individual artist,
track and target-share multipliers against the existing ListenBrainz path.
Lab CI passed at `5e85639`; CI for `19a26d5` was requested separately. These
commits have not been deployed or released.

ListenBrainz still uses its dedicated Lab path. Before switching it, preserve
the existing settings and full log bodies, and address the generic runner's
two-second end-to-end deadline: ListenBrainz configures a five-second direct
request deadline, so live acquisition cannot be assumed to complete within the
generic host's budget. Cached results may still complete within that budget.
