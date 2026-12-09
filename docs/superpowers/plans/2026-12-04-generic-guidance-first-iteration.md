# Generic Guidance: First Iteration Implementation Plan

**Goal:** Let both existing Lyrion hosts use compatible third-party guidance without provider-specific host changes, while preserving today's functionality with Bliss as the primary similarity engine.

**Architecture:** Extend the existing discoverable provider descriptors, native guidance SPI and shared host support incrementally. Each host keeps its own selection semantics and UX. A provider declares supported policies and structured, localizable explanations; the host resolves settings and consumes signals without assuming a provider or channel name.

**Tech stack:** Lyrion Perl plugins, Rust native processes, JSONL guidance SPI, Perl and Rust tests.

**Design:** [Extensible guidance and artist graph](../../design/extensible-guidance-and-artist-graph.md).

**Status:** Planning only. Exact wire fields and compatibility negotiation require the contract task below; existing identifiers in this plan describe current code, not an already approved new interface.

## Scope and release gates

- Bliss remains the only primary engine required in this iteration. Do not introduce a requirement for an alternative engine.
- Preserve existing Last.fm, ListenBrainz and Library Signals capabilities, opt-in and override behavior, hard constraints, playback and preview behavior, and established host log and settings UX. Verify actual baselines; do not assume the two hosts currently behave identically.
- Preserve each host's existing guidance aggregation and overall bounds; do not add a user-configurable global limit in this iteration.
- A provider with an unknown ID and unknown channels must work through supported declared policies without host-specific source changes. Unknown policies must be visible and neutral, not silently reinterpreted.
- The combined artist graph, collector migration, and alternative engines are later iterations. Keep existing separate artist paths working until their replacement is ready.
- No changes to Material Skin or upstream `lms-blissmixer`. Do not deploy, restart, publish or migrate data without separate authorization.

## Baseline and ownership

Local audit on 2026-12-04: `bliss-playlist-guidance-spi` `8b2a9b4`, `lms-bliss-guidance-host` `f4242cf`, `lms-blissmixer-lab` `07d3dc4`, `lms-better-call-bliss` `056edc9`, `bliss-playlist-optimizer` `5ecde05` and `bliss-mixer` `bac57fb`. Recheck revisions and working trees before execution; these are not proof of installed or released versions.

- SPI: `bliss-playlist-guidance-spi/SPI.md`, `src/lib.rs`, `src/policy.rs`, `schemas/`, `tests/signal_family.rs`.
- Shared Lyrion discovery, settings and runtime: `lms-bliss-guidance-host/Plugins/BlissGuidance/{Discovery,Policy,Runtime,SettingsModel}.pm` and its `tests/`. Hosts bundle copies; update the canonical source and each host's integration together.
- Lab: `lms-blissmixer-lab/BlissMixerLab/{Plugin,GuidanceProviderAdapter,ListenBrainzSelection}.pm` and `tests/{guidance_provider_adapter,listenbrainz_selection,guidance_ui_parity}.t`. The adapter currently recognizes `lastfm_artist`, `listenbrainz_artist` and specific library-signal names.
- Better Call Bliss: `lms-better-call-bliss/BetterCallBliss/{GuidanceProviderDiscovery,GuidanceProviderPolicy,CandidateGuidance,GuidanceReporting,Web}.pm` and its guidance tests.
- Native selection and pathfinding: `bliss-mixer/src/guidance.rs` and `bliss-playlist-optimizer/src/guidance.rs`. The optimizer's current per-candidate total adjustment is capped at ±0.75; Lab's multiplicative selection has different semantics. Do not apply one host's cap to the other.

## Tasks

### 1. Capture the working baseline

- [ ] Trace discovery, effective settings, provider preparation, scoring, aggregation and rendering in both hosts, including the native processes and provider-owned artifacts. Record exact current paths and policy meanings.
- [ ] Add or identify deterministic fixtures for both hosts covering existing providers individually and together, zero/disabled settings, target-share and bounded influence, library and repeat constraints, and complete current log/preview output.
- [ ] Run the relevant existing tests and the added fixtures; record actual commands, revisions and outcomes. Compare the resulting behavior against installed/release baselines separately before asserting parity. Preserve any unrelated uncommitted changes.

### 2. Specify and test the generic contract

- [ ] Extend the SPI specification and schemas with explicit supported policy/control mappings, candidate and anchor identity, structured explanation and localization metadata, and capability/version negotiation. Use provider-owned opaque identifiers; preserve zero, negative and missing values distinctly.
- [ ] Define how existing providers map their current settings and channels without changing their meaning. Define safe behavior for older versions and unsupported declarations; never silently interpret an unknown policy as another policy.
- [ ] Add Rust and schema tests for an unfamiliar provider and channels, invalid or unsupported policy, malformed or duplicate signals, zero/negative/confidence values, bounded diagnostics, and capability mismatch. Confirm tests fail before implementing the contract and pass afterward.
- [ ] Add permutation tests ensuring provider invocation order does not change ordinary weighted results. Preserve current host-specific aggregation and target-share behavior; do not assume policy formulas are identical across hosts.

### 3. Generic discovery, settings and provider lifecycle

- [ ] Add shared-host tests for discovery of a synthetic provider, disabled-by-default behavior, inherited values, host overrides, explicit zero, localized labels, unavailable providers, and unsupported policies.
- [ ] Extend the canonical shared host modules to resolve declared controls and policies and start only enabled compatible providers. Bound execution and ensure a failed provider is neutral without suppressing healthy providers.
- [ ] Update both hosts' bundled shared files through their existing integration process. Run shared-host tests and each host's settings parity tests, including its existing placement, save/reset controls and annotations.

### 4. Lab generic selection and diagnostics

- [ ] Extend `guidance_provider_adapter.t` and selection tests with an unfamiliar provider supplying candidate and anchor-dependent signals. Assert it contributes under a supported policy without a provider-name or channel-name branch; include simultaneous real providers and a failure of one provider.
- [ ] Adapt `GuidanceProviderAdapter.pm`, `Plugin.pm`, and native `bliss-mixer/src/guidance.rs` only as needed to pass the same eligible Bliss-derived pool through enabled providers and apply the declared supported policies.
- [ ] Compare deterministic baseline selection weights, target-share behavior and full existing log lines for existing providers. Add a generic, understandable source-labeled explanation for the unfamiliar provider without changing existing formats. Verify DSTM can retry after errors.

### 5. Better Call Bliss generic scoring and reporting

- [ ] Extend `guidance_provider_policy.t`, `candidate_guidance.t`, `guidance_reporting.t`, `guidance_summary_render.t` and native optimizer tests with the same unfamiliar provider, supported policies, multiple enabled providers and a failed/unsupported provider.
- [ ] Remove provider-name assumptions from preparation, policy mapping and reporting where they prevent the fixture from working; preserve provider-owned acquisition and credential boundaries. Keep the optimizer's existing cap and family semantics.
- [ ] Verify both preview and Bliss me there retain their current eligibility, repeat constraints, selection behavior and diagnostics, including a real provider with no contribution and an unknown provider that does contribute.

### 6. Cross-host acceptance and handoff

- [ ] Run the existing SPI, shared-host, Lab, Better Call Bliss, optimizer and mixer test suites plus the new fixtures. Document skipped tests and environment requirements explicitly.
- [ ] With authorization, build native artifacts through GitHub workflows and test both hosts against real local data on Lyrion, including an independently named provider. Compare full logs, settings and preview output with the baseline and measure runtime and memory.
- [ ] Update owned SPI, host and provider-authoring documentation to describe only behavior verified in this iteration. Keep graph and alternative-engine work marked future. Record remaining compatibility limitations before proposing a release.

## Review focus

- Unknown or partially supported descriptors must not lead to silent scoring with invented semantics.
- One failed, slow or malformed provider must not disable healthy guidance or leave DSTM stuck.
- Explicit zero, negative influence, missing values and disabled settings must remain distinct.
- Candidate IDs, virtual-library restrictions and repeat windows must remain correct across both native boundaries.
- Existing target-share, combined provider contributions, diagnostics and UI must retain host-specific behavior, including when several providers are enabled.
