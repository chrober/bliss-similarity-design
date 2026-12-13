# Shared candidate-library inventory: remaining work

**Current follow-up issues:** [inventory hardening](https://github.com/chrober/lms-bliss-library/issues/3), [build-time integration](https://github.com/chrober/lms-bliss-library/issues/2), and [post-scan refresh](https://github.com/chrober/lms-bliss-library/issues/1). The November baseline below is historical; the shared inventory has since been merged and released.

This document tracks the work remaining before the shared inventory can be
merged and released. The [original plan](SHARED_CANDIDATE_LIBRARY_INVENTORY_PLAN.md)
contains the broader design and historical measurements; its opening status
predates the installed Pi tests described here.

## Baseline: 14 November 2026

The experimental implementation is committed and pushed on these branches:

- [`lms-bliss-library`](https://github.com/chrober/lms-bliss-library/tree/feature/shared-inventory): `feature/shared-inventory`, commit `fe54646`.
- [`lms-better-call-bliss`](https://github.com/chrober/lms-better-call-bliss/tree/feature/shared-candidate-inventory): `feature/shared-candidate-inventory`, commit `fa81ced`.
- [`lms-blissmixer-lab`](https://github.com/chrober/lms-blissmixer-lab/tree/feature/shared-candidate-inventory): `feature/shared-candidate-inventory`, commit `8e2e3f7`.

Both hosts have development builds deployed and activated on the Pi. Lab DSTM
added tracks using two player libraries; a Better Call Bliss extension preview
and a destination route completed after fixing numeric candidate IDs. A
Christmas-scoped preview reached the optimizer but could not extend the source
under the active Christmas-exclusion policy. These are representative checks,
not a complete release qualification. The Pi's shared and host-specific
artifacts contained matching row IDs for both scopes, but a cross-host cache hit
was not directly confirmed in the live logs. No release has been published.

Current implementation: each host commits a copy of the shared runtime and
worker under its own `SharedInventory` directory. `BundleGuard` hashes the
copies at runtime and fails closed on mismatches. Release workflows currently
package and compare those committed files; their source-archive steps reject
Git submodules. Better Call Bliss also builds its own metadata, identity and
audit artifacts, so sharing membership does not eliminate all cold-build work.

## Proposed dependency and packaging strategy

**Recommendation:** make `lms-bliss-library` the sole maintained source and
materialize its runtime at build time from an immutable, verified dependency
pin. Both installed plugin packages will still contain their own physical copy:
that is intentional so either plugin can be installed and used independently,
without an additional Lyrion plugin or network access at runtime. The source
files will no longer be committed in the two host repositories.

The following is a proposed design, not implemented behavior:

1. Each host records the same immutable shared-library Git commit and an
   independently verified checksum for a deterministic source archive, plus
   the shared contract/version. Do not pin a moving branch or tag alone.
2. A small, reusable materialization command obtains that exact source from a
   verified local cache or downloadable artifact, verifies the pin and checksum,
   and stages only the required `lib/` and `bin/build-inventory.pl` files into
   a generated, Git-ignored location. Use an explicit file manifest; reject
   unexpected, missing or modified inputs. A network failure must fail the
   build clearly, not fall back to another version.
3. Local development, tests, CI and release packaging use the same command and
   generated layout. Support an explicit local checkout/archive for offline
   development and make it validate against the same pin; provide a deliberate
   update workflow to change the pin, not an implicit update during a build.
4. Build platform packages from a clean staging tree containing the pinned
   shared files. Test the final ZIPs, file permissions, paths, hashes and worker
   invocation, including platforms with different line-ending conventions.
   Both hosts must work when installed alone.
5. Assemble each plugin's source archive with the exact shared source needed
   to reproduce the packaged bundle, its license and provenance (repository,
   commit and checksum). A recipient must be able to build from that archive
   offline, without relying on a later GitHub download. Review the existing
   native source-archive and notice requirements as part of this change.
6. Fail CI if the hosts' intended shared pins or materialized bytes differ for a
   coordinated release. Test the runtime guard against version skew and both
   install/load orders. The current exact-byte guard means independently
   upgrading one host can disable the second host's shared-inventory path;
   define and test a safe upgrade/compatibility policy before publishing. Do
   not silently relax it or assume different commits are compatible.

The generated checkout/staging directory is a build input, not a separately
installed service. Local developers should be able to use either a verified
cache or an explicitly pinned local checkout without fetching on every test.
Retain the current fail-closed checks, source-archive completeness and existing
logging/UX. Pin changes should be coordinated and reviewed in both hosts.

### Alternatives considered

- **Continue committed copies:** simplest offline builds, but duplicates
  source and depends on manual synchronization across three repositories.
- **Git submodule:** pins a commit without checked-in copies, but requires
  recursive checkout and explicit inclusion in source archives; current release
  workflows deliberately reject submodules. This would require a separate
  source-packaging redesign and complicate ordinary development checkouts.
- **Separate installed Lyrion dependency:** avoids packaged copies, but makes
  installation and version coordination a user-facing dependency. It conflicts
  with the goal that either host works independently.

## Open implementation and validation tasks

### Dependency integration and releases

- [ ] Agree the pin representation, archive/checksum publication and exact
      compatible-version and rollout policy; create a stable release or other
      immutable shared-library source artifact. The standalone repository
      currently has `feature/shared-inventory` as its default branch, not
      `main`.
- [ ] Implement and test the shared materializer, generated-file exclusions,
      pin update/check process, host CI and offline source-archive workflows.
      Remove committed runtime copies only after clean checkouts, tests and
      releases build using generated inputs.
- [ ] Verify dependency provenance, licenses, reproducible package contents,
      install order, missing/mismatched bundles, and host-alone installation on
      supported platforms. Test mismatched separately released host versions.
- [ ] Reconcile current contracts, READMEs, host documentation and backlog;
      merge the branches and coordinate plugin release builds only after their
      independent gates pass. Do not treat a Pi development deployment as a
      published release.

### Shared inventory correctness and lifecycle

- [ ] Directly demonstrate live cross-host reuse in **both** directions, for
      the same library and generation, using scope, cache key and hit/miss
      diagnostics. Check cold, warm, restart and separate-library cases; prove
      that restricted candidates never escape the selected scope. Distinguish
      a shared-cache hit from each host's own artifact cache.
- [ ] Verify the installed post-scan refresh: coalescing, low priority,
      previously requested scopes only, changed/deleted libraries, failure and
      retry, simultaneous foreground requests, shutdown and restart. A scan
      event alone must not imply that later Bliss analysis is complete.
- [ ] Exercise cache invalidation for unchanged-count membership edits, source
      and WAL changes, database replacement, changed media roots and unavailable
      libraries. Validate freshness across worker completion and actual use.
- [ ] Resolve Bliss-relative identity collisions safely, including collisions
      affecting source tracks and artist-repeat identity; do not silently admit
      ambiguous candidates or reject unrelated scopes unnecessarily.
- [ ] Define bounded retention and safe cleanup for orphaned temporary files,
      obsolete inventories, indexes and lock files without disrupting active
      readers or concurrent builders. Verify interrupted builds, corrupt
      artifacts, cancellation, termination and shutdown handling.
- [ ] Validate platform and filesystem behavior, including Windows, file URL
      and CUE identities, Unicode, hard-link and locking support, and worker
      process/temporary-file cleanup. Establish an explicit fallback or clear
      fail-closed behavior where a required primitive is unavailable.

### Host behavior and performance

- [ ] Verify real queue and playlist behavior for each host alone and both
      together: player versus browser library, Extras override and destination
      routes, seeds outside candidate scope, repeat/genre restrictions, and
      missing libraries. Failure must not replace or modify an existing queue
      or fall back to an unrelated mixer.
- [ ] Preserve established Lab and Better Call Bliss UX and log formats; verify
      the additional cache diagnostics at debug level without leaking paths or
      credentials unnecessarily.
- [ ] Measure comparable first-use, cross-host, warm and post-restart runs on
      the Pi, including responsiveness and playback continuity, and test
      representative 200k+ libraries and concurrent jobs. The recent first
      Better Call Bliss run rebuilt host-specific artifacts for about 86 seconds
      even though Lab's shared snapshot existed; identify the remaining work
      before promising cross-host warm-start performance.
- [ ] Investigate the previously observed one-off Lab `408` separately if it
      recurs or before claiming general reliability; do not assume shared
      snapshots caused or resolved it.

## Suggested order

First agree the dependency/rollout design and implement reproducible
materialization and source archives. Then close the correctness, lifecycle and
cross-platform gaps, run the installed-host and performance matrix, and only
then merge and coordinate releases. Tasks can be reordered when evidence shows
an earlier blocker.
