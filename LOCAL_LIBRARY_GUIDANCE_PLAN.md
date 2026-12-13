# Local library guidance plan

Future work is tracked in [skip avoidance and recent affinity](https://github.com/chrober/lms-guidance-library-signals/issues/1) and [player-specific history and ratings](https://github.com/chrober/lms-guidance-library-signals/issues/2).

**Status:** Track, album and artist listening signals and the optional APC
listening-history source are implemented and released

**Scope:** Optional local Lyrion signals for Better Call Bliss and the
BlissMixerLab/native guidance hosts  
**Last reviewed:** 2026-11-28

## Current implementation status

`lms-guidance-library-signals` 0.3.9 and native
`bliss-guidance-library-signals` v0.3.4 are released and integrated with
Better Call Bliss and Bliss Mixer Lab. The provider is discoverable, disabled
by default per host, and reads a trusted read-only `persist.db` snapshot for
play count, last played, and library age. The hosts retain their existing
Bliss-first selection and logging policies. Album and artist play counts sum
their tracks' values; their last-played values use the most recent known track
play. Signed controls are combined within bounded signal families. Exact Bliss
credit artist aggregation is neutral in Lab's time-limited real-time sessions;
see the [provider design](https://github.com/chrober/lms-guidance-library-signals/blob/main/LISTENING_HISTORY_AGGREGATES_DESIGN.md).

The provider can now detect the enabled Alternative Play Count plugin and use
its `playCount` and `lastPlayed` columns instead of the corresponding native
Lyrion values. Library age remains sourced from `tracks_persistent.added`.
APC-only skip/recent-affinity signals, ratings, and player-specific history
remain separate future work.

## Goal

Add optional local-library guidance on top of a Bliss-derived candidate pool.
The signals express listening history, freshness, and explicit rejection; they
must never replace acoustic eligibility, repeat windows, virtual-library
membership, genre filtering, or route validity.  

The provider uses Lyrion's read-only SQLite data and may optionally substitute
APC's basic listening-history columns for the equivalent native Lyrion
columns. It must remain practical for large libraries: one bounded provider
session per job, no whole-library JSON export, and no database query or network
operation per individual score call.  

## Available local data

| Signal family | Lyrion source | Meaning |
| --- | --- | --- |
| Standard listening statistics | `persist.db` / `tracks_persistent` | `playCount`, `lastPlayed`, `added`, and optional `rating`, keyed by `urlmd5`. |
| Alternative Play Count | `persist.db` / `alternativeplaycount` | Optional alternative source for the existing play-count and last-played channels; also contains future APC-only skip and DPSV data. |
| Detailed APC history (future separate provider) | `apc_external.db` / `play_history` | Played timestamp, player identity, track identity, and rating captured at play time. |
| Catalog metadata | `library.db` | Artist, album, genre, year, MusicBrainz IDs, label, release type, duration, BPM, replay gain, technical fields, and tags. |

`tracks_persistent.added` is the appropriate library-age source. The catalog
table's `tracks.added_time` and `updated_time` describe catalog/scan activity
and must not be presented as a reliable user-facing "added to library" date.  

APC can be semantically preferable for basic listening history because it
distinguishes a track played beyond the configured threshold from one skipped
early. The provider therefore offers APC as an explicit source for its existing
play-count and last-played channels. It does not blend native and APC values:
one source supplies both listening-history channels for a job, while library
age always remains native Lyrion data. APC's skip count, last-skipped date,
DPSV, and detailed history have distinct semantics and remain outside this
provider.  

## User controls

The scoring controls belong in a per-job **Listening preferences** group.
Global values are defaults only, following Better Call Bliss's existing
job-override model. The listening-history source is provider-owned and applies
consistently to every host; it is not a host or per-job override.  

| Control | Range | Meaning |
| --- | ---: | --- |
| Play-count preference | `-100` to `100` | Negative favors less-played tracks; positive favors more-played tracks. Existing behavior. |
| Last-played recency | `-100` to `100` | Negative favors tracks unheard for longer; positive favors tracks played more recently; zero is neutral. |
| Library age | `-100` to `100` | Negative favors older library additions; positive favors newer additions; zero is neutral. |
| Use Alternative Play Count for listening history | checkbox | Provider-owned default source for play count and last played. Compatible hosts may override it for that host and, where supported, for one job. Unchecked by default. |

Signed ranges are appropriate only where either direction expresses a plausible
listener intention. Play count, time since last play, and library age can
reasonably be inverted.  

Future APC guidance may add one-way skip avoidance or recent-affinity controls,
but those APC-only channels should be implemented by a distinct provider with
explicit resources and settings. Library Signals may inspect APC only for the
two source-compatible listening-history columns and must never silently blend
them with native Lyrion values.  

Ratings and player-specific history are deliberately deferred. Ratings should
not become a visible preference until a usable rating source is configured.
Player history needs a separate privacy and sparse-history policy before it can
influence a route.  

## Provider boundary

Evolve and rename the existing provider to
**`bliss-guidance-library-signals`** rather than retaining two overlapping
binaries. The new provider owns the coherent domain of standard local, unary
Lyrion listening and library signals: count, recency, and library age. Its
renamed provider ID is `library-signals-guidance`; it replaces the old
play-count-only executable in the coordinated Better Call Bliss release.  

```mermaid
flowchart LR
    B[Better Call Bliss job defaults and overrides] --> P[Guidance policy]
    P --> O[Bliss-first optimizer host]
    O -->|prepare once| G[bliss-guidance-library-signals]
    L[(persist.db)] --> G
    A[alternativeplaycount table when selected] --> G
    O -->|bounded candidates plus context| G
    G -->|local unary guidance signals| O
    O --> R[Route or playlist preview]
```

The optimizer continues to own candidate admission and policy aggregation. The
provider does not select route members or mutate a queue/playlist. It receives
only trusted read-only resource paths and bounded score batches through the
guidance SPI.  

During `prepare`, it opens one read-only SQLite snapshot, validates
`tracks_persistent` and, when selected, `alternativeplaycount`, and makes any
needed streaming pass over the eligible identity population to establish
stable normalizations. During `score`, it looks up only the bounded batch's
`urlmd5` values through indexed queries and a job-local cache. Missing APC rows
are unknown for play count and last played, not invented zero values; their
native library-age value may still be returned.  

## What remains outside this provider

Genre and virtual-library restrictions stay hard eligibility rules owned by
Better Call Bliss. Acoustic BPM, loudness, timbre, and chroma remain Bliss
evidence rather than competing metadata guidance. A future user-configurable
metadata-preference provider may cover carefully selected fields such as year,
label, composer, or rating, but it should be introduced only with a clear user
need rather than treating every catalog column as a ranking feature.  

## Acceptance criteria

1. Every local signal is neutral at zero and cannot admit an acoustically
   excluded candidate or violate a hard constraint.  
2. Positive and negative directions for signed controls are tested as exact
   opposites over a frozen candidate population.  
3. The provider uses read-only snapshots, bounded candidate batches, indexed
   lookups, and a job-local cache; it exports no full-library value artifact.  
4. Provider diagnostics disclose source, coverage, normalization, and fallback
   state without logging private track paths or detailed play history.  
5. APC use is explicit and defaults off. When selected, diagnostics and signal
   provenance identify APC as the listening-history source; library-age
   provenance remains Lyrion.  
6. Disabling or uninstalling APC falls back to native Lyrion listening history
   with an explicit provider-status diagnostic. APC-only skip/DPSV guidance
   remains an independent future provider.  
