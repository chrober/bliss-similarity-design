# Generic Guidance: First Iteration Implementation Plan

**Goal:** Let both existing Lyrion hosts use compatible third-party guidance without provider-specific host changes, while preserving today's functionality with Bliss as the primary similarity engine.

**Architecture:** Extend the existing discoverable provider descriptors, native guidance SPI and shared host support incrementally. Each host keeps its own selection semantics and UX. A provider declares supported policies and structured, localizable explanations; the host resolves settings and consumes signals without assuming a provider or channel name.

**Tech stack:** Lyrion Perl plugins, Rust native processes, JSONL guidance SPI, Perl and Rust tests.

**Design:** [Extensible guidance and artist graph](../../design/extensible-guidance-and-artist-graph.md).

**Status:** Planning only. Exact wire fields and compatibility negotiation require the contract task below; existing identifiers in this plan describe current code, not an already approved new interface.

**Audit:** [Initial lifecycle and compatibility findings](../../design/guidance-lifecycle-audit.md); further tracing and executable compatibility verification remain open.

**Contract proposal:** [Candidate resources and policy negotiation](../../design/guidance-spi-contract-proposal.md); proposed compatibility and cleanup semantics still require review and executable conformance tests.

## Scope and release gates

- Bliss remains the only primary engine required in this iteration. Do not introduce a requirement for an alternative engine.
- Preserve existing Last.fm, ListenBrainz and Library Signals capabilities, opt-in and override behavior, hard constraints, playback and preview behavior, and established host log and settings UX. Verify actual baselines; do not assume the two hosts currently behave identically.
- Preserve each host's existing guidance aggregation and overall bounds; do not add a user-configurable global limit in this iteration.
- A provider with an unknown ID and unknown channels must work through supported declared policies without host-specific source changes. Unknown policies must be visible and neutral, not silently reinterpreted.
- The combined artist graph, collector migration, and alternative engines are later iterations. Keep existing separate artist paths working until their replacement is ready.
- Use Essentia research only as a demanding passive compatibility case; do not activate or implement production Essentia guidance in this iteration.
- Backward compatibility between current releases and the new SPI is not required. Coordinate updates to hosts, shared support and providers; preserve existing functionality and user data, and fail safely on accidental mismatches.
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
- [ ] Trace candidate admission and availability across Lab, Better Call Bliss, shared host support, mixer and optimizer: when resources are prepared, whether the complete cohort is known, and how repeated/changing batches, singleton batches and multiple anchors are represented. Produce evidence-backed lifecycle diagrams; distinguish actual implementation from normative SPI guarantees.
- [ ] Compare job-scoped candidate-identity artifacts, provider-owned read-only data and batch-scoped preparation, including snapshot consistency, lifetimes, memory, process and latency costs. Investigate whether `eligible-candidate-identities-v1` suffices in each path. Select the least disruptive supported approach; do not assume all candidates must be prepared upfront.
- [ ] Inventory actual native dependency pins, schemas, capabilities and vendored host revisions in the two hosts and existing providers. Produce a compatibility matrix, including `prepare.anchors`, candidate identities and policy negotiation. Note that `Runtime.pm` currently constructs an empty anchors array; verify each actual call path separately before generalizing this finding.
- [ ] Add or identify deterministic fixtures for both hosts covering existing providers individually and together, zero/disabled settings, target-share and bounded influence, library and repeat constraints, and complete current log/preview output.
- [ ] Run the relevant existing tests and the added fixtures; record actual commands, revisions and outcomes. Compare the resulting behavior against installed/release baselines separately before asserting parity. Preserve any unrelated uncommitted changes.

### 2. Specify and test the generic contract

- [ ] Extend the SPI specification and schemas with explicit supported policy/control mappings, candidate and anchor identity, structured explanation and localization metadata, and capability/version negotiation. Use provider-owned opaque identifiers; preserve zero, negative and missing values distinctly.
- [ ] Evaluate and finalize the proposed `bliss-guidance-jsonl-v3` handshake in the contract proposal. Make its `describe`/manifest exchange explicitly identify version, host-supported policies/scopes/preparation capabilities, provider channel requirements and selected settings mapping; reject accidental v2/v3 mismatches visibly without a legacy shim.
- [ ] Define conformance examples for known plus unknown policies on independent channels, a channel with both known and unknown policy choices, inseparable groups, malformed group references, explicit zero, and descriptor/manifest contradictions. Assert an unknown selected policy never becomes a known policy or an implicit default.
- [ ] Define how existing providers map their current settings and channels without changing their meaning. Upgrade them to the new contract; unsupported declarations and accidental version mismatches must fail safely, never silently interpret an unknown policy as another policy.
- [ ] Specify provider-side identity binding between host anchor/candidate IDs, Lyrion identities and provider identities; test missing, stale, ambiguous and mismatched mappings. Specify which invalid responses reject a batch and which omissions are allowed, distinguishing neutral, missing, unsupported and failed results.
- [ ] Specify artifact and resource ownership, lifetime and cleanup on close, cancellation, timeout, provider crash and host termination; session isolation, resource limits and consistent read-only SQLite access. Define coordinated upgrade and safe recovery for settings, artifacts and provider state before removing any working path; functional old/new compatibility is not required.
- [ ] Add Rust and schema tests for an unfamiliar provider and channels, invalid or unsupported policy, malformed or duplicate signals, zero/negative/confidence values, bounded diagnostics, and capability mismatch. Confirm tests fail before implementing the contract and pass afterward.
- [ ] Cover a manifest containing both a supported independent channel and an unknown policy on another channel: current pinned Rust types reject the entire manifest. Evolve negotiation so supported independent channels remain usable without ever applying the unknown policy; verify dependent groups remain atomic.
- [ ] Add permutation tests ensuring provider invocation order does not change ordinary weighted results. Preserve current host-specific aggregation and target-share behavior; do not assume policy formulas are identical across hosts.

### 3. Generic discovery, settings and provider lifecycle

- [ ] Use one provider-owned declaration for shared controls, grouping, descriptions, presentation and visibility on both the provider page and host settings pages. Keep provider-only settings private and host enablement, override, inheritance and Save behavior host-owned.
- [ ] Define supported renderer capabilities and version/failure behavior; decide how the common renderer is distributed without presupposing a mandatory shared Lyrion plugin. Normal provider-only changes to supported controls must not require host code changes or host releases.
- [ ] Test an independently named provider: add, remove and reorder supported controls and groups, change localized descriptions, and verify both host pages and the provider page update without host modifications. Cover zero, inheritance, unsaved reset, availability and Classic/Material rendering.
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
- [ ] Exercise at least one real host-to-native-provider lifecycle with trusted resource preparation, multiple `score` calls with changing batches, partial coverage and cleanup. Inject cancellation, timeout, malformed responses, process failure and concurrent sessions; assert isolation and no unintended resource deletion.
- [ ] Integrate and verify the mixer deadline fix: `fix/guidance-provider-deadline` commit `eb0abd4` has a regression test and passed Windows and Ubuntu CI, but is not merged, released or tested in a live Lab workflow. Verify process cleanup and real integration before release.
- [ ] Where feasible, exercise the existing experimental Essentia provider in passive neutral mode with verified identity/resource bindings. Preserve its unavailable production status and do not silently reduce multiple anchors to one. Record any untested prerequisites; a passive result is not proof of production readiness or recommendation quality.
- [ ] With authorization, build native artifacts through GitHub workflows and test both hosts against real local data on Lyrion, including an independently named provider. Compare full logs, settings and preview output with the baseline and measure runtime and memory.
- [ ] Update owned SPI, host and provider-authoring documentation to describe only behavior verified in this iteration. Keep graph and alternative-engine work marked future. Record remaining compatibility limitations before proposing a release.

## Review focus

- Unknown or partially supported descriptors must not lead to silent scoring with invented semantics.
- One failed, slow or malformed provider must not disable healthy guidance or leave DSTM stuck.
- Resources must remain valid for their declared lifetime and be isolated and cleaned up appropriately when sessions overlap or terminate unexpectedly.
- Explicit zero, negative influence, missing values and disabled settings must remain distinct.
- Candidate IDs, virtual-library restrictions and repeat windows must remain correct across both native boundaries.
- Existing target-share, combined provider contributions, diagnostics and UI must retain host-specific behavior, including when several providers are enabled.

## Follow-up: trusted job context and passive observation

The provider integration audit identified the following host-neutral work. Its original branch and commit references are historical: re-check current implementations and tests before changing them. Resource-lease and immutable-descriptor transport have progressed independently; do not assume that progress also completes the job-context handoff or proves end-to-end operation.

- [ ] Before provider factory and resource preparation, construct a unique per-job identity and one frozen, host-approved candidate cohort and anchor set. Give trusted provider preparation the matching original Lyrion track objects, exact candidate/anchor IDs and URL-MD5 identities, and selected channels and policies. Reuse exactly the same identity bindings in native prepare and score requests; do not require a provider to search for its own candidates. Keep live object references distinct from frozen scalar identity snapshots, and do not accept client-supplied paths as trusted resources.
- [ ] Define and test ordering, duplicates, absent or invalid tracks, multiple anchors, concurrent players and batches. Reject inconsistent bindings rather than silently substituting identities or widening the eligible pool. Preserve the supported v2 wire path without requiring backwards compatibility with old plugin releases.
- [ ] Specify an explicit passive observation mode: execute native scoring and validate and report the resulting signals and diagnostics, but do not apply them to selection, weights, constraints or random-number consumption. Zero influence alone is not observation. Test deterministic results with observation off and on, including alongside active guidance, provider failure and meaningful nonzero observed signals.
- [ ] Audit the preparation, native-request and overall host deadlines together; instrument their separate durations and measure representative resource verification costs. Keep host responsiveness bounded without weakening generation-digest checks or treating timeout, lost response or cancellation as proof that a reader exited.
- [ ] Assess prepared-session reuse only after measurement, as an optimization rather than a prerequisite. Any reuse must be bounded and isolated by provider, settings, resource generation and job/cohort; invalidate it safely on generation changes, errors, cancellation and process exit.
- [ ] Complete lifecycle tests for partial preparation, cancellation, provider crash and lost responses: retain leases and private artifacts until explicit reader-reaped or reader-not-started proof, including across restart, and provide safe recovery for unresolved jobs. Verify nonzero native-child exits and resource cleanup rather than inferring success from a partial response.
- [ ] Exercise the contract with an independently named third-party provider and both hosts, including snapshot and generation-guard resources, digest mismatch, malformed identities and v2/v3 paths. Compare existing settings, selection and log/preview output; record actual revisions, test coverage and any remaining live-Pi acceptance gaps. The external Essentia integration remains owned by its separate implementation, not by host-specific branches.
