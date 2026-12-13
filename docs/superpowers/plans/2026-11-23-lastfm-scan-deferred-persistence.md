# Last.fm scan-time deferred persistence

> **Working state, 2026-11-23:** The native queue, shared-budget accounting,
> background drain command, and Lyrion scan/startup triggers have been
> implemented on local `feature/scan-deferred-persistence` branches. Synthetic
> tests cover queue budgets, interrupted writes, restart recovery, filtering,
> concurrent writers, deletion and lifecycle events. Local Rust and Perl test
> suites pass. The implementation is not yet deployed, released, or verified
> against a live Lyrion scan. Review writer/scan races and perform Pi validation
> before considering it finished. The checklist below remains open until then.

**Goal:** Preserve eligible online artist results fetched during a Lyrion scan without delaying guidance or weakening the local-only storage policy.

**Architecture:** The Last.fm provider owns a private, durable, bounded pending-write queue. Its native worker atomically enqueues eligible fetched artist data when live library membership is unavailable. The Lyrion provider triggers asynchronous draining after scan completion and at startup, passing the then-current trusted library path and policy. Normal host interactions remain unchanged.

**Constraints:** No API keys or private music fixtures in queued files; never persist track similarities to SQLite. Pending Last.fm data counts against the configured shared data limit with graph and cache data. Cross-process locking and atomic updates must prevent races, duplicate loss, partial entries and over-budget writes. Do not block guidance or Lyrion's event loop. Fail closed for unavailable membership, honor changed user policy and provide contextual logs without an always-running polling timer.

**Accounting finding:** Graph maintenance, native foreground/background writes,
and track-cache writes currently calculate available space in different paths.
The existing background-refresh lock does not protect graph maintenance. A
separate queue-only check is therefore insufficient: a shared cross-process
budget lock must cover each graph, cache or queue accounting-and-commit operation.
Do not hold it during HTTP requests, Lyrion callbacks, or scan waits. Define a
single consistent order for the budget, graph and cache locks and test that order.
When draining, transfer each observation from queue to graph under the same
budget lock without counting it twice, and retain it on retryable failure.
Queued data must be included in status/usage reporting and in budget decisions
for all writers, including a manually triggered graph update.

**Recovery finding:** The native provider's current pending payload can contain
both track and artist responses; defer only artist responses when membership is
unavailable, while preserving the existing track-cache path. Store an explicit
allowlist of required fields, not the whole provider options object or secrets.
Use Lyrion's `rescan done` notification and startup to schedule low-priority
draining; do not keep a permanent polling timer or depend on a host-specific job.

## Work and acceptance

- [ ] Trace existing graph/cache accounting and lock ordering; define one race-safe budget covering queued, graph and cached data. Tests must cover concurrent enqueues, budget exhaustion, duplicate replacement and restart recovery.
- [ ] Add native queue persistence with bounded private atomic files, validation, cleanup and accounting; test interrupted writes, malformed input and missing library data. Preserve already supported immediate persistence and structured log reports.
- [ ] Trigger an asynchronous drain from the provider on Lyrion startup and `rescan done`; avoid concurrent drains, preserve queued data when scans overlap or databases are unavailable, and unsubscribe on shutdown. Test lifecycle and retries without a permanent timer.
- [ ] Check membership against the current live library after the scan; apply current storage policy and budget, and remove queued entries only after durable success. Test changed settings, removed artists and budget rejection.
- [ ] Verify both full suites, provider configuration and SPI compatibility. Document the provider-owned behavior and limitations. Deployment, publication and live Pi tests need separate authorization.
