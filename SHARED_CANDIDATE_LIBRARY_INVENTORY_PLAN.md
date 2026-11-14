# Shared candidate-library inventory plan

Status: implementation in progress on local development branches. The shared
component, both host integrations, on-demand cache, low-priority post-scan
refresh and package checks have isolated Pi test coverage. A read-only run
against real Pi databases took 19.15 seconds to build and 7.87 seconds on a
cache hit after reducing repeated hashing. After adding overlapping-root
checks, another run took 26.40 seconds cold and 12.53 seconds warm. These are
single measurements under uncontrolled conditions, not end-to-end results.
The Better Call Bliss integration still constructs its own
membership on a cold identity build and retains its identity/audit artifacts.
After each host has verified a scope in the current server process, an unchanged
repeat request can reuse it without another membership scan, while checking
database observers and artifact integrity. First use after a restart or in the
other host still reads membership and fingerprints source databases. The
cross-host and restart no-rescan warm-path goal,
installed-host and real-player tests, portability, retention and release remain
open. Nothing has been deployed or released from this work.

Review-driven safeguards now cover stale queue/provider results, foreground
worker shutdown, same-connection database changes, concurrent publication and
overlapping-root aliases. Collisions absent from Bliss no longer block a build,
but when a Bliss-relative identity maps to two distinct local tracks the
experimental builder still fails closed, even for an unrelated library scope.
This limitation must be resolved before release. Excluding only ambiguous candidate rows is not sufficient on
its own: ambiguous source-track identities must also be detected so that artist
repeat-window enforcement cannot silently use the wrong artist. The host's
warm-cache validation now delegates missing identity-index repairs to its worker
rather than rebuilding the index on the Lyrion event loop; an isolated Pi
regression test covers this case.

Better Call Bliss now binds its reusable artist-identity snapshot and host cache
key to the Lyrion database fingerprint as well as Bliss identity, scan and roots.
Isolated tests cover same-scan artist changes, same- and cross-scope invalidation,
and unchanged cross-scope reuse. Snapshots omitting colliding local identities
are marked incomplete and are not reused to build another scope. This remains
development work: live verification, performance under frequent library writes,
and a source-safe policy for collisions that are present in Bliss are still open.

## Goal and scope

Replace duplicate Lyrion virtual-library membership and Bliss track-matching work in Better Call Bliss and Bliss Mixer Lab with one independently usable, host-neutral component: `Plugins::BlissLibrary::CandidateInventory`, maintained in a dedicated `lms-bliss-library` repository and bundled by both hosts. Either host must work without the other being installed or enabled.

**Validation gate:** Lab's observed transient `408` and retry behavior are deferred separately at the user's request. Contract and cache work may proceed, but do not claim end-to-end reliability until real-player selection, queue-preserving failure behavior and responsiveness are verified. Shared-cache work does not itself transfer a Material browser's selected library to a player. Material browser selection, player library and Better Call Bliss's explicitly selected candidate library remain separate concepts.

## Current starting point

- Better Call Bliss builds and caches a Bliss-row inventory from local Lyrion tracks, virtual-library membership and `bliss.db`. It validates cached artifacts against scan, database, roots and a library-membership checksum, and can rebuild in a worker.
- Lab currently builds a temporary JSON list of local member paths for each restricted DSTM request. The native mixer maps these paths back to Bliss rows. Creation is synchronous, and the full Pi test took roughly 16 seconds under its test conditions.
- The hosts use different artifact formats and lifetimes. Neither host currently exposes a neutral candidate-inventory service for the other to rely on. Their separate track/artist identity snapshots address related but distinct requirements.

## Architecture and behavior

The common component owns library membership acquisition, Lyrion-to-Bliss identity mapping, immutable inventory publication, validation, cache lifecycle and background refresh. Hosts own effective-library selection, source and seed semantics, queue/playlist actions, genre/repeat rules, guidance, logging format and user interaction.

- Capture the exact requested library ID once per operation. A named virtual library restricts newly generated candidates; it does not invalidate existing seeds, queue items, or playlist anchors outside that library. Treat unrestricted scope explicitly, rather than interpreting an unknown or invalid selected library as unrestricted.
- Publish a versioned inventory containing eligible Bliss row IDs and metadata binding those IDs to the exact Bliss database identity, Lyrion library/membership, scan and media roots. Preserve a documented local-path/track-identity mapping for cases where stable Bliss row IDs cannot be trusted. Define compatibility and validation precisely before integrating either host.
- Keep separate artifacts for candidate membership and richer track/artist identities. Reuse shared source data where safe, without making either artifact's lifecycle implicitly govern the other.
- Place shared cache data in a neutral Lyrion cache directory. Build only when a host requests a scope; do not prebuild all available virtual libraries. Support simultaneous readers and coordinate builders across both hosts and worker processes. Write temporary outputs and publish atomically; never expose partial results.
- Build or refresh off the Lyrion event loop with bounded CPU and memory, and provide completion/error callbacks. An in-flight operation keeps its immutable snapshot even when a newer one is published. Specify safe retention and cleanup so a snapshot is not removed while a consumer may still need it.
- Invalidate on changes to the actual selected-library membership, Lyrion scan/database identity, media roots, Bliss database identity or format version. A cache hit must not be accepted solely because the number of tracks is unchanged. Invalid or corrupt artifacts are rejected and rebuilt; do not silently fall back to an unrestricted library.
- After a completed Lyrion library update, mark relevant existing snapshots stale and refresh previously requested scopes in the background. Coalesce repeated events and refresh requests; do not create caches for never-requested libraries. Failed refreshes must remain observable and retryable. A request must not use a snapshot known to be stale as if it were current.
- Make automatic post-scan refresh a shared server-wide policy, not two contradictory host settings. Decide where that policy is configured before exposing a UI; initially avoid introducing a mandatory additional Lyrion plugin.
- Bundle pinned compatible versions of the module in both hosts. Since Lyrion loads both into one Perl process, define one namespace owner, supported contract versions and explicit incompatibility behavior; never silently load whichever incompatible bundled copy happens to come first.
- Preserve the hosts' existing user-facing settings and established log formats. Add separate diagnostics for cache scope, hit/miss, rebuild, stale/failed state and duration without changing existing messages.

## Implementation sequence

1. **Lab reliability gate (deferred).** Investigate and resolve the observed transient timeout and test actual player-library propagation separately from browser selection, successful Bliss selection, an empty/error result, queue preservation and server responsiveness before claiming end-to-end reliability. Do not treat a native-only test as end-to-end verification.
2. **Shared contract and repository.** Define the API, artifact schema, exact database identity, version compatibility, lifecycle ownership and cross-platform worker strategy. Add fixtures for named/unrestricted scopes, changed membership with identical counts, missing/corrupt artifacts and stale Bliss row IDs. Create the reusable repository only as part of implementation.
3. **Builder and cache.** Implement read-only source acquisition, identity mapping and atomic content-addressed publication. Test concurrent hosts/builders, scan and membership changes, database replacement, worker failure and in-flight readers. Benchmark cold and warm requests on the Pi and representative 200k-plus libraries.
4. **Lab integration.** Replace its temporary per-request candidate-path snapshot with the shared component and compatible native mixer input. Verify exact player scope before native candidate selection, existing seeds outside scope, unchanged established logs, repeat/genre rules, fail-closed queue behavior and LMS responsiveness. Lab must work with Better Call Bliss absent.
5. **Better Call Bliss integration.** Replace duplicated membership/inventory construction while preserving explicit Extras selection and destination-action library resolution, persistent job snapshots, progress, matching semantics and existing logs. Better Call Bliss must work with Lab absent.
6. **Post-scan refresh.** Add one coordinated scan-event listener and low-priority refresh scheduler per Lyrion process, with the shared policy above. Test repeated scans, simultaneous host requests, changed and deleted libraries, restart, cancellation/failure and no-refresh-for-never-requested scopes.
7. **Packaging and verification.** Pin and bundle the same compatible shared component in both plugin packages; test either install order and version skew. Build native artifacts through GitHub workflows, verify their provenance and hashes, and test both installed hosts together and separately on the Pi. Update the component documentation, host documentation and improvement backlog to reflect verified status.

## Open decisions before implementation

- Which Lyrion scan completion events and database generation signals reliably cover virtual-library membership changes without a full scan? Verify against the installed server and define a fallback validation strategy.
- Which non-blocking worker mechanism supports all target platforms while avoiding inherited live database handles and excessive concurrent work?
- How should the shared server-wide automatic-refresh policy be exposed without requiring users to install a third plugin?
- What exact cross-version contract and package-load mechanism prevent incompatible vendored copies from being selected silently?

## Acceptance criteria

- Both hosts independently obtain the same eligible set for the same frozen library and database generation; disallowed candidates never enter either native selection pool.
- Warm requests reuse a valid shared artifact without rescanning or remapping the entire library; cold work and refresh do not freeze Lyrion's UI or playback.
- Membership changes with the same count, rescans, changed roots and replaced `bliss.db` are detected. Concurrent builds and crashes never expose incomplete artifacts or invalidate active readers.
- Library-scope failures never start an unrelated random mix, alter the existing queue, or silently search outside the requested library.
- A real Pi DSTM test confirms the player's assigned library, added-track membership and queue continuity; Better Call Bliss is verified separately. Build, deployment, activation and live test results are recorded separately.
