# Extensible Bliss guidance and combined artist similarity

Tracked follow-ups: [generic guidance contract and host support](https://github.com/chrober/bliss-playlist-guidance-spi/issues/1) and [shared multi-source artist graph](https://github.com/chrober/bliss-similarity-design/issues/2).

**Status:** Proposed design for discussion; not an implemented contract. The
decisions and proposals below do not change the behaviour of released plugins.
This document complements the existing [provider-discovery design](lyrion-guidance-provider-discovery.md),
the [ListenBrainz design](../../LISTENBRAINZ_GUIDANCE_DESIGN.md), and the
[guidance SPI](https://github.com/chrober/bliss-playlist-guidance-spi/blob/main/SPI.md).

## Purpose

Allow independent authors to add guidance providers, or additional signals to
existing providers, without changing every host. Examples include another
artist or track similarity service and a personal track-ratings provider.
Better Call Bliss and Bliss Mixer Lab are initial hosts; the contracts must not
depend on those products or on a fixed list of provider names.

The host owns candidate eligibility, hard constraints and final selection. A
configured primary similarity engine searches or ranks eligible tracks to
produce a candidate pool; optional guidance providers contribute additional
signals for candidates the host considers. Neither role can override the
host's virtual-library, repeat or other hard constraints, control playback, or
take ownership of playlist planning. The primary engine is the primary source
of similarity, not an authority above those constraints.

This is an engine-neutral and hardware-neutral direction. Bliss remains the
current primary engine in the existing hosts; alternatives are proposed, not
claimed to be implemented or suitable for every platform. The architecture
must also accommodate deployments on more powerful servers.

## Agreed direction and open decisions

The following captures the discussion, not a completed implementation:

- The first release of the new approach must retain the features and
  capabilities of the current solution; establish and verify that baseline
  rather than silently dropping functionality. Deliver the work in meaningful,
  usable and testable iterations. An initial iteration can use Bliss as the
  only primary similarity engine while keeping the design open to other
  engines; an alternative engine need not be ready for the first release.
- Provider installation does not enable it in a host. Providers own their
  settings, acquisition and signal semantics; each host owns opt-in, overrides,
  resource limits and final selection.
- **Similarity engine** and **guidance provider** are distinct roles. A
  similarity engine searches or ranks the eligible library to propose a
  candidate pool; a guidance provider returns signals for candidates supplied
  by the host. One implementation may provide either role or both. Bliss,
  Essentia and AudioMuse are examples to investigate, not claims that their
  existing implementations already support either or both proposed roles.
- A host uses one primary similarity engine at a time and may enable any
  number of guidance providers, subject to resource limits. A plugin that
  offers both roles can be selected as the engine, enabled for guidance, or
  used for both, as supported by its declared capabilities. Better Call
  Bliss's per-job engine override selects that job's single primary engine; it
  does not alter the host default. Guidance ranks or influences candidates
  within the host's candidate pool, not candidate eligibility.
- Two related extension contracts are proposed: candidate search/ranking and
  guidance scoring. They may share discovery, configuration, identity and
  diagnostics conventions. The existing guidance SPI scores host-supplied
  candidates; it is not by itself a candidate-search interface.
- A separate **Bliss Guidance: Artist Similarity** Lyrion plugin owns the
  shared artist graph and its settings and is required for artist guidance.
  It supplies one combined artist-similarity result to a host. Last.fm,
  ListenBrainz and future collectors contribute to that graph through a
  provider-neutral contract; no permanent separate-versus-shared graph mode
  or parallel individual artist-guidance path is needed.
- Collector-provided track guidance remains independently usable without the
  Artist Similarity plugin. Track similarity is not persisted in the artist
  graph merely because artist observations are stored there.
- There are no other known users to migrate. Migrate the existing installation
  explicitly as a one-time manual operation: back up the original databases,
  import their observations with provenance, verify the result and retain the
  originals. No implicit migration or deletion occurs on installation or mode
  change; a long-lived backward-compatibility transition is not required.
- Existing combined-graph observations remain usable when their collector is
  disabled or removed. Disabling collection stops new collection; it does not
  implicitly delete or suppress existing observations. Older relationships
  gradually have less influence; age-related weakening does not overwrite the
  original observation or itself imply deletion.
- Preserve original relationship strengths and ranks. Interpret them using
  versioned declarative source profiles stored with the graph, so observations
  remain usable after a collector is disabled or removed. Different services'
  raw scores must not be assumed directly comparable.
- Combined artist support starts with the strongest normalized observation and
  adds a bounded, support-dependent agreement bonus for additional independent
  sources; count each source at most once. Users can adjust the bonus strength.
  The exact formula, range, default and setting scope remain to be specified
  and tested.
- Users can adjust the relative weight of each artist-similarity source. All
  sources start equally weighted. This is separate from the agreement bonus and
  each host's overall artist-guidance influence; original observations remain
  unchanged. A zero weight excludes that source from both combined guidance
  and its agreement bonus, without disabling collection or deleting stored
  observations. Artist Similarity supplies shared defaults, each host can
  override them, and Better Call Bliss can override them for an Extras job.
  The agreed scale is `0%` to `200%`, with `100%` as the normal default and
  `200%` providing more source weight; bounded combination means this does not
  guarantee twice the final score. The exact weighting formula remains to be
  designed and tested.
- No user-controlled provider order is desired for ordinary weighted guidance.
  This is a proposed invariant to verify, not a claim about all current paths.
- Preserve each host's existing overall guidance-strength behavior during the
  initial migration. Design the generic contract so a host can declare and
  apply its own bounds without provider-specific knowledge; do not impose one
  numerical limit on hosts with different scoring scales. Revisit an optional
  user-configurable overall limit after measuring real provider combinations.
- Allow multiple target-share policies as goals, not guarantees. Consider them
  together without provider-order precedence, report requested and achieved
  shares where meaningful, and never compromise eligibility or hard rules.
- Preserve existing Lab logging and Better Call Bliss output; generic handling
  must also provide rich diagnostics for unknown providers.

## Current starting point

Inspection of local sources identified reusable building blocks and coupling;
this is an implementation snapshot, not an exhaustive compatibility audit:

- The [Lyrion guidance host](https://github.com/chrober/lms-bliss-guidance-host)
  discovers provider descriptors and renders controls with inherited defaults
  and sparse host overrides.
- The [native SPI](https://github.com/chrober/bliss-playlist-guidance-spi/blob/main/SPI.md)
  defines `describe`, `prepare`, `score` and `close`, provider-local channels,
  global and edge scopes, bounded signals, trusted resources and artifacts,
  and structured selection traces. Its shared policy module includes bounded
  influence, target share and bounded related-signal calculations.
- [Better Call Bliss](https://github.com/chrober/lms-better-call-bliss) builds
  some policy entries from declared provider controls, but reporting and some
  preparation paths still contain provider- or channel-specific logic.
- [Bliss Mixer Lab](https://github.com/chrober/lms-blissmixer-lab) discovers
  providers and their settings, but its selection adapter still recognizes
  particular providers, channel names and listening-history families. The
  [native mixer](https://github.com/chrober/bliss-mixer) also has a
  `<channel>_influence` naming convention.
- The existing `guidance_family_v1` convention is provider-local; it does not
  establish cross-provider provenance, graph overlap or combined-graph
  ownership. Its support must be negotiated rather than assumed.

An implementation audit must trace discovery, policy resolution, preparation,
scoring, aggregation, rendering and error handling through both actual hosts,
their bundled shared host code, provider plugins and native executables.

## Proposed architecture

```mermaid
flowchart LR
    Host["Host: eligibility and hard constraints"] --> Engine["Configured similarity engine"]
    Engine --> Pool["Candidate pool"]
    Pool --> Discovery["Discover enabled guidance providers and resolve policy"]
    Discovery --> Provider["Guidance provider sessions"]
    Provider --> Signals["Structured bounded signals and provenance"]
    Signals --> Aggregate["Shared policy semantics"]
    Aggregate --> Select["Host selection and diagnostics"]
    CollectorA["Collector A"] --> Graph["Combined artist graph"]
    CollectorB["Collector B or third-party collector"] --> Graph
    Graph --> ArtistProvider["Artist Similarity provider"]
    ArtistProvider --> Provider
```

The diagram describes the proposed boundaries, not today's deployed runtime.
The shared graph and the native process/transport may be split into separate
implementation components; ownership and packaging are not yet fixed.

### Contract and implementation boundaries

The design has three related, separately versioned boundaries. They may share
identity, discovery, configuration and diagnostic conventions, but a change
to one component's internal settings does not automatically require a change
to every contract or host.

| Boundary | Participants | Contract responsibilities | Outside the contract |
| --- | --- | --- | --- |
| Similarity-engine contract | Host and candidate-search engine | Eligible library scope, search or ranking context, candidate identities and results, negotiated capabilities, errors and limits. | A particular engine's analysis format, index, models or service-specific configuration. |
| Guidance contract | Host and guidance provider | Candidate and anchor identities, bounded signals, supported policies, lifecycle, generic configuration transport, structured diagnostics, capability negotiation and failure semantics. | Artist Similarity's graph schema, source-specific normalization and aging, and collector API logic. |
| Collector-to-graph contract | Collector and Artist Similarity graph | Source identity, directed observations, persistent versioned interpretation profiles, refresh completeness and safe source-scoped writes. | Host candidate selection, host-specific logging and the internal acquisition details of a particular service. |

The Lyrion discovery/settings descriptor is a related host-integration
boundary: it declares generic controls, defaults and policy mappings for
rendering and overrides. It is not the native process protocol. The shared
host support and each host must be able to handle a declaration through generic
mechanisms; this is a design goal, not a claim that today's host paths already
do so for arbitrary new controls.

Ownership of the resulting decisions and data is deliberately explicit:

| Concern | Owner | Guidance SPI knowledge |
| --- | --- | --- |
| Library eligibility, hard constraints, selected engine and final selection | Each host | Defines exchanged search/guidance identities and results, not the host's internal policy. |
| Provider lifecycle, candidates, anchors, bounded signals, negotiated host policies and structured explanations | Shared guidance contract and host | Defines generic structures and semantics; no provider-name whitelist. |
| Provider settings, defaults, host/job overrides and rendering | Provider descriptor, generic Lyrion host support and host | Transports effective provider configuration generically; does not need to understand each provider's setting. |
| Source-specific network access, credentials, fetch limit and retrieval mode | Each collector | None; do not expose credentials in generic descriptors, explanations or logs. |
| Raw relationships, provenance, source profiles, aging, normalization, shared per-source settings and graph maintenance | Artist Similarity | No hard-coded knowledge of per-source half-life, unweighted-support value or database schema. |
| Agreement-bonus calculation | Artist Similarity | Does not define an `agreement_bonus` field; a host override can be passed as generic provider configuration. |
| User-visible logs, preview and selected-track explanations | Each host | Defines structured, host-neutral data sufficient for generic rendering, not preformatted host-specific log lines. |

For example, the Artist Similarity and collector settings pages edit the same
Artist Similarity-owned per-source settings. When a host starts a job, it
resolves any declared provider-level host/job overrides and supplies effective
provider configuration through the negotiated interface. Artist Similarity
reads the graph and its per-source interpretation settings, applies the
effective agreement-bonus setting, and returns a bounded artist-similarity
signal plus structured provenance and explanation. The host applies its
guidance policy and renders the result. The host must not need to interpret a
source's half-life or recognize a collector by name.

The graph therefore retains source observations and interpretation history,
not only one permanently precomputed combined score: two hosts or jobs may
use different agreement-bonus overrides against the same observations. Freeze
effective configuration and the appropriate graph view for a job so its
diagnostics are explainable; how to obtain a consistent view without blocking
collectors is a separate implementation decision.

The existing native SPI has generic `prepare.options` and structured signal
observations; that is a useful starting point, not proof that the proposed
per-source settings, collector contract, generic host rendering or override
flow is already implemented. If a desired setting cannot be represented or
negotiated by the existing generic descriptor and transport, a one-time
contract/host extension is required; a later provider-specific setting that
uses the supported schema should not require host-specific code. Candidate
search itself requires the separate proposed similarity-engine contract.

### Similarity engines and guidance providers

The roles may be provided by the same implementation or by different ones.
For example, a host could use Bliss as its primary candidate engine and an
Essentia-based implementation for guidance, or use an Essentia-based candidate
engine with Bliss-derived guidance. These are architectural examples, not claims
that the corresponding integrations are currently available.

The candidate-search contract must describe how the host supplies eligible
library scope and search context, how an engine returns stable track identities
and scores, and how the host validates those results against its hard
constraints. It also needs explicit behaviour for missing analysis, identity
mismatches, unsupported capabilities, insufficient results and unavailable
engines. How host algorithms obtain pairwise or contextual distances, normalize
engine-specific scores and preserve route or playlist quality requires further
design; candidate-pool substitution alone does not establish equivalent
behaviour.

Engines declare the capabilities they support, including candidate search and,
where available, pairwise or contextual track comparison. A host may offer a
workflow only when the chosen engine supplies the capabilities it requires;
an engine that only supports candidate search need not pretend to support
multi-step path building. The interface and score semantics remain to be
specified; an unsupported workflow must be communicated clearly rather than
silently switching engines or changing its meaning.

Before searching, the host supplies the chosen eligible library scope so the
engine searches within that scope rather than searching a larger library and
leaving too few results after filtering. The host validates returned identities
and applicable hard constraints, including repeat rules, before selection. An
engine unable to search the requested scope reports that limitation; it must
not silently substitute a different library. The representation and transport
of membership, such as a reusable snapshot, are implementation decisions.

The selected candidate-library scope restricts new additions, not existing
seed, anchor or history tracks. An engine may use a seed or anchor outside
that scope as context when it has the required data; it must not add an
outside-scope track merely because it was used as context. Host-specific
handling of explicitly selected source and destination tracks remains distinct
from candidate eligibility.

Separate engine-neutral Lyrion library membership from engine-specific analysis
coverage. Investigate adapting the shared `lms-bliss-library` inventory: its
current builder intersects Lyrion membership with non-ignored Bliss rows and
returns Bliss row IDs, so it cannot directly represent an independent engine's
complete eligible library. A reusable membership layer must not accidentally
exclude tracks merely because they lack a Bliss row; each engine supplies or
checks its own usable analysis projection. Revalidate identities, freshness and
host constraints for the selected scope.

When a candidate lacks data required by the chosen engine, exclude it from
that engine's candidate pool and report incomplete coverage. If a required
seed or anchor lacks necessary data, report the reason instead of silently
switching engines. Continue when enough usable candidates remain; otherwise
report insufficient suitable candidates. These rules apply to the data the
selected engine actually requires, not to an assumed universal analysis type.

Guidance providers evaluate the candidates the host supplies using the
negotiated guidance contract. They do not gain candidate-admission authority
merely because their implementation also offers a similarity-engine role.
Both roles must remain independently discoverable and configurable. Engine
selection is per host: Lab DSTM uses Lab's configured default, while Better
Call Bliss uses its own default and can offer an Extras-page override for an
individual preview or job. Its quick actions use its configured default. A
per-job override must not silently change either host's saved default. Engine
fallback policy remains a host-specific design decision.

### Provider and policy declarations

A provider declares stable provider-local channel identifiers; semantic
capabilities such as artist similarity, track similarity or a rating signal;
supported global/edge scopes and host policies; controls and explicit mappings
from controls to policy parameters; and localized presentation metadata.
Settings must not depend on inferred naming patterns such as
`<channel>_influence`. Unknown channel names are not errors merely because they
are new. An unknown policy or unsupported required capability must be reported
and skipped safely, not silently mapped to another scoring meaning.

A host can continue using a provider's supported independent signals when it
cannot interpret another signal's policy. It skips the unsupported signal and
reports a clear diagnostic rather than guessing its semantics. If the provider
declares signals to be a dependent group that must be handled together, an
unsupported member causes that group to be skipped, while unrelated supported
signals and providers remain usable. Exact group declarations and capability
negotiation require a versioned contract and conformance tests.

Use the existing provider descriptor and native manifest as starting points.
Determine a versioned negotiation mechanism, required versus optional fields,
and how their declarations remain consistent. Trust executable paths,
resources and credentials only through host-controlled provider integration;
never accept arbitrary filesystem paths or executables from a settings form.
Providers can request declared kinds of trusted context; hosts supply only
capabilities they support and are permitted to share.

Hosts resolve provider defaults, host overrides and per-job overrides while
preserving explicit zero/false values and the established settings layout,
localization and save/reset behaviour. New declared controls should render
through the shared renderer without provider-specific host UI code.

### Session lifecycle, identities and resources

Candidate availability and resource preparation need an end-to-end audit
before choosing a contract change. The existing native SPI describes a
job-scoped `prepare` followed by one or more bounded `score` calls; `prepare`
does not guarantee a complete candidate cohort. Some providers may nevertheless
need candidate-specific features in a trusted resource before scoring. Trace
when each host admits candidates, whether cohorts change, and how multiple
anchors, repeated calls and singleton batches are handled. Compare a frozen
job-scoped identity artifact, provider-owned read-only data access and
batch-scoped preparation, including consistency and performance trade-offs.
Check whether the existing `eligible-candidate-identities-v1` artifact is
sufficient for each actual path. Do not require the entire library or invent
a batch-preparation mechanism without evidence that it is needed.

Host anchor and candidate IDs, Lyrion track identities and provider-specific
identities are distinct. A provider resolves and validates the mapping using
evidence appropriate to its source; hosts must not need provider-specific
identity logic. Filenames or loosely matching metadata alone do not prove
equivalence. Missing, stale, ambiguous or unsupported mappings must be reported
and handled without assigning another track's evidence to a candidate.

The contract must define the creator, owner, validity period and cleanup
responsibilities for each temporary artifact and resource, including normal
close, cancellation, timeout, provider crash and host termination. Concurrent
jobs and provider sessions must be isolated. Specify bounded resource use and
consistent read-only SQLite access or snapshots where relevant; do not assume
that a live database is automatically a consistent frozen snapshot.

Distinguish a missing observation, a successfully evaluated neutral signal,
an unsupported capability, invalid data and a provider failure. Define which
invalid responses require rejecting a whole batch and when missing individual
signals are acceptable. Missing optional guidance never makes an otherwise
eligible candidate ineligible; a failing provider must not suppress healthy
providers. Hosts and providers must expose enough structured diagnostics to
explain these outcomes without leaking secrets.

Current SPI-based installations have only one user, so compatibility between
today's components and the future contract is not required. Choose the
contract and version that best serve the new architecture, including breaking
changes where useful, and upgrade the affected components together. This does
not remove the requirement to preserve current features, behavior and user
data. Accidental mismatches must fail visibly and safely, and any later
capability/version negotiation must not infer semantic compatibility from a
version number alone.

Use the existing Essentia research provider as a demanding compatibility case
where feasible: verify identity, feature-resource and multi-anchor requirements
without an Essentia-specific host workaround. A passive, neutral test is not
production integration or evidence of useful active scoring. Neither active
Essentia guidance nor a new similarity-engine SPI is required in iteration 1.

### Scoring and aggregation

The preferred direction is for providers to return bounded raw signals plus
structured observations and provenance; hosts apply negotiated policies to
them. A provider may produce a combined observation where that is its actual
capability, as for the combined artist graph. It does not choose candidates.
Consider whether an optional already-combined contribution is necessary, how
its semantics are declared, and how independent controls and diagnostics stay
available. Do not silently mix raw and preweighted values.

Providers assess host-admitted candidates independently in the contexts
provided by the host. Collect their
responses, then aggregate deterministically with bounded resource use; response
order must not change ordinary weighted results. Put reusable mathematical
semantics in a shared, versioned SPI component where practical, while each host
keeps its own selection algorithm. Related-signal families need explicit
membership, scope, combination rule and negotiation. Do not assume that two
signals overlap solely because both describe artists.

Target share is pool-dependent, unlike a per-candidate boost. Multiple target
shares may be active together as goals, not guarantees. They may compete or be
infeasible, and sequential calibration can create order dependence. Define and
test joint, order-independent semantics and report requested and achieved
shares where meaningful. The host must never relax a hard constraint to reach
a target; the precise joint calculation remains to be designed.

The combined graph should increase coverage. Start with the strongest
normalized support and add a bounded agreement bonus that depends on the
support of additional independent sources; weak corroboration gives a smaller
bonus than strong corroboration. Artist Similarity supplies an adjustable
default for agreement-bonus strength; Lab and Better Call Bliss inherit it and
can each override it, and Better Call Bliss can override it for an individual
Extras job. Overrides affect scoring, not the shared raw observations. The
default and range remain to be decided. The result cannot exceed its normalized
maximum. Repeated observations from one source count at most once. Keep raw
scores, ranks, timestamps and provenance separate. Define the formula and
source independence, confidence and freshness handling; do not compare raw
service scores as if they shared a scale.

### Combined graph and collectors

Artist Similarity owns graph maintenance, settings, guidance and the interface
for collectors. A collector contributes through a versioned, provider-neutral
contract using its own stable source identity; the graph must not require a
built-in list of services. A third party can implement a collector for a new
source without changing graph or host code, provided it uses the supported
contract. Source identifiers are provenance, not permission to supply arbitrary
data paths or bypass validation.

Retain directed source-to-target relationships, identifiers such as artist
MBIDs where known, original source metadata and independently managed
freshness/empty-result states. Do not store an inferred reverse relationship
as though the source had observed it. Artist Similarity offers a `0%`–`100%`
slider for using a reverse-direction observation as a fallback when a direct
relationship is unavailable: `0%` disables the fallback and is the default;
`100%` uses its full fallback strength. Artist Similarity supplies the default,
and hosts may override it in their settings. Better Call Bliss does not offer
an additional per-job override. Evaluate this independently for each
source: for a requested relationship A → B, use that source's direct A → B
observation if present; otherwise, an available B → A observation may contribute
at the configured fallback strength. A direct observation from one source does
not prevent a reverse fallback from another. Mark reverse-derived guidance and
its original direction in diagnostics; do not manufacture a reverse observation
or count the same source twice. Define the precise fallback-strength calculation
before implementation.
Prefer
reliable shared identifiers such as matching artist MBIDs for cross-source
identity. Where an MBID is missing, a normalized-name fallback may be used only
when it is unambiguous in the available local identities and no known IDs
conflict. Mark such matches as name-based rather than proven MBID matches;
local uniqueness is not proof of global uniqueness. Do not fabricate an MBID
or merge ambiguous identities; preserve source identities and make it possible
to reassess a provisional match if later evidence reveals a conflict. Specify
normalization, conflict handling and diagnostics before import. When apparent
cross-source corroboration relies on a name-based identity match, apply a
smaller agreement bonus than for an MBID-confirmed match. Preserve the original
source scores and identify the match basis in diagnostics; the reduction
formula remains to be designed and tested. Source-specific
retention, licensing, limits, refresh and deletion must remain possible.
Artist-only persistence does not implicitly create a persistent
track-similarity database.

Separate cross-source artist-entity matching from the choice of which credited
artists on a track contribute to guidance. The Library Signals listening-history
setting can follow Lab's repeat identity, use any shared credited artist or use
only the primary artist; Lab also offers exact Bliss-credit matching. These
settings concern track-credit grouping, not proof that external source artists
are the same entity. Lyrion contributor IDs are local identities, while MBIDs
can link external sources. A host-specific Lab setting must not permanently
merge shared graph entities for all hosts.

Artist Similarity will expose three analogous track-credit modes, with a
provider default and host overrides:

- **All credited artists:** consider the individual credited artists on each
  track, including collaborations.
- **Primary artist only:** consider only each track's primary artist.
- **Exact artist credit:** treat the complete track credit as one credit. A
  collaboration is distinct from its individual artists; if the graph has no
  relationship for the full credit, do not silently split it into individuals.

Unlike Lab's Bliss-specific repeat option, the exact-credit mode must be
engine-neutral. Define which complete credit and origin the host supplies,
how this is represented in graph observations, and how unavailable or
ambiguous exact credits are reported. Do not fabricate an artist MBID for a
combined credit. Reuse appropriate shared identity data where possible; the
default mode remains to be decided; cross-source matching is a separate concern.

The existing installation's one-time manual migration must preserve its source
attribution and original databases, be repeatable without duplicates, and
report errors without presenting partial results as a complete import. Define
transaction boundaries, conflict rules and recovery; never silently migrate,
overwrite or delete old databases. A general user-facing import button is not
required by this decision. Store the shared graph in the same Lyrion preferences
directory used by Bliss Mixer's `bliss.db`, resolving that directory through
Lyrion rather than hard-coding an installation-specific path. The graph remains
independent of `bliss.db`; its exact filename, backup/restore, concurrent readers
and writers, schema upgrades and resource ownership need a separate design.
Normal playback must not wait on a long graph update.

#### Persistent source interpretation

Store each original relationship's optional raw score, rank and timestamp
alongside its source identity and a reference to a versioned, declarative
source profile in the shared SQLite graph. Profiles describe supported score
interpretations, such as a numeric range and direction, and may declare a
supported rank-based fallback when no usable score is available. Use a rank
to infer relative strength only when the collector explicitly declares that
the source orders results by similarity, including the ordering direction;
arbitrary or undocumented ordering must not be interpreted as priority.
The normalized value is derived for guidance; a missing score is not zero
similarity, and the absence of a meaningful rank must not invent a strength.

When a source asserts that artists are similar but provides neither a usable
strength nor meaningful ordering, treat all such relationships as equally
supported. Use an assumed normalized support of `0.5` by default, adjustable
per source. Preserve the original unweighted observation and mark the value as
assumed in diagnostics; the common scale does not prove equivalence with a
measured score from another service. An adjustment must not rewrite source
observations or the historical meaning of an existing profile version; freeze
the effective interpretation for a job so results can be explained.

Artist Similarity implements generic versioned normalization methods and
validates profiles and observations. Profiles contain data, not executable
collector code, so stored observations remain interpretable when a collector
is disabled or removed. Never overwrite an old profile's meaning: observations
retain the version under which they were collected. Preserve the raw values for
future reinterpretation. If a method is invalid or unsupported, retain the
observation and report it unavailable for scoring unless a declared, supported
fallback applies. Mapping sources to a common scale does not establish equal
reliability. A genuinely new normalization method requires a shared contract
and implementation update.

Disabling a collector affects future acquisition, not already stored graph
observations. Explicit source-data deletion or retention rules are separate
operations. The exact handling of a disabled plugin's settings and of
re-enabling collection needs design and tests.

Offer an explicitly confirmed action to delete one source's observations on
both the collector's settings page and the Artist Similarity settings page.
The latter keeps the operation available after a collector is removed. Deleting
one source must not remove other sources' observations or the entire graph. It
does not disable the collector: on-demand lookups or later library updates may
repopulate that source. Handle concurrent collection safely and explain this
behaviour in the deletion confirmation.

Uninstalling Artist Similarity itself must also leave its graph intact so a
later reinstall can reuse it. Deleting the graph is a separate, explicitly
confirmed action; upgrades and removal must not silently erase stored data.

Graph backups are initiated explicitly by the user; the plugin must not
automatically create backups before deletion, replacement or other operations.
The requested backup must use a consistent SQLite snapshot, including committed
WAL data when applicable, even while collectors are active. Follow Lab's
server-folder approach: the user selects a folder on the Lyrion server and
explicitly starts a timestamped backup there. The Artist Similarity settings
page also offers an explicit restore action selecting a server-side backup,
with a clear confirmation that it replaces the current graph. Validate the
selected backup and coordinate active readers and collectors so a failed
restore does not leave a partially replaced graph. Restoring does not create an
automatic backup; users may explicitly back up first. Backup contents, archive
format, retention, progress and precise concurrency handling remain to be
designed. The backup covers graph data, including source observations and the
versioned interpretation profiles required to interpret them. It does not back
up plugin settings, collector credentials or host/job overrides, and restore
must not overwrite those settings. General plugin-settings backup is a
separate concern, not a feature to implement only for Artist Similarity. If
settings share a physical SQLite database with graph data, storage or export
must preserve this boundary rather than silently including or restoring them.

Retain both collection mechanisms: enabled collectors may perform bounded
on-demand lookups for guidance and update the shared graph, and a user can
explicitly start a library-wide update separately on each collector's own
settings page, with that collector's progress and errors visible there. A
disabled collector makes no new requests; its previously stored observations
remain usable. Each collector owns its own supported online/offline retrieval
mode and acquisition settings. Artist Similarity coordinates through the
collector contract and uses observations in the shared graph without knowing
service-specific acquisition details. The precise orchestration, freshness and
retrieval-mode semantics require a versioned collector contract. On-demand work
must respect host deadlines and failure isolation and must not introduce
unbounded per-candidate network requests.

A collector installed and enabled in Lyrion can be used by Artist Similarity
for on-demand collection when needed and ready, without a second per-source
opt-in in Artist Similarity. A host must still explicitly enable the Artist
Similarity guidance provider; merely installing a collector does not enable
guidance in any host. Service credentials, availability and each collector's
own retrieval mode continue to govern whether acquisition can occur.

Artist Similarity's settings page exposes per-source interpretation controls,
including the aging half-life, assumed support for unweighted observations and
relative source weight.
Each collector's own settings page also exposes synchronized controls for its
source. Both pages read and save the same authoritative shared settings, not
independent copies; saving on either page makes the value available to the
other on its next read. These shared interpretation settings remain accessible
through Artist Similarity when the collector is disabled or removed. Respect
normal explicit Save behaviour and avoid silently overwriting unsaved edits;
define concurrent-edit conflict handling and the UI for an unavailable shared
plugin during implementation.

A successful refresh replaces that source's previous relationship list for
the queried artist, rather than appending indefinitely. Users can configure
the number of similar artists fetched; the stored list for that source and
queried artist must respect that limit. The limit is per source and queried
artist, not a cap on the combined results from all sources. The service may
return fewer results or impose its own limit.

Replace the source-specific list atomically only after the requested refresh
has completed and been validated. A successful empty result replaces the
previous list with an empty one; a failed, timed-out, malformed or incomplete
refresh leaves the prior list intact. Unchanged successful revalidation keeps
the existing list and updates its confirmation time. A refresh for one source
must not remove or alter another source's observations.

When computing guidance, gradually weaken older observations while retaining
their original score, provenance and timestamps. Configure a separate aging
half-life for each source, defaulting to two years and adjustable independently:
after one half-life an observation contributes half as much, and after two it
contributes one quarter as much. Age is measured from the latest successful
confirmation by the source: confirming an unchanged observation resets its
aging clock, but merely reading the local cache does not. Define the frozen
reference time and future timestamp handling. An observation without a
trustworthy confirmation date remains usable without an age penalty; report
its age as unknown rather than pretending it was freshly collected. Define
how freshness interacts with corroboration; do not silently claim freshness
or delete an observation merely because it has aged. Source-specific retention
requirements are separate from this scoring policy.

### Diagnostics, UX and logging

The SPI should return structured, host-neutral data sufficient to explain a
candidate's provider and channel, localized display metadata, relevant anchor,
raw observation, normalized score and confidence, effective policy,
contribution or penalty, family/overlap adjustment and combined provenance.
Omitted, neutral, failed and unsupported signals must be distinguishable.
Protect credentials and private details, bound diagnostic size, and avoid
putting preformatted host log lines into provider output.

Hosts render their own UX: Lab retains its established Lyrion log format and
Better Call Bliss its own preview and log formatting. Generic fallback
rendering must make an unknown provider understandable without changing host
code. The agreed presentation split is:

- Lab's normal log keeps its compact per-track format and identifies
  contributing providers. Debug logging adds each signal's observation,
  effective influence and resulting contribution, including unknown providers.
- Better Call Bliss shows a concise preview summary and an explanation for
  each selected track, with richer diagnostics available separately.
- Errors and unavailable providers are reported clearly without requiring
  debug logging.

Existing known-provider formats need complete before/after fixtures; do not
silently change them as a side effect of generalization. Exact field and
localization mappings for unknown provider diagnostics still need a contract.

### Compatibility and failure

Capabilities and policy versions must be negotiated end-to-end. A mismatched
host or provider must not silently apply different semantics when a required
feature such as family bounding is unsupported. Upgrade current components as
a coordinated set; compatibility modes for current releases are not required.
Report incompatibilities clearly. A failed, timed-out, unavailable or invalid
provider becomes neutral without disabling healthy providers or weakening
host constraints. Engine failure needs an explicit, observable fallback policy;
it must not silently change the chosen engine or bypass those constraints.

When optional guidance is unavailable or a particular candidate lacks an
observation, that provider or signal contributes nothing for the affected
attempt; the primary engine and healthy guidance continue. Missing guidance
does not exclude a candidate or fail the entire mix. Hosts communicate provider
failures and missing evidence through their normal status and diagnostics,
distinguishing expected absent observations from errors rather than treating
every unrated track as a provider failure.

Engine failure is distinct from disabling a host workflow: a failed DSTM
attempt must not leave DSTM stuck or prevent a later trigger from trying again.
That does not guarantee uninterrupted playback if no tracks are added before
the queue ends. The shared contract must report failure and permit recovery;
whether a host offers fallback to a different similarity engine is a
host-specific policy still to be designed, not a global default.

Distinguish unavailable executables or services, unreadable or still-building
indexes, request failures or timeouts, missing seed analysis, partially analyzed
libraries and valid empty results. Report actionable messages through the
initiating workflow: preview status for an editor job, a notification for a
quick action and a clear DSTM warning with the queue unchanged for a failed
attempt. Detailed diagnostics belong in the host's logs; status checks do not
guarantee that a subsequent request will succeed. These are desired behaviours,
not claims that every current failure path already implements them.

Manage startup cost, concurrency, memory, candidate batches and deadlines in
accordance with the deployment's resources; do not constrain the architecture
to a Raspberry Pi. Preparation can obtain bounded data; scoring must not
perform unbounded per-candidate network requests. Validate candidate identity,
scopes, ranges, manifests, declared resources and returned batches.

## Implementation approaches

### Agreed iteration order

1. Make guidance extensible in both existing hosts while retaining Bliss as
   the primary engine and preserving the current providers, settings,
   selection behavior and diagnostics. Verify a third-party-style test
   provider without host-specific changes.
2. Introduce the shared Artist Similarity graph and connect the existing
   collectors. Migrate the existing data explicitly and manually; retain
   independent track guidance and existing host capabilities.
3. Add and validate another primary similarity engine when a suitable engine
   is ready. This is not a prerequisite for the first release.

Each iteration must be independently usable and testable. Do not remove a
working path before its replacement is ready; the first release of the new
approach must retain the features and capabilities of the current solution.

| Approach | Benefit | Cost or limitation |
| --- | --- | --- |
| Narrow adapter cleanup | Small initial change. | Leaves naming conventions and provider-specific semantics in place; does not prove third-party extensibility. |
| Incremental generic contract and shared aggregation | Builds on deployed SPI and settings infrastructure; recommended for review. | Requires coordinated one-time SPI, native and Lyrion host changes plus compatibility work. |
| Replace the guidance architecture wholesale | Freedom to redesign boundaries. | Higher migration, regression and logging risk; no demonstrated need yet. |

The recommendation is the incremental approach, but the precise contract,
ownership and migration order require review before implementation.

## Proposed migration and acceptance

1. Trace current host/provider lifecycles and identify all hard-coded policies,
   resource assumptions, version pins, log formats and legacy compatibility
   paths. Establish baseline tests and representative output.
2. Specify and negotiate generic capability, policy, control mapping,
   family/overlap and trace semantics. Version the new contract clearly and
   coordinate its consumers; make shared calculations testable without a
   specific provider.
3. Migrate both hosts incrementally, preserving hard constraints, settings
   UX, selection semantics and existing log bodies. A mismatch or unsupported
   semantic is visible and neutral, not silently reinterpreted.
4. Prove extensibility with a **previously unknown** synthetic provider: at
   least one new channel, grouped controls, inherited defaults and overrides,
   related signals, global and anchor-dependent scoring, bounded aggregation,
   useful diagnostics and graceful failure in both hosts. Repeat with a new
   channel added to an existing provider, without host-specific changes.
5. Specify and implement the combined graph and independent collector-write
   interface; test arbitrary new source identities, persistent profiles,
   provenance, corroboration, disabled collectors, manual migration,
   concurrent access and failure.
6. Exercise both real hosts on representative local data and measure latency,
   memory and process/timeout behaviour on representative deployment hardware.
   Local stub tests alone do not prove live compatibility.

Acceptance includes order-permutation tests, missing/invalid data and policy
negotiation, positive and negative signals, family bounds, multiple competing
target shares, provider opt-in and failure isolation, track guidance alongside
combined artist guidance, and no leakage of ineligible candidates. Include
complete rendered logging/preview fixtures and a generic unknown-provider
fallback, then compare actual host output against released baselines.

## Decisions still needed

- How are remaining overlaps between unrelated guidance signals declared and
  bounded without provider-specific host knowledge? The old individual artist
  path will not run alongside the shared graph in the destination architecture.
- How are unknown providers' structured observations and localized labels
  represented in the agreed Lab log and Better Call Bliss preview formats?
- What exact normalization methods, corroboration formula, expiry, identity
  matching and joint target-share calculation are acceptable? How should
  host-specific bounds be expressed and applied without changing existing
  behavior during the initial migration?
- How are collector settings, manual migration, source-specific cleanup, backup
  and graph availability presented and secured?
- What protocol version and capability negotiation best express the new
  contract, and how should its components be upgraded together?
- What are each host's default engine, explicit fallback and missing-analysis
  policies, and how are those policies communicated to users?
- How do similarity engines expose library search, identity, score meaning and
  contextual or pairwise distances to hosts without weakening hard constraints?

No code, database migration, deployment or release is authorized by this
document alone.
