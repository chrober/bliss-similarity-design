# Guidance lifecycle and compatibility audit

**Status:** Initial source inspection, 2026-12-09; incomplete. These are local
checkout observations, not proof of installed or released binaries, runtime
compatibility, or test results. The [first-iteration plan](../superpowers/plans/2026-12-04-generic-guidance-first-iteration.md)
tracks the remaining investigation and implementation.

## Contract and the candidate timing problem

The current [SPI](https://github.com/chrober/bliss-playlist-guidance-spi/blob/8b2a9b4/SPI.md)
describes `describe → prepare → score → close`. `prepare` is job-scoped,
accepts anchors and trusted artifacts/resources, and does not guarantee a
complete candidate inventory. Each `score` receives a bounded candidate batch
and actual context. The defined `eligible-candidate-identities-v1` artifact can
make eligible identities available earlier, but that does not establish that
the future scored shortlist, per-candidate features or provider-specific
identity bindings are available in every host.

## Local host paths

| Component and inspected revision | What source currently shows | Implication |
| --- | --- | --- |
| Lab `07d3dc4`, `BlissMixerLab/GuidanceProviderAdapter.pm` | Its library-signals path receives `tracks`, writes a temporary hash-bound identity artifact for those tracks, obtains provider configuration, then constructs one score request. The similarity path constructs seed anchors and candidates, but obtains provider configuration before constructing the anchor array. | A known Lab pool can be provided to a provider-side preparation hook in the library-signals path; this is not yet a generic guarantee for all providers. Timing and identities differ between the two adapters. |
| Mixer `bac57fb`, `src/guidance.rs` | The native guidance endpoint forwards request anchors at `prepare` and performs one `score` per endpoint request before `close`. | This path is not a long-lived repeated-batch session, despite the broader SPI lifecycle allowing one. A new endpoint/session design must not be assumed necessary before tracing use cases. |
| Shared Perl host `f4242cf`, `Plugins/BlissGuidance/Runtime.pm` | `score_batch` creates a native session and sends `anchors => []` at `prepare`, then sends a score batch. | Anchor-dependent providers cannot assume this particular runtime forwards anchors. This does not describe the separate native mixer or optimizer paths. |
| Better Call Bliss `056edc9`, `BetterCallBliss/RequestBuilder.pm` | `configure_guidance_addons` prepares native provider configurations using a candidate-identity artifact and optional track-identity snapshot before the optimizer runs. | An eligible identity inventory is available to this configuration path, not necessarily the later acoustic shortlist or all provider feature data. |
| Optimizer `5ecde05`, `src/main.rs` and `src/guidance.rs` | After source validation, it starts providers and prepares them with source/history anchors; planners subsequently request bounded, potentially changing shortlists through the retained `GuidanceHost`. | The exact future scoring batches are not available at initial native preparation. Bounded changing batches and context must be considered separately from inventory availability. |

The Lab similarity adapter's configuration timing and the shared Perl
runtime's empty anchors are concrete issues to investigate, not proof that
every Lab provider path is broken. Trace async cleanup and failure behavior
before drawing conclusions about cancellation and resource lifetime.

The two identity artifacts also use different identifiers and scopes in the
inspected paths. Lab's `write_candidate_identity_artifact` builds entries for
the supplied mix tracks using their URLs as `candidate_id` and their Lyrion
URL hashes. Better Call Bliss's `CandidateInventory.pm` builds a reusable
eligible-library index using `bliss-row-<id>` candidate IDs, row IDs, Lyrion
track IDs and available identity metadata. Neither format alone proves a
mapping to an external feature database or contains that database's features.
The optimizer's later shortlists are selected from eligible candidates; their
precise membership and edge contexts are not known to the initial provider
configuration call. Test provider-owned mappings and scope explicitly rather
than treating these two artifacts as interchangeable.

**Candidate-resource hypothesis, not a settled contract:** for a provider
whose feature database can be opened safely as a trusted read-only resource,
prepare a verified provider-owned identity mapping once, then resolve only
the candidates named in each `score` batch. A frozen identity artifact can
assist that mapping without predicting later shortlists; a coherent snapshot
or version guard is still required if the data can change during the session.
This avoids materializing feature projections for the entire eligible library,
but may require an efficient provider-side index and bounded per-batch reads.
It does not cover providers whose data must be assembled in Perl only after
each batch is known. Evaluate batch-scoped preparation for those providers and
compare lifecycle complexity and latency before selecting a contract.

Library Signals currently requires a trusted identity artifact and a frozen
`as_of_unix_seconds`. Its Perl provider can also register a freshness lease
for an exact-credit index; its `exact_credit_real_integration.t` contains
tests for retaining artifacts while a lease exists and removing them after
the final lease. These are useful existing mechanisms and tests to examine,
not a generic guarantee that all hosts and providers manage resources safely.

## Native SPI dependency snapshot

These are pins found in local `Cargo.toml`/`Cargo.lock`; all inspected SPI
revisions identify the protocol as version 2, which alone is not a compatibility
test. The table does not establish the version in any packaged binary.

| Local component | Component revision | Pinned SPI revision |
| --- | --- | --- |
| `bliss-mixer` | `bac57fb` | `773b1a6` |
| `bliss-playlist-optimizer` | `5ecde05` | `3eb3af8` |
| `bliss-guidance-lastfm` | `fc180a2` | `3eb3af8` |
| `bliss-guidance-listenbrainz` | `375962f` | `3eb3af8` |
| `bliss-guidance-library-signals` (local clone `bliss-guidance-playcounts`) | `5ee8e21` | `56260e5` |

The SPI checkout is at `8b2a9b4`. Source/schema diffs between these pins
exist; `56260e5` and `773b1a6` both already define native prepare anchors,
but that alone says nothing about whether a particular host forwards them.
Build an executable field/capability compatibility matrix, including flattened
anchor representation, host endpoint fields and failure semantics, before
claiming a mixed-version combination is supported.

More specifically, the diff from `56260e5` to `773b1a6` adds the separate
native-host request/response envelope and selection-trace types and schemas;
those additions are not the same thing as adding anchors to the existing
provider `prepare` message. Between `773b1a6` and `3eb3af8`, the SPI source
and schemas also change, including log-event support. The diff from `3eb3af8`
to `8b2a9b4` adds policy code. These observations identify test targets, not
guarantees that every combination is compatible.
For `src/lib.rs`, the local diff from `56260e5` to `3eb3af8` contains added
lines and no removed lines. That is a useful source-level observation but does
not establish cross-version behavior: schema validation, runtime negotiation,
host envelopes and provider expectations still need executable fixtures.

A temporary Windows Rust harness compiled the actual pinned crates `56260e5`,
`773b1a6` and `3eb3af8` together offline. Representative `describe`,
`prepare` (including a flattened anchor), `score` (edge context), `close`,
manifest, prepared, scores, closed and error messages decoded and re-encoded
identically in all three. This exercises Serde wire types only, not schemas,
real provider executables, resource lifetimes or deployed versions.

The same harness supplied a manifest whose channel declared an unknown
`future_policy`. All three revisions rejected decoding the entire response
because `HostPolicyKind` is a closed enum. This avoids silently interpreting
an unknown policy, but prevents the desired finer-grained behavior of skipping
only unsupported channels while retaining supported independent channels.
The optimizer's `GuidanceHost::prepare` disables the session after a describe
failure; whether and how to evolve this safely requires contract and host
changes, not merely a new provider descriptor. An unknown policy being ignored
must never accidentally enable it.

The temporary harness is at
`C:\Users\chris\AppData\Local\Temp\guidance-spi-compat-ef9c109a10d243e98b0de309bda20dd7`;
its `cargo run --offline --locked` succeeded on 2026-12-09. It is an
exploratory fixture, not a durable CI conformance suite.

## Initial timeout and cleanup observations

- The Lab library-signals adapter creates a temporary directory and identity
  artifact, then its completion callback unlinks that artifact and attempts to
  remove the directory. It uses a 500 ms requested provider-session budget;
  verify every async timeout and late-callback path before assuming the
  artifact remains present until all users have stopped reading it.
- The shared Perl runtime uses a single deadline for its one-batch session,
  closes its pipes and reaps the child, escalating from TERM to KILL if the
  child is still alive. It does not forward anchors in `prepare`. Its caller's
  artifact cleanup is a separate responsibility.
- The optimizer uses a per-request timeout, disables and kills a child on
  transport timeout or invalid JSON, and its session `Drop` calls `close`,
  killing and waiting for a child that has not exited. This describes the
  native child, not necessarily every artifact or process descendant on job
  cancellation; investigate those separately.
- In the mixer endpoint, after the exchange worker returns, it locks the shared
  child and calls `wait` while holding that lock. The timeout branch must acquire
  the same lock to kill the child. A controlled test reproduced a deadline
  violation when the provider completed the exchange but remained alive; see
  local checks below. The locking explains the observed delay, but this test
  does not demonstrate a production incident or behavior on every platform.
- Better Call Bliss contains explicit cancellation and scan-snapshot cleanup
  paths in `Jobs.pm` and `CandidateInventory.pm`. Their existence alone does
  not prove cleanup of every guidance resource or descendant process; trace
  those ownership boundaries and test cancellation separately.

## Outstanding verification

- Trace all host modes, provider configuration calls, artifact and child-process
  ownership through completion, timeout, cancellation and crash; check whether
  temporary resources outlive asynchronous users.
- Compare the actual pinned schemas, serialization defaults and capabilities;
  run cross-version fixtures against real host and provider binaries.
- Evaluate identity artifact versus provider-owned read-only data versus
  batch-scoped preparation with actual resource, concurrency and latency needs.
- Examine the Essentia research sources and test its passive path where
  feasible; do not treat a neutral shadow response as production scoring.
- Establish released-output baselines, candidate/anchor cohort fixtures and a
  real repeated-score lifecycle test.

## Local checks

- `bliss-playlist-guidance-spi` `8b2a9b4`: `cargo test --locked --offline`
  passed 17 unit tests and 4 signal-family tests on Windows. These are current
  SPI checkout tests, not cross-version interoperability tests.
- `bliss-mixer` `bac57fb`: `cargo test --locked --offline
  guidance::tests::native_host_forwards_source_anchors_to_provider_prepare`
  passed one existing test on Windows; it checks native forwarding to
  `prepare`, not an end-to-end Lyrion session. The compiler reported a future
  incompatibility warning for `net2`.
- A separate temporary clone of `bliss-mixer` `bac57fb` added one Windows-only
  test using its existing JSONL fixture, followed by a five-second provider
  sleep after the `closed` response. With a 1,500 ms deadline the call returned
  a timeout after 5,664 ms; its assertion that the call finish within three
  seconds failed. The test did not touch the main checkout or the Pi. The
  temporary test source is at
  `C:\Users\chris\AppData\Local\Temp\bliss-guidance-audit-109f00c5018f4169b0a2187ef69f1245\src\guidance.rs`;
  it is ephemeral and is not the committed regression test described below.
- Follow-up: `bliss-mixer` branch `fix/guidance-provider-deadline`, commit
  `eb0abd4`, contains the fix and a portable regression test. The complete
  Windows local suite passed (24 tests), and both the Ubuntu and Windows jobs
  of GitHub Actions run `48276815427` passed. This branch is not merged,
  released or deployed; exercise real integration before claiming broader
  verification.
- On Windows, an isolated Rust harness imported the real optimizer
  `src/guidance.rs` from `5ecde05` and launched the locally built Library
  Signals native provider from `5ee8e21`. The optimizer host used its pinned
  SPI `3eb3af8`; the provider used `56260e5`. With synthetic, read-only
  `tracks_persistent` SQLite data, a SHA-256-bound eligible-identity artifact,
  and two anchors, one session prepared successfully and scored three changing
  batches: two known candidates yielded signals, a missing candidate yielded
  none, and diagnostics reported three score batches. After dropping the host,
  the harness removed its synthetic SQLite and JSON files successfully.
  `cargo run --offline` exited successfully. This imports the actual guidance
  module but is not the full optimizer executable, Lyrion, Lab, cancellation,
  a measured performance test, or a real Essentia session. The temporary
  harness is at `C:\Users\chris\AppData\Local\Temp\guidance-real-session-fae3b0a56b2d41778dd7f361f6539978`;
  it is not a committed or CI regression test.
- A separate isolated Windows harness imported the real mixer `src/guidance.rs`
  from branch `fix/guidance-provider-deadline` at `eb0abd4` and launched the
  same locally built Library Signals provider. The mixer host used SPI
  `773b1a6`, and the provider used `56260e5`. With a synthetic hash-bound
  identity artifact, read-only SQLite data, two anchors and one batch, the
  session returned `valid=true`, four signals for the two known candidates,
  no signal for the missing candidate and a selection trace. The synthetic
  files were removed after the session. `cargo run --offline` passed. This
  imports the actual guidance module, not the complete mixer HTTP endpoint,
  Lab, Lyrion, an installed binary, cancellation or Essentia. The ephemeral
  harness is at `C:\Users\chris\AppData\Local\Temp\guidance-mixer-session-d5a719dc7e234257b2dca5711f6bc5e9`.

## Bounded-score checkpoint (2026-12-18)

The earlier revision-specific observations remain historical. On the
`feature/guidance-spi-v3` branches:

- SPI `2c22d85` lets providers declare `max_candidates_per_score` and require
  `bounded_score_batches_v1`; hosts without that capability cannot activate the
  affected channel.
- Mixer `3f6997b` splits a score cohort within one prepared session. Mixer
  `e1c46f5` additionally retains bounded per-batch diagnostics, reports omitted
  records and preserves log-event order. Its Windows suite passed 30 tests;
  two real-provider tests were skipped because their binaries were unavailable.
- Optimizer `1c9c56f` applies the negotiated limit independently to edge and
  global passes in one session. Synthetic provider-process tests cover boundary
  sizes through 401 candidates, duplicate identities, invalid or failed later
  batches, and reader reaping. Its Windows `cargo test --locked`, format and
  Clippy checks passed; two real-provider tests were skipped. GitHub CI and a
  live Lyrion/Essentia integration test are separate verification gates.

Neither host's synthetic coverage proves real Essentia operation, global
deadline behavior for several batches, or lease reconciliation after an
unconfirmed reader exit or host restart. Preserve those as open work.

Follow-up verification: the Windows ignored real-provider tests for Library
Signals passed locally for both optimizer `1c9c56f` and mixer `e1c46f5`; those
tests do not exercise a provider-declared batching limit. The optimizer's GitHub
CI run `50258282818` passed for `1c9c56f`.

Essentia's separate Lab large-cohort CI job `152729286351` returned HTTP 413
for a 401-candidate request before a native response. Mixer `b059a22` raises
only the guidance endpoint's JSON envelope limit to 2 MiB. Its local test
accepts a 401-candidate request with a real synthetic snapshot reader, verifies
reader reaping, and rejects an over-limit envelope without starting the reader.
That local test is not a rerun of Essentia's composed test. Mixer CI run
`50258802693` for `e1c46f5` failed on Windows when an existing provider test
exceeded its deadline. The same test failed again in run `50259486415`;
`4e4395b` increases only that protocol fixture's test allowance, leaving native
deadlines and the separate deadline-enforcement test unchanged. Mixer CI run
`50285157675` passed on both Windows and Linux at `4e4395b`.

## Failure isolation checkpoint (2026-12-21)

The following checks cover the current SPIv3 feature branches, not released
plugins or a full live restart/cancellation test:

- Better Call Bliss `665cd27` tests independent leases for multiple providers
  and concurrent jobs, partial reader proof, snapshot retention, and reloading
  failed/cancelled protected history under count, age and size pressure. Its
  [CI run](https://github.com/chrober/lms-better-call-bliss/actions/runs/50741357751)
  passed. The history test creates a new history object; it does not restart
  Lyrion or prove that a real child survived a restart.
- Lab `5c29798` tests concurrent player isolation, provider exceptions and
  cleanup when no mixer port exists. In that last case no HTTP request can
  start, so the held lease is settled with local `not_started` proof. A failed
  HTTP transport still retains the lease. Its [CI run](https://github.com/chrober/lms-blissmixer-lab/actions/runs/50741776785)
  passed; the change has not been deployed for live verification.
- Optimizer `217d155` runs two real synthetic-provider processes: one fails,
  returns a malformed later batch, or times out; the other retains its 201
  contributions. Both readers are reaped. Its [CI run](https://github.com/chrober/bliss-playlist-optimizer/actions/runs/50741197759)
  passed.

After an unconfirmed reader at server restart, Better Call Bliss retains the
protected history rather than inferring that the reader exited. Automatic
reconciliation and safe release of those retained leases remains open; the
tests above establish conservative retention, not restart recovery.

Lab's generic selection path at `5c29798` still explicitly excludes Last.fm,
ListenBrainz and Library Signals in favor of their established paths. It also
accepts only bounded-influence policies for generic providers. Migrating those
providers and supporting the existing target-share policy generically remain
separate implementation work; passing parity and failure checks does not make
the current host fully provider-neutral.
