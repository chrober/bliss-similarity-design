# ListenBrainz similarity guidance: design proposal

Status: proposed; not implemented. This document records the selected direction and identifies decisions requiring validation before implementation.

## Purpose and approach

Provide an alternative to Last.fm's artist and track similarity in compatible Bliss hosts. Bliss remains responsible for acoustic candidate admission, virtual-library restrictions and hard repeat rules; optional guidance can only influence eligible candidates.

We considered a single plugin with selectable sources, separate providers with shared components, and a copied provider with later extraction. The selected direction is **separate discoverable Last.fm and ListenBrainz providers, with common implementation extracted incrementally**. This preserves independent configuration and source ownership without prematurely building a universal framework.

## Components and scope

- Proposed `lms-guidance-listenbrainz`: provider discovery, defaults and host overrides, settings page, update controls and Lyrion logging.
- Proposed `bliss-guidance-listenbrainz`: native guidance SPI implementation, ListenBrainz acquisition, identity matching, scoring, caches and offline graph maintenance.
- A shared native component may own proven common graph, freshness, retry, matching and job primitives. Its repository, interface and packaging are implementation decisions, subject to a focused extraction review; do not make a new runtime plugin dependency merely to share code.
- Better Call Bliss and Bliss Mixer Lab discover the provider and offer their established settings experience. Each host enables it independently, disabled by default. Preserve existing UX and log formats.
- Last.fm remains a separate provider. Preserve its settings, API and LastMix modes, databases, cache, logs, terms-specific accounting, update jobs and released behaviour. Any extraction must prove parity before replacing working code.
- Deezer and MusicBrainz relationship-based guidance are not part of this initial implementation. MusicBrainz identifiers are used for matching.

## Guidance and identities

Provide independently configurable similar-artist and similar-recording guidance. Prefer exact artist MBIDs and recording MBIDs, including existing contributor-aware identities. Missing, ambiguous or redirected identities must not create false endorsements; account for valid redirects and recording editions only when an authoritative mapping is available. Report missing IDs and resolution failures separately from confirmed empty results.

ListenBrainz similarity scores are not Last.fm match percentages. Retain raw scores and algorithm provenance and establish a tested, bounded transformation suitable for the existing host policies. Support artist target-share and per-candidate-boost semantics where the host actually supports them; do not promise a target share for every playlist or route. Evaluate recording influence separately. During a job, prepare/freeze available evidence before scoring; do not perform per-candidate network requests during score.

Provider discovery alone is not proof of end-to-end support: Lab has Last.fm-specific paths and formatters. Audit and generalize host/provider channel handling where needed, while retaining existing Last.fm output unchanged. Verify that ListenBrainz evidence changes real selections and is attributed correctly in Lab logs and Better Call Bliss previews. Whether both similarity providers may be active together and how combined boosts are bounded must be decided and tested explicitly; do not silently double-count or disable either provider.

## Retrieval and offline storage

Match the Last.fm provider's two user-facing choices: **Online with cache** and **Prefer offline**. Define their precise freshness, missing-result and fallback behaviour against the existing provider before implementation. Prefer offline is not a guarantee of zero network access.

- Persist artist similarities in a provider-owned SQLite graph. Store MBIDs, display names, directed source-to-target relationships, raw score/rank, algorithm identity, retrieval/freshness metadata and positive versus successful-empty status. Never infer a reverse edge from a forward edge.
- Track/recording similarities use a bounded, temporary cache only; never persist them in the artist graph. Offline track guidance is available only while relevant temporary cache entries remain available.
- Keep ListenBrainz data, policies and usage accounting separate from Last.fm. Verify dataset-specific storage, retention and redistribution terms before implementing persistent storage or publishing. Do not copy Last.fm-specific limits as if they applied to ListenBrainz.
- Respect the applicable service limits and identifying User-Agent requirements. The documented main ListenBrainz API limit must not automatically be assumed to govern its Labs service; confirm Labs policy and account for changing algorithms, unavailable endpoints and response schemas.
- Bound preparation time and resource use. Network failures, unknown artists, timeouts, rate limits and persistence failures must produce partial or neutral guidance rather than block playback. Return usable guidance before asynchronous persistence where feasible, and ensure concurrency and shutdown are safe.

## Library update and management

Offer an explicit **Update offline ListenBrainz library** action that snapshots relevant Lyrion artist identities and updates artist relationships. Expose live progress, current artist, counts, errors and storage/coverage; support pause, resume, cancel and recovery of completed work. Refresh local library membership independently of the triggering host when needed. Permit retaining external related artists or limiting storage to library artists, and provide confirmed cleanup/compaction and deletion. Refresh intervals and treatment of empty results must be configurable and clearly documented. No recording-similarity scan or permanent recording graph is implied.

## Evaluation and acceptance

The December 2026 exploratory Pi sample found local matches for six popular artist queries but only two of six exact recording IDs returned similar-recording data. This small, non-random sample does not establish library-wide coverage or explain recording misses.

Before finalizing implementation, measure representative common and niche artists and recordings, identity coverage, exact local overlap, empty/error rates, candidate-pool overlap, latency and resource use. Compare against the existing Last.fm graph without overwriting it. Investigate edition/redirect causes and verify dataset terms and endpoints. Avoid network calls during score, honour service rate policies and verify offline, missing/stale, partial-result and interrupted-update behaviour.

Test each host with provider disabled/enabled, defaults and overrides, artist-only and track-only guidance, and real candidate selection. Validate existing Last.fm behaviour and logs unchanged, plus both providers' combination policy. Verify platform builds, Pi operation and documented recovery; distinguish implementation, deployment and live acceptance.

## References

- [ListenBrainz similar artists](https://labs.api.listenbrainz.org/similar-artists)
- [ListenBrainz similar recordings](https://labs.api.listenbrainz.org/similar-recordings)
- [ListenBrainz API rate limits and User-Agent](https://listenbrainz.readthedocs.io/en/latest/users/api/)
- [Existing Last.fm offline graph design](LASTFM_OFFLINE_GUIDANCE_GRAPH_DESIGN.md)
