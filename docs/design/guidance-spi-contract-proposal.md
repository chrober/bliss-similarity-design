# Guidance SPI contract: candidate resources and policy negotiation

**Status:** Proposal for review, not implemented or validated end-to-end.
This refines the [extensible guidance design](extensible-guidance-and-artist-graph.md)
and draws on the [lifecycle audit](guidance-lifecycle-audit.md). The
[first-iteration plan](../superpowers/plans/2026-12-04-generic-guidance-first-iteration.md)
remains the delivery plan. Existing SPI v2 and host behavior are not changed
by this document.

## Goals and boundaries

Both hosts must accept an independently developed guidance provider for
supported policies without provider-specific host changes. Hosts still own
candidate eligibility, hard constraints and selection; providers return
structured observations for admitted candidates. Preserve the existing
provider behavior, host scoring, settings and log formats. Bliss is the only
required primary engine in this iteration. A production Essentia provider,
the shared artist graph and a general engine SPI remain outside scope.

## Candidate resource approaches

| Approach | Benefit | Limitation |
| --- | --- | --- |
| Session-scoped read-only provider data and identity mapping | Uses the existing prepare/score lifecycle; changing batches can be resolved on demand without building a projection for every eligible track. | Requires safe indexed access and a consistent view or explicit generation guard. Not suitable when the provider can only build data from each batch through the Lyrion process. |
| Frozen eligible-library projection before `prepare` | Compatible with the existing job-scoped contract and useful for population statistics. | Potentially large and expensive; eligible inventory is not the eventual shortlist and does not by itself prove external identity or contain feature data. |
| Host-assisted batch preparation | Can prepare just the candidates and anchors actually needed. | Better Call Bliss's optimizer cannot currently call back into the Perl host for each batch; this needs a new, negotiated cross-process mechanism, deadlines and cleanup. |

**Proposed first step:** support the first two approaches with existing
trusted artifacts and read-only resources, negotiated for each provider.
Prefer indexed read-only provider data where available and measure it; use an
explicitly bounded frozen projection where necessary. Do not copy every
library feature by default. A provider requiring host-assisted per-batch
preparation must be reported unsupported for a host that cannot provide it;
do not silently pretend that a job-wide eligible inventory is an actual
shortlist. Investigate an optional, separately negotiated batch-preparation
extension after the real-session tests, including its latency and safety.

This does not assert that the existing Essentia experiment already supports
indexed session access or that a full projection is affordable. Its current
feature projection and identity requirements are a compatibility test for the
proposal, not a reason to weaken identity validation or force its design on
all providers.

**Initial evidence:** an isolated Windows harness exercised the actual
optimizer guidance-session module and the actual Library Signals binary using
two anchors, a hash-bound identity artifact, a read-only synthetic SQLite
database and three changing score batches. Two known candidates yielded
signals and a missing candidate remained neutral. See the audit for revisions
and limitations. This supports the feasibility of the existing session-scoped
approach for that provider only; it does not validate batch-specific
host-assisted preparation or a full host workflow.
An independent harness also exercised the current mixer guidance-session
module with the same native provider and synthetic resources for one batch.
Both checks used the actual host/provider SPI pins, not the full Lyrion paths.

## Proposed session contract

1. The host resolves the provider's opt-in and declared requirements. It
   supplies only trusted, authorized resources; paths and executables cannot
   originate from arbitrary form input. Unsupported required preparation
   capabilities produce a visible, neutral provider result.
2. Before native `prepare`, the provider integration may build an immutable,
   hash-bound artifact or identify a trusted read-only resource. Specify
   resource kind, owner, allowed access and scope; a live database is not
   automatically a frozen snapshot. When consistency is required, use a
   coherent read snapshot or validated generation/lease, and define the
   outcome if it expires.
3. Forward all required anchors and distinguish host IDs, Lyrion identities
   and provider identities. The provider verifies the mapping and retains
   host IDs in responses. An unresolved or ambiguous mapping cannot receive
   another track's observations.
4. On every `score`, accept only the host-admitted batch and actual context.
   Resolve the batch via the validated mapping and bounded provider-side
   reads. A provider may omit an individual unsupported/missing observation;
   distinguish this from a valid zero signal and from a failed session.
5. Session resources must remain valid until the last native reader is done,
   including asynchronous completion and cancellation. The creating owner
   cleans up its own temporary artifacts; native processes release handles.
   The host enforces deadlines, isolates sessions, terminates/reaps failed
   children and records failure without suppressing healthy providers. Define
   process-crash cleanup and cross-platform child/descendant behavior in the
   implementation contract; a `close` message alone is not a crash guarantee.

Lab currently has one native scoring session per endpoint request. The
optimizer retains sessions and may score several changing batches. The same
provider contract must accommodate both; do not require Lab to hold a
long-lived session or assume the optimizer can make synchronous Perl
callbacks without an explicitly implemented and negotiated bridge.

## Proposed policy negotiation

- Provider and channel IDs are opaque stable strings, not host whitelists.
  A channel declares its scope, supported policy identifiers and settings
  mapping. Preserve explicit zero, negative and missing values.
- Parse policy identifiers in a forward-compatible representation. The host
  applies only policies whose complete semantics it explicitly supports.
  Unknown policies are not treated as any known policy, nor enabled by
  default. Report an actionable diagnostic.
- If a channel has at least one explicitly supported policy, resolve its
  effective configured policy normally; if its selected policy is unknown,
  skip that channel. Continue independent supported channels and providers.
  An explicitly declared inseparable group with an unsupported required
  member is skipped as a group. The exact declaration and policy-selection
  rules need normative examples and conformance tests.
- Existing hosts use closed policy enums and can reject a whole manifest with
  an unfamiliar value. They will be upgraded with providers to the new
  contract; supporting the old/new combination is not a requirement. An
  accidental mismatch must fail clearly and neutrally, never silently apply
  a different policy.

This proposal does not add a universal strength cap or make the hosts'
selection algorithms identical. Ordinary weighted guidance must be
order-independent; target-share behavior remains subject to the design's
separate joint-policy requirements and parity tests.

### Concrete policy and upgrade proposal

Treat the existing `supported_host_policies` values as **opaque wire strings**
at the decoding boundary. The host then maps only registered, versioned
policy semantics to executable logic. Unknown strings survive decoding for
diagnostics but cannot become a default, a zero-valued known policy, or an
instruction to execute. The existing values `bounded_influence` and
`target_share` retain their present meanings in each host. Check the Lyrion
descriptor, native manifest and effective setting agree before scoring; a
missing mapping is not permission to infer one from a channel name.

Illustrative behavior, not a finalized JSON extension: a manifest containing
an independent `rating` channel supporting `bounded_influence` and an
independent `custom` channel supporting only `future_policy` keeps `rating`
usable and reports `custom` unsupported. If both are explicitly declared
inseparable, skip both and explain why. If a channel declares both policies,
apply `bounded_influence` only when that is the channel's effective selected
policy; an unknown selected policy is not automatically replaced by a known
one. A channel omitted from the effective enabled policy contributes nothing.

Choose a clearly versioned contract and capability handshake for the updated
hosts and providers, without requiring the current releases to interoperate
with it. Change schemas and pinned dependencies together. An accidental
old/new mismatch must produce an actionable incompatibility diagnostic and
neutral guidance, without silently selecting an alternate interpretation.
Do not implement legacy-manifest modes or compatibility shims solely for the
current releases. Verify the updated components together, and test mismatch
detection rather than claiming old/new functional compatibility.

### Proposed v3 handshake and channel selection

**Design proposal, not an implemented schema:** use `spi_version: 3` and
`bliss-guidance-jsonl-v3`, retaining JSONL and the `describe`, `prepare`,
`score`, `close` lifecycle. This deliberately distinguishes the new contract
from today's closed-enum v2; upgrade hosts and providers together. The
shared SPI repository will own the normative names, schemas and test fixtures.

The host sends `describe` with its exact protocol identity, supported scope
and policy identifiers, and supported preparation capabilities. The provider
returns its own identity, protocol identity, channel declarations and
requirements. Both validate the protocol identity before preparation; an
unknown protocol version or missing required capability means that provider
is skipped with a diagnostic. Optional capabilities are used only when both
sides advertise them. Strings unknown to either side remain inert data.

For example, the following is an illustrative channel fragment, not a
currently accepted v2/v3 message:

```json
{
  "channel": "personal_rating",
  "scopes": ["global"],
  "supported_host_policies": ["bounded_influence", "future_policy"],
  "required_capabilities": []
}
```

The Lyrion provider descriptor maps its setting controls to the channel and
policy parameters; the native manifest independently declares what it can
produce. The host checks both declarations and the effective user choice.
For each enabled channel, it intersects supported scopes and policies,
verifies all requirements, and selects **only the explicitly configured**
policy if present in both declarations and supported by the host. Missing,
unknown, or contradictory requirements produce an actionable skipped-channel
diagnostic; they never fall back to another policy. Explicit zero means the
configured influence is zero, not that an inherited value should be used.

An optional provider-declared group identifies channels that must be enabled
and processed together. Group membership must be unique and references must
resolve to declared channels. If one required member cannot be used, skip the
entire group while keeping unrelated channels and providers active. Invalid
manifest identity, malformed structure, contradictory group definitions, or
an unsupported required protocol capability reject the provider session; an
individual unknown policy alone does not. Bound manifest size and validate
all identifiers and data before launching scoring. Exact group and capability
field names remain to be fixed in the schema task, not inferred from examples.

The v3 contract must specify a structured status for each configured channel:
`active`, `disabled`, `unsupported`, or `invalid`, with a bounded reason and
provider/channel identity. Existing host renderers remain authoritative for
localization and presentation. Provider failure, missing observations and a
valid zero signal remain distinct from channel negotiation status.

### Concrete resource and cleanup proposal

| Object | Owner and reader | Required lifetime and failure handling |
| --- | --- | --- |
| Immutable identity/projection artifact | The integration that created it; native provider reads the trusted path and validates its hash and schema. | Creator retains it until all session readers have stopped. A mismatch fails only that provider session; never reuse an artifact by path alone. |
| Read-only database resource | Provider/integration identifies an authorized source; native provider opens it read-only. | A declared snapshot or generation guard must cover the session where consistency is required. If the guard expires, stop using that resource and report neutral failure; never silently mix generations. |
| Host-to-provider identity binding | Provider resolves source identities against host-provided identities and reports using original host candidate IDs. | Missing or ambiguous candidates yield no invented match. Recheck bindings on generation change; avoid treating name or path similarity as conclusive identity. |
| Native session and child | Native host owns the child and its deadline; integration owns any surrounding artifact lease. | Close and reap on success; on error, cancellation or deadline, terminate/reap before releasing the lease. Verify platform-specific descendant behavior; no unbounded wait for a clean exit. |

For host termination or a hard crash, in-process cleanup cannot be guaranteed.
Use a private per-session namespace and record enough ownership information
for a bounded orphan-cleanup mechanism; it must never remove persistent user
data, another active session's artifacts or a provider-owned database. Exact
lease, path-validation and stale-owner mechanics require implementation-level
design and tests. Secrets stay out of artifacts, diagnostics and logs.

The host may prepare a session-scoped eligible identity inventory without
knowing the eventual shortlist, but providers receive only admitted candidates
in each score request. If the feature source permits indexed reads under a
consistent snapshot or guard, the provider resolves each later batch using
that data. If it requires the Perl side to create a new resource for each
batch, mark it unsupported on today's optimizer path; a future batch bridge
requires its own negotiated contract and must not be implied by this proposal.

## Required validation before adopting the contract

Use a real native provider and real host path, with synthetic fixtures and no
production data: one session, multiple changing batches, multiple anchors,
partial coverage, a read-only resource, timeout/cancellation and cleanup.
Exercise both the Lab one-request lifecycle and optimizer repeated-batch
lifecycle; a wire-format round-trip alone is insufficient. Verify known and
unknown policy combinations, disabled providers, coordinated updated
host/provider versions and safe mismatch reporting. Test the experimental Essentia provider in passive
mode only if its prerequisites can be met without weakening provenance.

Before implementation, select the exact fields, capability names, cleanup
protocol and coordinated rollout based on those tests. Keep working paths
until replacements are validated, preserve user data, and document safe
recovery if an update fails.
